# Copernicus bounded Sentinel-1 access probe

This owner-run Windows PowerShell helper checks whether the Copernicus Data Space account can read the first 16 KiB of one Sentinel-1 VV cloud-optimized GeoTIFF (COG) over the provisional research rectangle. The rectangle is for research only, not an official Geta Forest boundary or an operational monitoring area.

## What it does

1. Searches public CDSE STAC metadata for the newest Sentinel-1 GRD item in the last 45 days intersecting that rectangle.
2. Uses the item's `s3://eodata/...` VV COG reference, not the generic full-product download link.
3. Before asking for a password, checks for an isolated Python 3.12 helper environment under `%LOCALAPPDATA%\ForestProof\cdse-s3-probe`. If it is missing, the script prints a one-time setup command; this creates a local virtual environment and installs the pinned `boto3` dependency from `requirements-s3-probe.txt`. It does not alter system Python or the project checkout.
4. In normal mode, opens a Windows masked credential prompt for the owner's CDSE username and password.
5. Requests an OAuth token in memory, then asks CDSE's documented S3 key manager for one temporary S3 credential. It waits five seconds before accessing the object, as in CDSE's official example.
6. Sends one HTTPS S3 `GET` with `Range: bytes=0-16383` through the official AWS SDK for Python (`boto3`), configured for CDSE's `default` region. The access ID, secret and object key are sent to the helper over standard input, not command-line arguments, environment variables, files or logs. It accepts the read only when the object store returns HTTP 206 and the declared and read byte counts fit the cap. It checks the TIFF byte-order/magic signature in memory. For HTTP 403, it prints only an allowlisted provider error code.
7. Tries to revoke the temporary S3 credential in a `finally` cleanup. If it cannot confirm revocation, it prints a clear instruction to remove the new credential from the [CDSE S3 credential page](https://eodata-s3keysmanager.dataspace.copernicus.eu/).

The local SDK preflight launches Python through a process API and captures both output streams in memory, avoiding PowerShell's native-command error handling. It accepts only the pinned version and prints no traceback. If an otherwise unexpected local error stops the script, it reports the fixed workflow stage and sanitized exception type. It does not print the exception message, request URL, credentials, or response body. Do not enter account credentials unless the Windows credential prompt is actually shown.

It never saves the image bytes, password, OAuth token, access ID, secret, response URL or provider error body. It does not query forest-alert records, run a change detector, contact the server, create an observation, or enable a feed. If the endpoint returns HTTP 200 instead of honoring Range, the helper reads no body and stops. Do not increase the byte cap or retry by downloading the full product.

## Run on the owner's Windows computer

Open PowerShell and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\probe_sentinel1_range.ps1"
```

The first command changes execution policy only for that PowerShell process. The second runs the helper from the isolated candidate worktree; it does not modify the original `D:\FORESTPROOF` checkout. If it prints `SETUP REQUIRED`, copy and run the single setup command it prints, then run the probe again. The setup installs the pinned AWS SDK only inside `%LOCALAPPDATA%\ForestProof\cdse-s3-probe`; it does not install a service, add a subscription, or change the original checkout.

When the Windows credential prompt appears, enter the username/email and password you use to sign into Copernicus Data Space. Keep them in that local prompt; do not paste them into chat. At the end, share only the printed result lines. If it says `ACTION NEEDED`, open the CDSE S3 credential page and revoke the credential created by this check before continuing.

To verify catalogue selection without logging in or requesting any keys or imagery, append `-MetadataOnly`:

```powershell
& "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\probe_sentinel1_range.ps1" -MetadataOnly
```

## Current verification boundary

On 16 December 2026, two owner-run attempts authenticated successfully, created a temporary credential, and confirmed revocation. Both object requests returned HTTP 403; the second returned `SignatureDoesNotMatch` after the five-second propagation wait. No image bytes were read or saved. This points to S3 signing or provider-side signature validation, rather than the account password. The candidate replaces its custom signer with CDSE's documented Boto3 SDK route to distinguish those causes. The SDK-based candidate passed both hosted workflows, but has not yet been run by the owner. TIFF header, usable local pixels, repeated same-orbit suitability, and operating cost remain unverified.

The first displayed owner run of the Boto3 candidate reached the public catalogue result, then emitted the previous generic error. The screenshot shows no Windows sign-in prompt, authentication request, temporary-key request, or cleanup result; it therefore does not indicate a bad password and does not establish whether any credential was issued. The wrapper now reports a fixed failing stage and sanitized exception class so one diagnostic rerun can locate the local failure safely.

The next owner run reported `RemoteException` during the isolated Boto3 import check, still before login. A direct local import from the same `%LOCALAPPDATA%` environment returned Boto3 `1.45.0` successfully. The preflight now uses .NET process stream capture instead of invoking Python as a native PowerShell command; no reinstall or credentials are needed for this local check.

Primary documentation: [CDSE S3 access and credentials](https://documentation.dataspace.copernicus.eu/APIs/S3.html), [CDSE STAC](https://documentation.dataspace.copernicus.eu/APIs/STAC.html), and [Sentinel-1 COG products](https://documentation.dataspace.copernicus.eu/Data/Others/Sentinel1_COG.html).
