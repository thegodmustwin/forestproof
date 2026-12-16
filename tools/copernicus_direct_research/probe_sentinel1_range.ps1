[CmdletBinding()]
param(
    [switch]$MetadataOnly
)

# Research-only CDSE check. It reads public STAC metadata, then (unless
# -MetadataOnly was selected) requests one temporary S3 credential, performs
# one bounded range GET against a Sentinel-1 COG, and revokes that credential.
# It never writes the COG, credentials, token, response URL, or password to disk.

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$stacEndpoint = 'https://stac.dataspace.copernicus.eu/v1/search'
$tokenEndpoint = 'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token'
$keyManagerEndpoint = 'https://s3-keys-manager.cloudferro.com/api/user/credentials'
$s3Endpoint = 'https://eodata.dataspace.copernicus.eu'
$MaxBytes = 16384
$bbox = @(36.60, -0.49, 36.63, -0.46)
$start = [DateTime]::UtcNow.AddDays(-45).ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")
$end = [DateTime]::UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")

$client = $null
$token = $null
$s3AccessId = $null
$s3Secret = $null
$temporaryKeyMayExist = $false
$credential = $null
$plainPassword = $null
$passwordBstr = [IntPtr]::Zero
$temporaryKeyCleanupConfirmed = $false
$dataResponse = $null
$dataRequest = $null

function Get-Sha256Hex([byte[]]$Bytes) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algorithm.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally { $algorithm.Dispose() }
}

function Get-HmacSha256([byte[]]$Key, [string]$Message) {
    $algorithm = [Security.Cryptography.HMACSHA256]::new($Key)
    try { return ,$algorithm.ComputeHash([Text.Encoding]::UTF8.GetBytes($Message)) }
    finally { $algorithm.Dispose() }
}

function ConvertTo-Hex([byte[]]$Bytes) {
    return ([BitConverter]::ToString($Bytes)).Replace('-', '').ToLowerInvariant()
}

