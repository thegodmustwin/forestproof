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

## Earlier Boto3 diagnosis — superseded by the successful owner run below

Earlier custom-signature and Boto3 attempts failed before image bytes were obtained. Those failures are historical: the successful owner run documented below used the isolated Boto3 helper and verified a bounded TIFF header read with credential revocation. Keep them as debugging history only; they do not describe the current access status.

Primary documentation: [CDSE S3 access and credentials](https://documentation.dataspace.copernicus.eu/APIs/S3.html), [CDSE STAC](https://documentation.dataspace.copernicus.eu/APIs/STAC.html), and [Sentinel-1 COG products](https://documentation.dataspace.copernicus.eu/Data/Others/Sentinel1_COG.html).

## Current state — bounded access verified, science comparison pending

The owner-run Boto3 probe authenticated, retrieved exactly 16,384 bytes from the 13 December Sentinel-1C VV COG, received HTTP 206, verified the TIFF header signature, and confirmed that its temporary S3 credential was revoked. The helper kept the returned bytes and credentials in memory and saved no raster data. This confirms access to one small object range only. The exact result and next research gate are documented in [the 16 December CDSE checkpoint](../../execution/CDSE_SENTINEL1_RANGE_20261216.md).

**Do not interpret raw COG pixel values as calibrated backscatter.** CDSE documents COG_SAFE as a format conversion of original GRD measurement TIFFs. ESA's Sentinel-1 specification requires calibration LUTs to convert measurement DN values to beta0/sigma0/gamma0 and describes thermal-noise subtraction. A raw VV range is therefore not a valid dB-change measurement by itself.

### Next one-time research step: calibrated same-orbit pair

The candidate `run_s1_pair_openeo.py` selects the 1 and 13 December 2026 descending relative-orbit-152 passes from the provisional research rectangle; applies CDSE openEO `sar_backscatter` sigma0-ellipsoid processing; converts results to dB; and writes a small 10 m crop locally. It does not start until the owner reviews the current CDSE estimate and types `RUN` in the local console. It uses browser OIDC device authorization with `store_refresh_token=False`, caps derived output downloads at 16 MiB, and stores no credentials. It can summarize either date-specific multi-band GeoTIFFs or per-band outputs, and refuses to calculate paired differences when date/band identity or grid alignment is ambiguous. The client polls status without printing provider error logs and requests a stop if the job remains active beyond 45 minutes. The CDSE account's job/results may persist in its workspace until owner deletion or expiry.

Create the isolated environment and run the experiment from PowerShell:

```powershell
py -3.12 -m venv "$env:LOCALAPPDATA\ForestProof\cdse-openeo"
& "$env:LOCALAPPDATA\ForestProof\cdse-openeo\Scripts\python.exe" -m pip install --disable-pip-version-check -r "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\requirements-s1-openeo.txt"
& "$env:LOCALAPPDATA\ForestProof\cdse-openeo\Scripts\python.exe" "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\run_s1_pair_openeo.py"
```

The browser device flow displays a URL and code; sign into CDSE in the browser and approve the device. Keep the password in the browser. Review the estimate before typing `RUN`; pressing Enter cancels the unstarted job. Outputs stay under `%LOCALAPPDATA%\ForestProof\Research\cdse-s1-pair-20261201-20261213`. After completion, share only the final status; no device code, token, or image data is needed in chat.

The report contains per-date valid-pixel summaries and same-grid descriptive VV/VH differences only. It is not a detector, a benchmark against independently documented change/control data, ground confirmation, a public alert, or a feed. The project still needs source terms/retention/publication review, a qualified area, repeatability, a documented change/control benchmark, a real owner workflow, and independent recovery before a live launch.
