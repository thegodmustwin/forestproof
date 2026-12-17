#requires -Version 5.1
[CmdletBinding()]
param(
    [switch]$PlanOnly,
    [switch]$PreflightOnly,
    [switch]$RecoverOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Stop-Safe([string]$Message) {
    throw "SAFE:$Message"
}

function Test-RedirectStatus([int]$StatusCode) {
    return @(301, 302, 303, 307, 308) -contains $StatusCode
}

function Invoke-Http(
    [System.Net.Http.HttpClient]$Client,
    [string]$Method,
    [uri]$Uri,
    [System.Net.Http.HttpContent]$Content = $null,
    [string]$Origin = $null
) {
    $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::new($Method), $Uri)
    try {
        if ($null -ne $Content) { $request.Content = $Content }
        if ($null -ne $Origin) { $null = $request.Headers.TryAddWithoutValidation('Origin', $Origin) }
        return $Client.SendAsync($request, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    }
    finally { $request.Dispose() }
}

function Get-AuthenticatedResponse([System.Net.Http.HttpClient]$Client, [uri]$StartUri) {
    $allowedDataHosts = @('data.lpdaac.earthdatacloud.nasa.gov', 'd1nklfio7vscoe.cloudfront.net', 'urs.earthdata.nasa.gov')
    $current = $StartUri
    for ($hop = 0; $hop -lt 6; $hop++) {
        $response = Invoke-Http -Client $Client -Method Get -Uri $current
        $status = [int]$response.StatusCode
        if (-not (Test-RedirectStatus $status)) {
            if ($status -ne 200) {
                $response.Dispose()
                Stop-Safe "NASA file access returned HTTP $status. No response body was shown or saved."
            }
            return $response
        }
        try {
            if ($null -eq $response.Headers.Location) { Stop-Safe 'NASA file access returned an unusable redirect.' }
            $next = if ($response.Headers.Location.IsAbsoluteUri) {
                $response.Headers.Location
            } else {
                [uri]::new($current, $response.Headers.Location)
            }
            $hostName = $next.Host.ToLowerInvariant()
            $isAws = $hostName -eq 'amazonaws.com' -or $hostName.EndsWith('.amazonaws.com', [StringComparison]::OrdinalIgnoreCase)
            $hostAllowed = ($allowedDataHosts -contains $hostName) -or $isAws
            if ($next.Scheme -ne 'https' -or -not $next.IsDefaultPort -or
                -not [string]::IsNullOrEmpty($next.UserInfo) -or
                -not $hostAllowed) {
                $safeHost = if ([regex]::IsMatch($hostName, '\A[a-z0-9.-]{1,253}\z')) { $hostName } else { '[hidden]' }
                $safeScheme = if ($next.Scheme -eq 'https') { 'https' } else { 'non-https' }
                $safePort = if ($next.IsDefaultPort) { 'default' } else { 'non-default' }
                $userInfoState = if ([string]::IsNullOrEmpty($next.UserInfo)) { 'absent' } else { 'present' }
                Stop-Safe "An unexpected NASA data redirect was blocked (host: $safeHost; scheme: $safeScheme; port: $safePort; URL user-info: $userInfoState). Path and query were withheld."
            }
            $current = $next
        }
        finally { $response.Dispose() }
    }
    Stop-Safe 'NASA file access exceeded the safe redirect limit.'
}

function Get-FileDigest([string]$Path) {
    $item = Get-Item -LiteralPath $Path -ErrorAction Stop
    $hash = Get-FileHash -LiteralPath $Path -Algorithm SHA256
    return [pscustomobject]@{ Bytes = [long]$item.Length; Sha256 = [string]$hash.Hash }
}

function Save-Manifest {
    $script:CurrentPhase = 'saving the local integrity manifest'
    $script:Manifest.updated_utc = [DateTime]::UtcNow.ToString('o')
    $json = ConvertTo-Json -InputObject $script:Manifest -Depth 8
    $id = [guid]::NewGuid().ToString('N')
    $temp = Join-Path $script:OutputDirectory ('.manifest-' + $id + '.tmp')
    $backup = Join-Path $script:OutputDirectory ('.manifest-backup-' + $id + '.bak')
    [System.IO.File]::WriteAllText($temp, $json, [System.Text.UTF8Encoding]::new($false))
    if (Test-Path -LiteralPath $script:ManifestPath -PathType Leaf) {
        # Windows PowerShell 5.1 can bind a null third argument as an empty path.
        # A unique same-directory backup keeps replacement atomic on that runtime.
        [System.IO.File]::Replace($temp, $script:ManifestPath, $backup)
        if (Test-Path -LiteralPath $backup -PathType Leaf) {
            Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue
        }
    }
    else {
        [System.IO.File]::Move($temp, $script:ManifestPath)
    }
}

function Add-ManifestRecord([string]$Name, [string]$Kind, [string]$ConceptId, [long]$Bytes, [string]$Sha256) {
    $existing = @($script:Manifest.files | Where-Object { $_.name -ceq $Name })
    if ($existing.Count -gt 1) { Stop-Safe 'The local receipt has duplicate file records; no files were overwritten.' }
    if ($existing.Count -eq 1) {
        if ($existing[0].bytes -ne $Bytes -or $existing[0].sha256 -cne $Sha256) {
            Stop-Safe 'A local file does not match its saved receipt; it was left untouched.'
        }
        return
    }
    $record = [pscustomobject]@{
        name = $Name
        kind = $Kind
        source_concept_id = $ConceptId
        bytes = $Bytes
        sha256 = $Sha256
        saved_utc = [DateTime]::UtcNow.ToString('o')
    }
    $script:Manifest.files = @($script:Manifest.files) + @($record)
    Save-Manifest
}

function Test-VerifiedExistingFile([string]$Name) {
    $path = Join-Path $script:OutputDirectory $Name
    $records = @($script:Manifest.files | Where-Object { $_.name -ceq $Name })
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        if ($records.Count -gt 0) { Stop-Safe "The receipt lists a missing file named $Name. No files were changed." }
        return $false
    }
    if ($records.Count -ne 1) {
        Stop-Safe "A file named $Name already exists without one matching ForestProof receipt. It was not overwritten."
    }
    $digest = Get-FileDigest -Path $path
    if ($digest.Bytes -ne $records[0].bytes -or $digest.Sha256 -cne $records[0].sha256) {
        Stop-Safe "A file named $Name differs from its ForestProof receipt. It was not overwritten."
    }
    return $true
}