function Send-JsonRequest([string]$Method, [string]$Uri, [string]$BearerToken, [string]$Body, [string]$ContentType = 'application/x-www-form-urlencoded') {
    $message = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::$Method, $Uri)
    try {
        [void]$message.Headers.Accept.ParseAdd('application/json')
        if ($BearerToken) {
            $message.Headers.Authorization = [System.Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer', $BearerToken)
        }
        if ($null -ne $Body) {
            $message.Content = [System.Net.Http.StringContent]::new($Body, [Text.Encoding]::UTF8, $ContentType)
        }
        return $script:client.SendAsync($message, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    }
    finally { $message.Dispose() }
}

function Get-SafeS3ErrorCode([System.Net.Http.HttpResponseMessage]$Response) {
    $stream = $null
    $buffer = New-Object byte[] 4096
    try {
        $stream = $Response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
        $received = 0
        while ($received -lt $buffer.Length) {
            $count = $stream.Read($buffer, $received, $buffer.Length - $received)
            if ($count -le 0) { break }
            $received += $count
        }
        $text = [Text.Encoding]::UTF8.GetString($buffer, 0, $received)
        $match = [Regex]::Match($text, '<Code>\s*([A-Za-z0-9_.-]{1,80})\s*</Code>', [Text.RegularExpressions.RegexOptions]::IgnoreCase)
        $allowedCodes = @('AccessDenied', 'ExpiredToken', 'InvalidAccessKeyId', 'InvalidArgument', 'InvalidRequest', 'NoSuchKey', 'AuthorizationHeaderMalformed', 'RequestTimeTooSkewed', 'SignatureDoesNotMatch')
        if ($match.Success -and $match.Groups[1].Value -in $allowedCodes) { return $match.Groups[1].Value }
        return 'unclassified'
    }
    catch { return 'unavailable' }
    finally {
        if ($stream) { $stream.Dispose() }
        [Array]::Clear($buffer, 0, $buffer.Length)
        $text = $null
    }
}

try {
    Add-Type -AssemblyName System.Net.Http
    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $handler.UseCookies = $false
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(60)

    Write-Host 'Searching the public Copernicus catalogue (metadata only)...'
    $searchBody = [ordered]@{
        collections = @('sentinel-1-grd')
        bbox = $bbox
        datetime = "$start/$end"
        limit = 100
    } | ConvertTo-Json -Compress
    $catalogResponse = Send-JsonRequest -Method Post -Uri $stacEndpoint -BearerToken $null -Body $searchBody -ContentType 'application/json'
    try {
        if ([int]$catalogResponse.StatusCode -ne 200) {
            Write-Host "CHECK DID NOT COMPLETE: public catalogue returned HTTP $([int]$catalogResponse.StatusCode)."
            return
        }
        $catalogText = $catalogResponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $catalog = $catalogText | ConvertFrom-Json
        $catalogText = $null
    }
    finally { $catalogResponse.Dispose() }

    $features = @($catalog.features | Where-Object { $_ -and $_.assets.vv.href })
    if ($features.Count -eq 0) {
        Write-Host 'NO MATCH: no Sentinel-1 catalogue item intersected the provisional research rectangle in the last 45 days.'
        return
    }

    $selected = $features | Sort-Object { [DateTime]$_.properties.datetime } -Descending | Select-Object -First 1
    $vvAsset = $selected.assets.PSObject.Properties | Where-Object { $_.Name -eq 'vv' } | Select-Object -First 1
    if (-not $vvAsset -or -not $vvAsset.Value.href) {
        Write-Host 'CHECK DID NOT COMPLETE: the newest catalogue item did not expose its expected VV COG asset.'
        return
    }

    $s3Uri = [Uri]$vvAsset.Value.href
    if ($s3Uri.Scheme -ne 's3' -or $s3Uri.Host -ne 'eodata' -or $s3Uri.UserInfo -or $s3Uri.Query -or $s3Uri.Fragment) {
        Write-Host 'CHECK DID NOT COMPLETE: the VV asset was not the expected public s3://eodata object; no sign-in was attempted.'
        return
    }
    $objectKey = [Uri]::UnescapeDataString($s3Uri.AbsolutePath.TrimStart('/'))
    if (-not $objectKey -or $objectKey.Contains('..') -or $objectKey.Contains("`0")) {
        Write-Host 'CHECK DID NOT COMPLETE: the public asset key failed local validation; no sign-in was attempted.'
        return
    }

    Write-Host 'PUBLIC CATALOGUE MATCH'
    Write-Host "Scene: $($selected.id)"
    $acquisitionUtc = ([DateTime]$selected.properties.datetime).ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")
    Write-Host "Acquisition UTC: $acquisitionUtc"
    Write-Host "Relative orbit: $($selected.properties.'sat:relative_orbit')"
    Write-Host "Asset: $($vvAsset.Name) COG"
    Write-Host "Maximum transfer: $MaxBytes bytes"
    if ($MetadataOnly) {
        Write-Host 'METADATA ONLY: no account sign-in, access-key request, or image-data request was made.'
        return
    }

    Write-Host ''
    Write-Host 'A Windows credential prompt will ask for your Copernicus Data Space username and password.'
    Write-Host 'The helper uses them only to request a short-lived S3 credential, then deletes that credential after the range check.'
    Write-Host 'Nothing is printed to this window or saved to a file. If revocation cannot be confirmed, the helper will say so.'
    $credential = Get-Credential -Message 'Sign in to Copernicus Data Space for one bounded Sentinel-1 COG read'
    if (-not $credential) {
        Write-Host 'CHECK CANCELLED: no account request or image-data request was made.'
        return
    }

    $passwordBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($credential.Password)
    $plainPassword = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordBstr)
    $formBody = 'grant_type=password&client_id=cdse-public&username=' + [Uri]::EscapeDataString($credential.UserName) + '&password=' + [Uri]::EscapeDataString($plainPassword)
    Write-Host 'Authenticating and requesting a temporary S3 credential...'
    try {
        $tokenResponse = Send-JsonRequest -Method Post -Uri $tokenEndpoint -BearerToken $null -Body $formBody
        try {
            if ([int]$tokenResponse.StatusCode -ne 200) {
                Write-Host "CHECK DID NOT COMPLETE: Copernicus sign-in returned HTTP $([int]$tokenResponse.StatusCode). No image-data request was made."
                return
            }
            $tokenText = $tokenResponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
            $tokenReply = $tokenText | ConvertFrom-Json
            $token = $tokenReply.access_token
            $tokenReply = $null
            $tokenText = $null
        }
        finally { $tokenResponse.Dispose() }
    }
    finally {
        if ($passwordBstr -ne [IntPtr]::Zero) {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordBstr)
            $passwordBstr = [IntPtr]::Zero
        }
        $plainPassword = $null
        $formBody = $null
        if ($credential) { $credential.Password.Dispose() }
        $credential = $null
    }
    if (-not $token) {
        Write-Host 'CHECK DID NOT COMPLETE: Copernicus did not return an access token. No image-data request was made.'
        return
    }

    Write-Host 'Requesting one temporary S3 credential from the documented Copernicus key manager...'
    $temporaryKeyMayExist = $true
    $keyResponse = Send-JsonRequest -Method Post -Uri $keyManagerEndpoint -BearerToken $token -Body $null
    try {
        if ([int]$keyResponse.StatusCode -ne 200) {
            if ([int]$keyResponse.StatusCode -ge 400 -and [int]$keyResponse.StatusCode -lt 500) { $temporaryKeyMayExist = $false }
            Write-Host "CHECK DID NOT COMPLETE: the Copernicus key manager returned HTTP $([int]$keyResponse.StatusCode). No image-data request was made."
            return
        }
        $keyText = $keyResponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $keyReply = $keyText | ConvertFrom-Json
        $s3AccessId = [string]$keyReply.access_id
        $s3Secret = [string]$keyReply.secret
        $keyReply = $null
        $keyText = $null
    }
    finally { $keyResponse.Dispose() }
    if (-not $s3AccessId -or -not $s3Secret) {
        Write-Host 'CHECK DID NOT COMPLETE: the key manager response did not contain the expected fields. Check the Copernicus credential page for any unrevoked temporary key.'
        return
    }

    # CDSE's own S3 example allows time for newly issued credentials to propagate.
    Write-Host 'Waiting five seconds for the temporary S3 credential to become active...'
    Start-Sleep -Seconds 5

    $rangeHeader = "bytes=0-$($MaxBytes - 1)"
    $encodedKey = (($objectKey -split '/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/'
    $requestUri = [Uri]($s3Endpoint.TrimEnd('/') + '/eodata/' + $encodedKey)
    $hostName = $requestUri.DnsSafeHost.ToLowerInvariant()
    if ($requestUri.Scheme -ne 'https' -or $hostName -ne 'eodata.dataspace.copernicus.eu' -or $requestUri.Port -ne 443) {
        Write-Host 'CHECK DID NOT COMPLETE: the constructed object URL failed the HTTPS host check. No object request was made.'
        return
    }

    # AWS Signature Version 4, using CDSE's documented S3 region value "default".
    $now = [DateTime]::UtcNow
    $amzDate = $now.ToString("yyyyMMdd'T'HHmmss'Z'")
    $dateStamp = $now.ToString('yyyyMMdd')
    $scope = "$dateStamp/default/s3/aws4_request"
    $canonicalUri = $requestUri.AbsolutePath
    $signedHeaders = 'host;range;x-amz-content-sha256;x-amz-date'
    $emptyPayloadHash = 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
    $canonicalHeaders = "host:$hostName`nrange:$rangeHeader`nx-amz-content-sha256:$emptyPayloadHash`nx-amz-date:$amzDate`n"
    $canonicalRequest = "GET`n$canonicalUri`n`n$canonicalHeaders$signedHeaders`n$emptyPayloadHash"
    $stringToSign = "AWS4-HMAC-SHA256`n$amzDate`n$scope`n$(Get-Sha256Hex ([Text.Encoding]::UTF8.GetBytes($canonicalRequest)))"
    $kDate = Get-HmacSha256 -Key ([Text.Encoding]::UTF8.GetBytes('AWS4' + $s3Secret)) -Message $dateStamp
    $kRegion = Get-HmacSha256 -Key $kDate -Message 'default'
    $kService = Get-HmacSha256 -Key $kRegion -Message 's3'
    $kSigning = Get-HmacSha256 -Key $kService -Message 'aws4_request'
    $signature = ConvertTo-Hex (Get-HmacSha256 -Key $kSigning -Message $stringToSign)
    [Array]::Clear($kDate, 0, $kDate.Length)
    [Array]::Clear($kRegion, 0, $kRegion.Length)
    [Array]::Clear($kService, 0, $kService.Length)
    [Array]::Clear($kSigning, 0, $kSigning.Length)

    $dataRequest = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get, $requestUri)
    $dataRequest.Headers.Range = [System.Net.Http.Headers.RangeHeaderValue]::new(0, $MaxBytes - 1)
    [void]$dataRequest.Headers.TryAddWithoutValidation('x-amz-content-sha256', $emptyPayloadHash)
    [void]$dataRequest.Headers.TryAddWithoutValidation('x-amz-date', $amzDate)
    $authorization = "AWS4-HMAC-SHA256 Credential=$s3AccessId/$scope, SignedHeaders=$signedHeaders, Signature=$signature"
    [void]$dataRequest.Headers.TryAddWithoutValidation('Authorization', $authorization)
    $authorization = $null
    $signature = $null
    $stringToSign = $null
    $canonicalRequest = $null
    $s3Secret = $null

    Write-Host "Requesting bytes 0-$($MaxBytes - 1) from one Sentinel-1 COG..."
    $dataResponse = $client.SendAsync($dataRequest, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    $status = [int]$dataResponse.StatusCode
    if ($status -ne 206) {
        if ($status -eq 200) {
            Write-Host 'RANGE CHECK INCOMPLETE: the object store ignored the requested byte range (HTTP 200). No response body was read or saved; do not retry with a larger limit.'
        }
        elseif ($status -eq 403) {
            $providerCode = Get-SafeS3ErrorCode -Response $dataResponse
            Write-Host "CHECK DID NOT COMPLETE: the object store returned HTTP 403 (provider error code: $providerCode). No image bytes were saved."
        }
        else {
            Write-Host "CHECK DID NOT COMPLETE: the object store returned HTTP $status. No response body was read or saved."
        }
        return
    }

    $contentRange = $dataResponse.Content.Headers.ContentRange
    $contentLength = $dataResponse.Content.Headers.ContentLength
    if (-not $contentRange -or $contentRange.Unit -ne 'bytes' -or $contentRange.From -ne 0 -or
        $contentRange.To -ge $MaxBytes -or ($null -ne $contentLength -and $contentLength -gt $MaxBytes)) {
        Write-Host 'CHECK DID NOT COMPLETE: the object store returned a malformed or over-limit byte range. No response body was read or saved.'
        return
    }
    $rangeStream = $dataResponse.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
    $buffer = New-Object byte[] $MaxBytes
    $received = 0
    try {
        while ($received -lt $buffer.Length) {
            $count = $rangeStream.Read($buffer, $received, $buffer.Length - $received)
            if ($count -le 0) { break }
            $received += $count
        }
    }
    finally { $rangeStream.Dispose() }

    $validRange = $received -eq ([int]$contentRange.To + 1) -and $received -le $MaxBytes -and
        ($null -eq $contentLength -or $contentLength -eq $received)
    $isTiff = $received -ge 4 -and (
        ($buffer[0] -eq 0x49 -and $buffer[1] -eq 0x49 -and $buffer[2] -eq 0x2A -and $buffer[3] -eq 0x00) -or
        ($buffer[0] -eq 0x4D -and $buffer[1] -eq 0x4D -and $buffer[2] -eq 0x00 -and $buffer[3] -eq 0x2A)
    )
    [Array]::Clear($buffer, 0, $buffer.Length)
    if (-not $validRange) {
        Write-Host 'CHECK DID NOT COMPLETE: the returned byte count did not match the declared range. No response body was saved.'
        return
    }

    Write-Host "RANGE ACCESS VERIFIED: HTTP 206; received $received byte(s); requested range stayed within the $MaxBytes-byte cap."
    Write-Host "GeoTIFF header signature: $isTiff"
    Write-Host 'This proves authenticated access to a small object range only. It does not establish usable pixels, detector performance, rights for public alerts, or a live feed.'
}
catch {
    Write-Host 'CHECK DID NOT COMPLETE: a catalogue, authentication, object-access, or network error occurred. Sensitive request details were withheld.'
}
finally {
    if ($dataResponse) { $dataResponse.Dispose() }
    if ($dataRequest) { $dataRequest.Dispose() }

    if ($s3AccessId -and $token -and $client) {
        try {
            $encodedAccessId = [Uri]::EscapeDataString($s3AccessId)
            $deleteUri = "$keyManagerEndpoint/access_id/$encodedAccessId"
            $deleteResponse = Send-JsonRequest -Method Delete -Uri $deleteUri -BearerToken $token -Body $null
            try {
                $temporaryKeyCleanupConfirmed = [int]$deleteResponse.StatusCode -in @(200, 202, 204)
                if ($temporaryKeyCleanupConfirmed) { $temporaryKeyMayExist = $false }
            }
            finally { $deleteResponse.Dispose() }
        }
        catch { $temporaryKeyCleanupConfirmed = $false }

        if ($temporaryKeyCleanupConfirmed) {
            Write-Host 'Temporary S3 credential cleanup: revoked.'
        }
        else {
            Write-Host 'ACTION NEEDED: temporary S3 credential revocation was not confirmed. Open the Copernicus S3 credential page and revoke the newly created credential.'
        }
    }
    elseif ($temporaryKeyMayExist) {
        Write-Host 'ACTION NEEDED: the key-manager request may have created a credential, but its ID was unavailable for automatic revocation. Check the Copernicus S3 credential page and revoke any new credential from this check.'
    }

    if ($client) { $client.Dispose() }
    if ($passwordBstr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordBstr) }
    if ($credential) { $credential.Password.Dispose() }
    $plainPassword = $null
    $token = $null
    $s3AccessId = $null
    $s3Secret = $null
}
