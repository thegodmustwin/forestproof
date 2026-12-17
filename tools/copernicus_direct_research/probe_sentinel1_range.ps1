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
$failureStage = 'HTTP client setup'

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

try {
    Add-Type -AssemblyName System.Net.Http
    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $handler.UseCookies = $false
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(60)

    $failureStage = 'public catalogue search'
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

    $failureStage = 'catalogue response validation'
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

    $failureStage = 'local SDK validation'
    $venvRoot = Join-Path $env:LOCALAPPDATA 'ForestProof\cdse-s3-probe'
    $probePython = Join-Path $venvRoot 'Scripts\python.exe'
    $pythonHelper = Join-Path $PSScriptRoot 'probe_sentinel1_range_boto3.py'
    $requirementsFile = Join-Path $PSScriptRoot 'requirements-s3-probe.txt'
    $setupCommand = "py -3.12 -m venv `"$venvRoot`"; & `"$probePython`" -m pip install --disable-pip-version-check --requirement `"$requirementsFile`""
    if (-not (Test-Path -LiteralPath $probePython -PathType Leaf)) {
        Write-Host 'SETUP REQUIRED: install the isolated S3 signing helper once; no credentials were requested.'
        Write-Host $setupCommand
        return
    }
    Write-Host 'Checking the isolated Boto3 helper without using account credentials...'
    $failureStage = 'isolated Boto3 import check'
    $sdkCheckInfo = [Diagnostics.ProcessStartInfo]::new()
    $sdkCheckInfo.FileName = $probePython
    $sdkCheckInfo.Arguments = '-B -c "import boto3,sys; sys.stdout.write(boto3.__version__)"'
    $sdkCheckInfo.UseShellExecute = $false
    $sdkCheckInfo.CreateNoWindow = $true
    $sdkCheckInfo.RedirectStandardOutput = $true
    $sdkCheckInfo.RedirectStandardError = $true
    $sdkCheckProcess = [Diagnostics.Process]::new()
    $sdkCheckProcess.StartInfo = $sdkCheckInfo
    try {
        if (-not $sdkCheckProcess.Start()) { throw 'The isolated SDK check did not start.' }
        $sdkCheckStdoutTask = $sdkCheckProcess.StandardOutput.ReadToEndAsync()
        $sdkCheckStderrTask = $sdkCheckProcess.StandardError.ReadToEndAsync()
        $sdkCheckProcess.WaitForExit()
        $sdkCheckExitCode = $sdkCheckProcess.ExitCode
        $sdkCheckVersion = $sdkCheckStdoutTask.GetAwaiter().GetResult().Trim()
        $null = $sdkCheckStderrTask.GetAwaiter().GetResult()
    }
    finally { $sdkCheckProcess.Dispose() }
    if ($sdkCheckExitCode -ne 0 -or $sdkCheckVersion -ne '1.45.0') {
        $sdkCheckVersion = $null
        Write-Host 'SETUP REQUIRED: the isolated S3 signing helper is incomplete; no credentials were requested.'
        Write-Host $setupCommand
        return
    }
    $sdkCheckVersion = $null

    $failureStage = 'Windows credential prompt'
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
    $failureStage = 'Copernicus account authentication'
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

    $failureStage = 'temporary S3 credential creation'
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

    $probeInput = [ordered]@{
        access_id = $s3AccessId
        secret = $s3Secret
        object_key = $objectKey
        max_bytes = $MaxBytes
    } | ConvertTo-Json -Compress
    $probeInputBytes = [Text.Encoding]::UTF8.GetBytes($probeInput)
    $probeInputBase64 = [Convert]::ToBase64String($probeInputBytes)
    [Array]::Clear($probeInputBytes, 0, $probeInputBytes.Length)
    $probeInput = $null

    $failureStage = 'bounded Sentinel-1 range request'
    $processInfo = [Diagnostics.ProcessStartInfo]::new()
    $processInfo.FileName = $probePython
    $processInfo.Arguments = "-B `"$pythonHelper`""
    $processInfo.UseShellExecute = $false
    $processInfo.CreateNoWindow = $true
    $processInfo.RedirectStandardInput = $true
    $processInfo.RedirectStandardOutput = $true
    $processInfo.RedirectStandardError = $true
    $pythonProcess = [Diagnostics.Process]::new()
    $pythonProcess.StartInfo = $processInfo
    $pythonExitCode = -1
    try {
        if (-not $pythonProcess.Start()) { throw 'Python helper did not start.' }
        $pythonProcess.StandardInput.WriteLine($probeInputBase64)
        $pythonProcess.StandardInput.Close()
        $probeOutput = $pythonProcess.StandardOutput.ReadToEnd()
        $null = $pythonProcess.StandardError.ReadToEnd()
        $pythonProcess.WaitForExit()
        $pythonExitCode = $pythonProcess.ExitCode
    }
    finally {
        $probeInputBase64 = $null
        if ($pythonProcess) { $pythonProcess.Dispose() }
    }
    $s3Secret = $null

    if ($pythonExitCode -ne 0 -or $probeOutput -notmatch '^PROBE_RESULT:(\{.*\})\s*$') {
        Write-Host 'CHECK DID NOT COMPLETE: the AWS SDK range helper failed without returning a safe status. No image bytes were saved.'
        return
    }
    $probeResult = $Matches[1] | ConvertFrom-Json
    if ($probeResult.outcome -eq 'range_ok') {
        Write-Host "RANGE ACCESS VERIFIED: HTTP 206; received $($probeResult.bytes) byte(s); requested range stayed within the $MaxBytes-byte cap."
        Write-Host "GeoTIFF header signature: $($probeResult.is_tiff)"
        Write-Host 'This proves authenticated access to a small object range only. It does not establish usable pixels, detector performance, rights for public alerts, or a live feed.'
    }
    elseif ([int]$probeResult.http_status -eq 403) {
        Write-Host "CHECK DID NOT COMPLETE: the object store returned HTTP 403 (provider error code: $($probeResult.error_code)). No image bytes were saved."
    }
    elseif ([int]$probeResult.http_status -eq 200) {
        Write-Host 'RANGE CHECK INCOMPLETE: the object store ignored the requested byte range (HTTP 200). No response body was read or saved.'
    }
    else {
        Write-Host "CHECK DID NOT COMPLETE: the AWS SDK could not validate a $MaxBytes-byte range (outcome: $($probeResult.outcome)). No image bytes were saved."
    }
}
catch {
    $failureType = 'UnknownError'
    if ($_.Exception) { $failureType = $_.Exception.GetType().Name }
    Write-Host "CHECK DID NOT COMPLETE during $failureStage ($failureType). Sensitive request details were withheld."
}
finally {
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