function Assert-ManifestRecord([object]$Record) {
    if ($null -eq $Record) { Stop-Safe 'A local sample receipt contains an empty file record; no files were changed.' }
    foreach ($requiredName in @('name', 'kind', 'source_concept_id', 'bytes', 'sha256', 'saved_utc')) {
        if ($null -eq $Record.PSObject.Properties[$requiredName]) {
            Stop-Safe 'A local sample receipt is missing a required field; no files were changed.'
        }
    }

    $name = [string]$Record.name
    if ($script:AllowedNames -cnotcontains $name) {
        Stop-Safe 'A local sample receipt contains an unexpected file name; no files were changed.'
    }

    $metadataSpec = @($script:MetadataSpecs | Where-Object { $_.ReceiptName -ceq $name })
    if ($metadataSpec.Count -eq 1) {
        $expectedKind = 'public-cmr-metadata'
        $expectedConcept = [string]$metadataSpec[0].ConceptId
    }
    else {
        $assetSpec = @($script:AssetSpecs | Where-Object { $_.Name -ceq $name })
        if ($assetSpec.Count -ne 1) {
            Stop-Safe 'A local sample receipt name did not map to exactly one expected source file.'
        }
        $expectedKind = 'raster'
        $expectedConcept = [string]$assetSpec[0].ConceptId
    }

    try { $bytes = [long]$Record.bytes } catch { Stop-Safe 'A local sample receipt has an invalid file size.' }
    $kind = [string]$Record.kind
    $concept = [string]$Record.source_concept_id
    $sha256 = [string]$Record.sha256
    $savedUtc = [string]$Record.saved_utc
    if ($bytes -le 0 -or $kind -cne $expectedKind -or $concept -cne $expectedConcept -or
        -not [regex]::IsMatch($sha256, '\A[0-9A-Fa-f]{64}\z') -or
        [string]::IsNullOrWhiteSpace($savedUtc)) {
        Stop-Safe 'A local sample receipt does not match the fixed sample definition.'
    }

    $filePath = Join-Path $script:OutputDirectory $name
    if (-not (Test-Path -LiteralPath $filePath -PathType Leaf)) {
        Stop-Safe "The local receipt lists a missing file named $name. No files were changed."
    }
    $digest = Get-FileDigest -Path $filePath
    if ($digest.Bytes -ne $bytes -or $digest.Sha256 -cne $sha256) {
        Stop-Safe "A local file named $name does not match its receipt; it was left untouched."
    }

    return [pscustomobject]@{
        name = $name
        kind = $kind
        source_concept_id = $concept
        bytes = $bytes
        sha256 = $sha256
        saved_utc = $savedUtc
    }
}

