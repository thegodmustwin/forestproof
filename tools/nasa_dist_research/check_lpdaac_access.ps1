#requires -Version 5.1
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Stop-Safe([string]$Message) {
    throw "SAFE:$Message"
}

function Test-RedirectStatus([int]$StatusCode) {
    return @(301, 302, 303, 307, 308) -contains $StatusCode
}

function Resolve-SafeUri([uri]$BaseUri, [uri]$Location, [string[]]$AllowedHosts) {
    if ($null -eq $Location) { Stop-Safe 'SETUP DID NOT COMPLETE: NASA returned no login redirect.' }
    $resolved = if ($Location.IsAbsoluteUri) { $Location } else { [uri]::new($BaseUri, $Location) }
    if ($resolved.Scheme -ne 'https' -or $AllowedHosts -notcontains $resolved.Host.ToLowerInvariant()) {
        Stop-Safe 'SETUP DID NOT COMPLETE: an unexpected login redirect was blocked.'
    }
    return $resolved
}

function Invoke-Http([System.Net.Http.HttpClient]$Client, [string]$Method, [uri]$Uri, [System.Net.Http.HttpContent]$Content = $null, [string]$Origin = $null) {
    $httpMethod = [System.Net.Http.HttpMethod]::new($Method)
    $request = [System.Net.Http.HttpRequestMessage]::new($httpMethod, $Uri)
    try {
        if ($null -ne $Content) { $request.Content = $Content }
        if ($null -ne $Origin) { $null = $request.Headers.TryAddWithoutValidation('Origin', $Origin) }
        return $Client.SendAsync($request, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    }
    finally {
        $request.Dispose()
    }
}

function Add-AccessCookie([System.Net.CookieContainer]$Cookies, [uri]$CookieUri, [string]$SetCookieHeader) {
    if ($SetCookieHeader -match '(?i)(?:^|;\s*)accessToken=([^;]+)') {
        $value = $Matches[1]
        $cookie = [System.Net.Cookie]::new('accessToken', $value, '/', $CookieUri.Host)
        $cookie.Secure = $true
        $cookie.HttpOnly = $true
        $Cookies.Add($CookieUri, $cookie)
        return $true
    }
    return $false
}

function Get-AuthenticatedHeadStatus([System.Net.Http.HttpClient]$Client, [uri]$StartUri) {
    $current = $StartUri
    for ($hop = 0; $hop -lt 5; $hop++) {
        $response = Invoke-Http -Client $Client -Method Head -Uri $current
        try {
            $status = [int]$response.StatusCode
            if (-not (Test-RedirectStatus $status)) { return "HTTP $status" }
            if ($null -eq $response.Headers.Location) { return "HTTP $status (redirect without location)" }
            $next = if ($response.Headers.Location.IsAbsoluteUri) { $response.Headers.Location } else { [uri]::new($current, $response.Headers.Location) }
            $hostName = $next.Host.ToLowerInvariant()
            $isLpDaac = $hostName -eq 'data.lpdaac.earthdatacloud.nasa.gov'
            $isAws = $hostName -eq 'amazonaws.com' -or $hostName.EndsWith('.amazonaws.com', [StringComparison]::OrdinalIgnoreCase)
            # LP DAAC's protected HLS distribution uses this exact CloudFront host; do not trust arbitrary CloudFront domains.
            $isLpDaacCloudFront = $hostName -eq 'd1nklfio7vscoe.cloudfront.net'
            if ($next.Scheme -ne 'https' -or -not $next.IsDefaultPort -or (-not $isLpDaac -and -not $isAws -and -not $isLpDaacCloudFront)) {
                # A DNS host and response status are safe to report; never display the signed URL or its query.
                return "REDIRECT BLOCKED (HTTP $status; HTTPS=$($next.Scheme -eq 'https'); default-port=$($next.IsDefaultPort); host=$hostName)"
            }
            $current = $next
        }
        finally {
            $response.Dispose()
        }
    }
    return 'REDIRECT LIMIT REACHED'
}

$credentialEndpoint = [uri]'https://data.lpdaac.earthdatacloud.nasa.gov/s3credentials'
$allowedAuthHosts = @('data.lpdaac.earthdatacloud.nasa.gov', 'urs.earthdata.nasa.gov')
$handler = $null
$client = $null
$credential = $null
$password = $null
$authText = $null
$encodedAuth = $null
$temporaryCredentialsJson = $null
$temporaryCredentials = $null

try {
    Add-Type -AssemblyName System.Net.Http
    $credential = Get-Credential -Message 'ForestProof one-time NASA access check. Enter your Earthdata Login username and password here. They are sent over HTTPS to NASA Earthdata Login; no raster or alert records are downloaded.'
    if ($null -eq $credential) { Stop-Safe 'CANCELLED: no login information was submitted.' }

    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $handler.UseCookies = $true
    $handler.CookieContainer = [System.Net.CookieContainer]::new()
    $client = [System.Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(25)

    $startResponse = Invoke-Http -Client $client -Method Get -Uri $credentialEndpoint
    try {
        $startStatus = [int]$startResponse.StatusCode
        if (-not (Test-RedirectStatus $startStatus)) { Stop-Safe "SETUP DID NOT COMPLETE: NASA login start returned HTTP $startStatus." }
        $loginUri = Resolve-SafeUri -BaseUri $credentialEndpoint -Location $startResponse.Headers.Location -AllowedHosts $allowedAuthHosts
    }
    finally { $startResponse.Dispose() }

    $password = $credential.GetNetworkCredential().Password
    $authText = $credential.UserName + ':' + $password
    $encodedAuth = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($authText))
    $formBody = 'credentials=' + [uri]::EscapeDataString($encodedAuth)
    $formContent = [System.Net.Http.StringContent]::new($formBody, [Text.Encoding]::UTF8, 'application/x-www-form-urlencoded')
    $origin = $credentialEndpoint.GetLeftPart([System.UriPartial]::Authority)
    $loginResponse = Invoke-Http -Client $client -Method Post -Uri $loginUri -Content $formContent -Origin $origin
    try {
        $loginStatus = [int]$loginResponse.StatusCode
        if (-not (Test-RedirectStatus $loginStatus)) { Stop-Safe "SETUP DID NOT COMPLETE: Earthdata Login returned HTTP $loginStatus." }
        $callbackUri = Resolve-SafeUri -BaseUri $loginUri -Location $loginResponse.Headers.Location -AllowedHosts $allowedAuthHosts
    }
    finally {
        $loginResponse.Dispose()
        $formContent.Dispose()
        $authText = $null
        $encodedAuth = $null
        $formBody = $null
        $password = $null
    }

    $accessCookieFound = $false
    for ($hop = 0; $hop -lt 5; $hop++) {
        $callbackResponse = Invoke-Http -Client $client -Method Get -Uri $callbackUri
        try {
            $setCookieHeaders = $null
            if ($callbackResponse.Headers.TryGetValues('Set-Cookie', [ref]$setCookieHeaders)) {
                foreach ($setCookieHeader in $setCookieHeaders) {
                    if (Add-AccessCookie -Cookies $handler.CookieContainer -CookieUri $credentialEndpoint -SetCookieHeader $setCookieHeader) {
                        $accessCookieFound = $true
                    }
                }
            }
            if ($accessCookieFound) { break }
            if (-not (Test-RedirectStatus ([int]$callbackResponse.StatusCode)) -or $null -eq $callbackResponse.Headers.Location) { break }
            $callbackUri = Resolve-SafeUri -BaseUri $callbackUri -Location $callbackResponse.Headers.Location -AllowedHosts $allowedAuthHosts
        }
        finally { $callbackResponse.Dispose() }
    }
    if (-not $accessCookieFound) { Stop-Safe 'SETUP DID NOT COMPLETE: Earthdata Login did not return the expected access session. No response body was shown.' }

    $credentialResponse = Invoke-Http -Client $client -Method Get -Uri $credentialEndpoint
    try {
        $credentialStatus = [int]$credentialResponse.StatusCode
        if ($credentialStatus -ne 200) { Stop-Safe "SETUP DID NOT COMPLETE: temporary NASA access credentials returned HTTP $credentialStatus." }
        $temporaryCredentialsJson = $credentialResponse.Content.ReadAsStringAsync().GetAwaiter().GetResult()
        $temporaryCredentials = $temporaryCredentialsJson | ConvertFrom-Json -ErrorAction Stop
    }
    finally {
        $credentialResponse.Dispose()
        $temporaryCredentialsJson = $null
    }
    if ([string]::IsNullOrWhiteSpace([string]$temporaryCredentials.accessKeyId) -or
        [string]::IsNullOrWhiteSpace([string]$temporaryCredentials.secretAccessKey) -or
        [string]::IsNullOrWhiteSpace([string]$temporaryCredentials.sessionToken)) {
        Stop-Safe 'SETUP DID NOT COMPLETE: NASA returned an unexpected credential response. No response body was shown.'
    }

    Write-Output 'EARTHDATA AUTHENTICATION: successful; temporary credentials held in memory only.'
    Write-Output 'No password, access token, temporary AWS credential, response body, or file was printed or saved.'

    $granule = 'OPERA_L3_DIST-ALERT-HLS_T37MBV_20261205T074253Z_20261207T050657Z_L8_30_v1'
    $root = "https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/OPERA_L3_DIST-ALERT-HLS_V1/$granule"
    $metadataUri = [uri]::new("$root/$granule.cmr.json")
    $statusLayerUri = [uri]::new("$root/${granule}_VEG-DIST-STATUS.tif")
    $metadataStatus = Get-AuthenticatedHeadStatus -Client $client -StartUri $metadataUri
    $layerStatus = Get-AuthenticatedHeadStatus -Client $client -StartUri $statusLayerUri
    Write-Output "Exact CMR metadata object HEAD: $metadataStatus"
    Write-Output "Exact vegetation status-layer HEAD: $layerStatus"
    Write-Output 'HEAD requests transfer no response body; they test access and object metadata only.'
    Write-Output 'The temporary NASA credentials are valid for one hour and were not saved.'
}
catch {
    $safeMessage = [string]$_.Exception.Message
    if ($safeMessage.StartsWith('SAFE:', [StringComparison]::Ordinal)) {
        Write-Output $safeMessage.Substring(5)
    }
    else {
        Write-Output 'SETUP DID NOT COMPLETE: the local access check failed. No response body, token, password, or temporary credential was displayed or saved.'
    }
    exit 1
}
finally {
    $credential = $null
    $password = $null
    $authText = $null
    $encodedAuth = $null
    $temporaryCredentialsJson = $null
    $temporaryCredentials = $null
    if ($null -ne $client) { $client.Dispose() }
    if ($null -ne $handler) { $handler.Dispose() }
}

exit 0