function Recover-StagedManifestRecords {
    $script:CurrentPhase = 'recovering an interrupted local receipt update'
    $merged = @()
    $byName = @{}

    foreach ($record in @($script:Manifest.files)) {
        $verified = Assert-ManifestRecord -Record $record
        if ($byName.ContainsKey($verified.name)) {
            Stop-Safe 'The local sample receipt contains duplicate file records; no files were changed.'
        }
        $byName[$verified.name] = $verified
        $merged += $verified
    }

    $stagedFiles = @(Get-ChildItem -LiteralPath $script:OutputDirectory -Filter '.manifest-*.tmp' -File)
    $verifiedStages = @()
    $added = 0
    foreach ($stageFile in $stagedFiles) {
        if ($stageFile.Name -cnotmatch '^\.manifest-[0-9a-f]{32}\.tmp$') { continue }
        try {
            $stage = Get-Content -LiteralPath $stageFile.FullName -Raw | ConvertFrom-Json -ErrorAction Stop
        }
        catch {
            Stop-Safe 'An interrupted local manifest could not be read safely; existing files were left untouched.'
        }
        if ($stage.schema_version -ne 1 -or [string]$stage.sample_id -cne $script:SampleId -or
            $null -eq $stage.PSObject.Properties['files']) {
            Stop-Safe 'An interrupted local manifest belongs to a different sample; existing files were left untouched.'
        }

        $stageNames = @{}
        $stageRecords = @($stage.files)
        if ($stageRecords.Count -eq 0) { continue }
        foreach ($stageRecord in $stageRecords) {
            $verified = Assert-ManifestRecord -Record $stageRecord
            if ($stageNames.ContainsKey($verified.name)) {
                Stop-Safe 'An interrupted local manifest contains duplicate file records; existing files were left untouched.'
            }
            $stageNames[$verified.name] = $true
            if ($byName.ContainsKey($verified.name)) {
                $existing = $byName[$verified.name]
                if ($existing.kind -cne $verified.kind -or
                    $existing.source_concept_id -cne $verified.source_concept_id -or
                    $existing.bytes -ne $verified.bytes -or $existing.sha256 -cne $verified.sha256) {
                    Stop-Safe 'An interrupted local manifest conflicts with the current receipt; existing files were left untouched.'
                }
            }
            else {
                $byName[$verified.name] = $verified
                $merged += $verified
                $added++
            }
        }
        $verifiedStages += $stageFile.FullName
    }

    if ($added -gt 0) {
        $script:Manifest.files = @($merged)
        Save-Manifest
    }

    foreach ($record in @($script:Manifest.files)) { $null = Assert-ManifestRecord -Record $record }
    foreach ($stagePath in $verifiedStages) {
        $stageName = [System.IO.Path]::GetFileName($stagePath)
        if ($stageName -cmatch '^\.manifest-[0-9a-f]{32}\.tmp$' -and
            (Test-Path -LiteralPath $stagePath -PathType Leaf)) {
            Remove-Item -LiteralPath $stagePath -Force -ErrorAction SilentlyContinue
        }
    }
    return $added
}

function Save-TextReceipt([string]$Name, [string]$Body, [string]$ConceptId) {
    if (Test-VerifiedExistingFile -Name $Name) { return }
    $path = Join-Path $script:OutputDirectory $Name
    $temp = Join-Path $script:OutputDirectory ('.receipt-' + [guid]::NewGuid().ToString('N') + '.partial')
    try {
        [System.IO.File]::WriteAllText($temp, $Body, [System.Text.UTF8Encoding]::new($false))
        [System.IO.File]::Move($temp, $path)
        $digest = Get-FileDigest -Path $path
        Add-ManifestRecord -Name $Name -Kind 'public-cmr-metadata' -ConceptId $ConceptId -Bytes $digest.Bytes -Sha256 $digest.Sha256
    }
    finally {
        if (Test-Path -LiteralPath $temp -PathType Leaf) {
            Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
        }
    }
}

function Test-TiffHeader([string]$Path) {
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $bytes = New-Object byte[] 4
        if ($stream.Read($bytes, 0, 4) -ne 4) { return $false }
        $littleClassic = $bytes[0] -eq 0x49 -and $bytes[1] -eq 0x49 -and $bytes[2] -eq 0x2A -and $bytes[3] -eq 0
        $bigClassic = $bytes[0] -eq 0x4D -and $bytes[1] -eq 0x4D -and $bytes[2] -eq 0 -and $bytes[3] -eq 0x2A
        $littleBig = $bytes[0] -eq 0x49 -and $bytes[1] -eq 0x49 -and $bytes[2] -eq 0x2B -and $bytes[3] -eq 0
        $bigBig = $bytes[0] -eq 0x4D -and $bytes[1] -eq 0x4D -and $bytes[2] -eq 0 -and $bytes[3] -eq 0x2B
        return $littleClassic -or $bigClassic -or $littleBig -or $bigBig
    }
    finally { $stream.Dispose() }
}

function Save-Raster([pscustomobject]$Asset, [uri]$SourceUri) {
    if (Test-VerifiedExistingFile -Name $Asset.Name) { return 'verified-existing' }
    $finalPath = Join-Path $script:OutputDirectory $Asset.Name
    $tempPath = Join-Path $script:OutputDirectory ('.raster-' + [guid]::NewGuid().ToString('N') + '.partial')
    $response = $null
    $inputStream = $null
    $fileStream = $null
    $completed = $false
    try {
        $response = Get-AuthenticatedResponse -Client $script:HttpClient -StartUri $SourceUri
        $mediaType = ''
        if ($null -ne $response.Content.Headers.ContentType) {
            $mediaType = [string]$response.Content.Headers.ContentType.MediaType
        }
        # LP DAAC's protected object response uses this generic label for a TIFF.
        # The payload must still pass the byte-order/magic check below before commit.
        $allowedTypes = @('image/tiff', 'application/octet-stream', 'binary/octet-stream', 'application/x-geotiff')
        if ($mediaType -and $allowedTypes -notcontains $mediaType.ToLowerInvariant()) {
            $safeMediaType = '[hidden]'
            if ([regex]::IsMatch($mediaType.ToLowerInvariant(), '\A[a-z0-9.+-]{1,64}/[a-z0-9.+-]{1,64}\z')) {
                $safeMediaType = $mediaType.ToLowerInvariant()
            }
            Stop-Safe "NASA returned HTTP 200 with unsupported media type $safeMediaType for $($Asset.Name). No response body was saved."
        }

        $declaredLength = $response.Content.Headers.ContentLength
        if ($null -ne $declaredLength) {
            if ($declaredLength -le 0 -or $declaredLength -gt $script:MaxAssetBytes) {
                Stop-Safe "NASA reported an unexpected file size for $($Asset.Name); the sample size limit was enforced."
            }
            if ($script:CommittedRasterBytes + $declaredLength -gt $script:MaxSampleBytes) {
                Stop-Safe 'The 100 MiB sample transfer cap would be exceeded; no file body was saved.'
            }
        }

        $inputStream = $response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
        $fileStream = [System.IO.File]::Open($tempPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
        $buffer = New-Object byte[] (1024 * 1024)
        [long]$written = 0
        while (($read = $inputStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
            $written += $read
            if ($written -gt $script:MaxAssetBytes -or $script:CommittedRasterBytes + $written -gt $script:MaxSampleBytes) {
                Stop-Safe 'The sample transfer cap was reached; the incomplete file was discarded.'
            }
            $fileStream.Write($buffer, 0, $read)
        }
        $fileStream.Flush()
        $fileStream.Dispose()
        $fileStream = $null

        if ($written -le 0 -or ($null -ne $declaredLength -and $written -ne $declaredLength)) {
            Stop-Safe "The transfer for $($Asset.Name) was incomplete; no partial file was kept."
        }
        if (-not (Test-TiffHeader -Path $tempPath)) {
            Stop-Safe "The transfer for $($Asset.Name) did not have a TIFF file signature; it was discarded."
        }

        $digest = Get-FileDigest -Path $tempPath
        [System.IO.File]::Move($tempPath, $finalPath)
        Add-ManifestRecord -Name $Asset.Name -Kind 'raster' -ConceptId $Asset.ConceptId -Bytes $digest.Bytes -Sha256 $digest.Sha256
        $script:CommittedRasterBytes += $digest.Bytes
        $completed = $true
        return 'downloaded'
    }
    finally {
        if ($null -ne $fileStream) { $fileStream.Dispose() }
        if ($null -ne $inputStream) { $inputStream.Dispose() }
        if ($null -ne $response) { $response.Dispose() }
        if (-not $completed -and (Test-Path -LiteralPath $tempPath -PathType Leaf)) {
            Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue
        }
    }
}

$script:SampleId = 'opera-dist-hls-geta-20261212'
$script:MaxSampleBytes = 100MB
$script:MaxAssetBytes = 50MB
$script:OutputDirectory = Join-Path (Join-Path $env:USERPROFILE 'Downloads') 'ForestProof-OPERA-20261212'
$script:ManifestPath = Join-Path $script:OutputDirectory 'manifest.json'
$script:Manifest = $null
$script:HttpClient = $null
$script:HttpHandler = $null
$script:CredentialCache = $null
$networkCredential = $null
$script:EarthdataAccessConfirmed = $false
$script:CommittedRasterBytes = 0L

$tiles = @(
    [pscustomobject]@{
        Tile = 'T36MZE'
        OperaGranule = 'OPERA_L3_DIST-ALERT-HLS_T36MZE_20261212T074906Z_20261214T045951Z_L8_30_v1'
        OperaConcept = 'G4455652346-LPCLOUD'
        HlsGranule = 'HLS.L30.T36MZE.2026346T074906.v2.0'
        HlsConcept = 'G4455436850-LPCLOUD'
    },
    [pscustomobject]@{
        Tile = 'T37MBV'
        OperaGranule = 'OPERA_L3_DIST-ALERT-HLS_T37MBV_20261212T074906Z_20261214T050007Z_L8_30_v1'
        OperaConcept = 'G4455652403-LPCLOUD'
        HlsGranule = 'HLS.L30.T37MBV.2026346T074906.v2.0'
        HlsConcept = 'G4455434415-LPCLOUD'
    }
)

$layerSuffixes = @('_DATA-MASK.tif', '_VEG-DIST-DATE.tif', '_VEG-DIST-STATUS.tif', '_VEG-LAST-DATE.tif')
$metadataSpecs = @()
$assetSpecs = @()
foreach ($tile in $tiles) {
    $operaFolder = "/lp-prod-protected/OPERA_L3_DIST-ALERT-HLS_V1/$($tile.OperaGranule)"
    $operaNames = @()
    foreach ($suffix in $layerSuffixes) {
        $name = $tile.OperaGranule + $suffix
        $operaNames += $name
        $assetSpecs += [pscustomobject]@{
            Name = $name
            Tile = $tile.Tile
            Kind = 'OPERA layer'
            ConceptId = $tile.OperaConcept
            ExpectedPath = "$operaFolder/$name"
        }
    }
    $metadataSpecs += [pscustomobject]@{
        ConceptId = $tile.OperaConcept
        GranuleUr = $tile.OperaGranule
        ReceiptName = "cmr-$($tile.OperaConcept).json"
        ExpectedNames = $operaNames
    }
    $fmaskName = $tile.HlsGranule + '.Fmask.tif'
    $fmaskPath = "/lp-prod-protected/HLSL30.020/$($tile.HlsGranule)/$fmaskName"
    $assetSpecs += [pscustomobject]@{
        Name = $fmaskName
        Tile = $tile.Tile
        Kind = 'matching HLS quality mask'
        ConceptId = $tile.HlsConcept
        ExpectedPath = $fmaskPath
    }
    $metadataSpecs += [pscustomobject]@{
        ConceptId = $tile.HlsConcept
        GranuleUr = $tile.HlsGranule
        ReceiptName = "cmr-$($tile.HlsConcept).json"
        ExpectedNames = @($fmaskName)
    }
}

$script:MetadataSpecs = $metadataSpecs
$script:AssetSpecs = $assetSpecs
$script:AllowedNames = @($assetSpecs | ForEach-Object { $_.Name }) + @($metadataSpecs | ForEach-Object { $_.ReceiptName })
$script:CurrentPhase = 'preparing the local research sample'

if (($PlanOnly -and $PreflightOnly) -or ($RecoverOnly -and ($PlanOnly -or $PreflightOnly))) {
    Stop-Safe 'Choose only one of PlanOnly, PreflightOnly, or RecoverOnly.'
}
if ($PlanOnly) {
    Write-Output 'PLAN ONLY: no network request, login prompt, directory, or file was created.'
    Write-Output 'Research sample: one 12 December 2026 Landsat acquisition across tiles T36MZE and T37MBV.'
    Write-Output 'Scope: 8 OPERA TIFF layers, 2 matching HLS Fmask TIFFs, and 4 public CMR metadata receipts.'
    Write-Output 'Destination: Downloads\ForestProof-OPERA-20261212.'
    Write-Output 'Transfer guard: 50 MiB per TIFF and 100 MiB total for TIFFs.'
    exit 0
}

$downloadsRoot = [System.IO.Path]::GetFullPath((Join-Path $env:USERPROFILE 'Downloads'))
$targetFullPath = [System.IO.Path]::GetFullPath($script:OutputDirectory)
$downloadsPrefix = $downloadsRoot.TrimEnd('\') + '\'
if (-not $targetFullPath.StartsWith($downloadsPrefix, [StringComparison]::OrdinalIgnoreCase)) {
    Stop-Safe 'The output folder is outside Downloads. No file was created.'
}

$metadataBodies = @{}
$script:AssetUris = @{}
try {
    if ($RecoverOnly) {
        if (-not (Test-Path -LiteralPath $script:OutputDirectory -PathType Container) -or
            -not (Test-Path -LiteralPath $script:ManifestPath -PathType Leaf)) {
            Stop-Safe 'There is no existing sample manifest to recover. No network request or file change occurred.'
        }
        $script:CurrentPhase = 'reading the existing local sample manifest'
        try { $script:Manifest = Get-Content -LiteralPath $script:ManifestPath -Raw | ConvertFrom-Json -ErrorAction Stop }
        catch { Stop-Safe 'The existing sample manifest could not be read safely; no files were changed.' }
        if ($script:Manifest.schema_version -ne 1 -or [string]$script:Manifest.sample_id -cne $script:SampleId) {
            Stop-Safe 'The existing sample manifest belongs to a different sample; no files were changed.'
        }
        if ($null -eq $script:Manifest.files) { $script:Manifest.files = @() }
        $recoveredCount = Recover-StagedManifestRecords
        Write-Output "LOCAL RECOVERY COMPLETE: $recoveredCount staged receipt record(s) verified and adopted. No network, Earthdata login, or raster download occurred."
        return
    }

    $script:CurrentPhase = 'checking public NASA catalog metadata'
    Write-Output 'Checking the four exact public NASA catalog receipts...'
    foreach ($metadataSpec in $metadataSpecs) {
        $metadataUri = [uri]("https://cmr.earthdata.nasa.gov/search/granules.umm_json?concept_id%5B%5D=$($metadataSpec.ConceptId)&page_size=1")
        try { $document = Invoke-RestMethod -Uri $metadataUri -TimeoutSec 30 }
        catch { Stop-Safe 'The public NASA catalog request failed. No credentials or imagery were requested.' }
        $items = @($document.items)
        if ($items.Count -ne 1 -or [string]$items[0].umm.GranuleUR -cne $metadataSpec.GranuleUr) {
            Stop-Safe 'NASA catalog identity did not match this fixed research sample. No imagery was requested.'
        }
        $normalizedBody = ConvertTo-Json -InputObject $document -Depth 100
        try { $roundTrip = $normalizedBody | ConvertFrom-Json -ErrorAction Stop }
        catch { Stop-Safe 'NASA metadata could not be preserved as a local JSON receipt. No imagery was requested.' }
        if (@($roundTrip.items).Count -ne 1 -or [string]$roundTrip.items[0].umm.GranuleUR -cne $metadataSpec.GranuleUr) {
            Stop-Safe 'The local JSON receipt did not preserve the exact CMR granule identity.'
        }
        $metadataBodies[$metadataSpec.ConceptId] = $normalizedBody
        foreach ($asset in @($assetSpecs | Where-Object { $_.ConceptId -ceq $metadataSpec.ConceptId })) {
            $dataLinkMatches = @()
            foreach ($link in @($items[0].umm.RelatedUrls)) {
                if ([string]$link.Type -cne 'GET DATA') { continue }
                try { $candidate = [uri]$link.URL } catch { continue }
                if ($candidate.Scheme -eq 'https' -and $candidate.IsDefaultPort -and
                    $candidate.Host -ceq 'data.lpdaac.earthdatacloud.nasa.gov' -and
                    [string]::IsNullOrEmpty($candidate.Query) -and
                    [string]::IsNullOrEmpty($candidate.UserInfo) -and
                    $candidate.AbsolutePath -ceq $asset.ExpectedPath) {
                    $dataLinkMatches += $candidate
                }
            }
            if ($dataLinkMatches.Count -ne 1) { Stop-Safe "The catalog did not identify exactly one approved file for $($asset.Name)." }
            $script:AssetUris[$asset.Name] = $dataLinkMatches[0]
        }
    }

    if ($PreflightOnly) {
        Write-Output 'CMR PREFLIGHT COMPLETE: all four exact granules and ten expected TIFF paths matched public metadata.'
        Write-Output 'No Earthdata login, output folder, metadata file, or raster was created.'
        return
    }

    if (-not (Test-Path -LiteralPath $script:OutputDirectory -PathType Container)) {
        New-Item -ItemType Directory -Path $script:OutputDirectory | Out-Null
    }
    if (Test-Path -LiteralPath $script:ManifestPath -PathType Leaf) {
        $script:CurrentPhase = 'reading the existing local sample manifest'
        try { $script:Manifest = Get-Content -LiteralPath $script:ManifestPath -Raw | ConvertFrom-Json -ErrorAction Stop }
        catch { Stop-Safe 'The existing sample receipt could not be read; existing files were left untouched.' }
        if ($script:Manifest.schema_version -ne 1 -or $script:Manifest.sample_id -cne $script:SampleId) {
            Stop-Safe 'The existing sample receipt belongs to a different sample; nothing was overwritten.'
        }
        if ($null -eq $script:Manifest.files) { $script:Manifest.files = @() }
    }
    else {
        $otherItems = @(Get-ChildItem -LiteralPath $script:OutputDirectory -Force)
        if ($otherItems.Count -gt 0) { Stop-Safe 'The output folder contains files without a ForestProof receipt. Nothing was overwritten.' }
        $script:Manifest = [pscustomobject]@{
            schema_version = 1
            sample_id = $script:SampleId
            created_utc = [DateTime]::UtcNow.ToString('o')
            updated_utc = [DateTime]::UtcNow.ToString('o')
            files = @()
        }
        Save-Manifest
    }

    $recoveredCount = Recover-StagedManifestRecords
    if ($recoveredCount -gt 0) {
        Write-Output "Recovered $recoveredCount verified record(s) from an interrupted local manifest update."
    }
    foreach ($record in @($script:Manifest.files)) {
        if ($script:AllowedNames -cnotcontains [string]$record.name) {
            Stop-Safe 'The existing receipt contains an unexpected file name; no files were changed.'
        }
    }

    foreach ($metadataSpec in $metadataSpecs) {
        Save-TextReceipt -Name $metadataSpec.ReceiptName -Body $metadataBodies[$metadataSpec.ConceptId] -ConceptId $metadataSpec.ConceptId
    }

    $script:CurrentPhase = 'checking local raster receipts'
    $pending = @()
    foreach ($asset in $assetSpecs) {
        if (-not (Test-VerifiedExistingFile -Name $asset.Name)) { $pending += $asset }
    }
    $script:CurrentPhase = 'calculating the existing raster transfer size'
    $rasterRecords = @($script:Manifest.files | Where-Object { $_.kind -ceq 'raster' })
    if ($rasterRecords.Count -gt 0) {
        $totalRecord = $rasterRecords | Measure-Object -Property bytes -Sum
        if ($null -ne $totalRecord.Sum) { $script:CommittedRasterBytes = [long]$totalRecord.Sum }
    }
    if ($script:CommittedRasterBytes -gt $script:MaxSampleBytes) {
        Stop-Safe 'The existing sample exceeds the transfer cap; no files were changed.'
    }

    if ($pending.Count -gt 0) {
        $script:CurrentPhase = 'loading HTTP support'
        Add-Type -AssemblyName System.Net.Http
        $script:CurrentPhase = 'opening the local Earthdata credential prompt'
        Write-Output 'The public metadata is ready. Enter your Earthdata Login only in the local masked prompt; the helper does not save it.'
        $credential = Get-Credential -Message 'ForestProof local NASA sample download. Enter your Earthdata Login here. The password stays in this local prompt; no credential is printed or saved.'
        if ($null -eq $credential) { Stop-Safe 'CANCELLED: no NASA login information was submitted.' }
        $networkCredential = $credential.GetNetworkCredential()
        $script:CredentialCache = [System.Net.CredentialCache]::new()
        $script:CredentialCache.Add([uri]'https://urs.earthdata.nasa.gov/', 'Basic', $networkCredential)
        $networkCredential = $null
        $script:CurrentPhase = 'preparing the scoped Earthdata Login session'
        $script:HttpHandler = [System.Net.Http.HttpClientHandler]::new()
        $script:HttpHandler.AllowAutoRedirect = $false
        $script:HttpHandler.UseCookies = $true
        $script:HttpHandler.CookieContainer = [System.Net.CookieContainer]::new()
        # Direct LP DAAC HTTPS downloads can redirect through Earthdata Login.
        # Basic credentials are available only for this exact HTTPS auth origin.
        $script:HttpHandler.Credentials = $script:CredentialCache
        $script:HttpHandler.PreAuthenticate = $true
        $script:HttpClient = [System.Net.Http.HttpClient]::new($script:HttpHandler)
        $script:HttpClient.Timeout = [TimeSpan]::FromMinutes(10)
        $credential = $null
        Write-Output 'Earthdata credentials are held in memory and scoped to the exact HTTPS login host urs.earthdata.nasa.gov.'
    }
    else {
        Write-Output 'All ten raster files already match their local receipts; no NASA login is needed.'
    }

    $downloaded = 0
    $skipped = 0
    $position = 0
    foreach ($asset in $assetSpecs) {
        $position++
        if (Test-VerifiedExistingFile -Name $asset.Name) {
            $skipped++
            continue
        }
        $script:CurrentPhase = 'downloading and validating a NASA raster'
        Write-Output "Downloading file $position of $($assetSpecs.Count): $($asset.Name)"
        $result = Save-Raster -Asset $asset -SourceUri $script:AssetUris[$asset.Name]
        if ($result -eq 'downloaded') {
            $downloaded++
            if (-not $script:EarthdataAccessConfirmed) {
                Write-Output 'NASA authorized and supplied the first validated file; credentials were not saved.'
                $script:EarthdataAccessConfirmed = $true
            }
        }
        else { $skipped++ }
    }
    Write-Output "DOWNLOAD COMPLETE: $downloaded TIFF file(s) downloaded; $skipped verified file(s) reused."
    Write-Output 'Four public CMR source receipts and a local SHA-256 manifest are saved beside the TIFFs.'
    Write-Output 'The files remain in Downloads. No password, access token, signed URL, or temporary key was saved.'
    Write-Output 'This is a local research sample, not live-feed activation or a ground-confirmed event.'
}
catch {
    $safeMessage = [string]$_.Exception.Message
    if ($safeMessage.StartsWith('SAFE:', [StringComparison]::Ordinal)) {
        Write-Output ('SETUP DID NOT COMPLETE: ' + $safeMessage.Substring(5))
    }
    else {
        $phase = [string]$script:CurrentPhase
        if ([string]::IsNullOrWhiteSpace($phase)) { $phase = 'a local processing step' }
        Write-Output "SETUP DID NOT COMPLETE: the local NASA sample operation failed while $phase. No response body, signed URL, password, token, or temporary key was displayed."
    }
    exit 1
}
finally {
    $credential = $null
    $networkCredential = $null
    if ($null -ne $script:HttpClient) { $script:HttpClient.Dispose() }
    if ($null -ne $script:HttpHandler) {
        $script:HttpHandler.Dispose()
    }
    $script:CredentialCache = $null
}

exit 0
