# Copernicus bounded Sentinel-1 access probe

This owner-run Windows PowerShell helper checks whether the Copernicus Data Space account can read the first 16 KiB of one Sentinel-1 VV cloud-optimized GeoTIFF (COG) over the provisional research rectangle. The rectangle is for research only, not an official Geta Forest boundary or an operational monitoring area.

## What it does

1. Searches public CDSE STAC metadata for the newest Sentinel-1 GRD item in the last 45 days intersecting that rectangle.
2. Uses the item's `s3://eodata/...` VV COG reference, not the generic full-product download link.
3. In normal mode, opens a Windows masked credential prompt for the owner's CDSE username and password.
4. Requests an OAuth token in memory, then asks CDSE's documented S3 key manager for one temporary S3 credential. It waits five seconds before accessing the object, as in CDSE's official example.
5. Signs one HTTPS S3 `GET` with a `Range: bytes=0-16383` header. It accepts the read only when the object store returns HTTP 206 and the declared and read byte counts fit the cap. It checks the TIFF byte-order/magic signature in memory. For HTTP 403, it reads at most 4 KiB of the provider error response in memory and prints only a short allowlisted error code.
6. Tries to revoke the temporary S3 credential in a `finally` cleanup. If it cannot confirm revocation, it prints a clear instruction to remove the new credential from the [CDSE S3 credential page](https://eodata-s3keysmanager.dataspace.copernicus.eu/).

It never saves the image bytes, password, OAuth token, access ID, secret, response URL or provider error body. It does not query forest-alert records, run a change detector, contact the server, create an observation, or enable a feed. If the endpoint returns HTTP 200 instead of honoring Range, the helper reads no body and stops. Do not increase the byte cap or retry by downloading the full product.

## Run on the owner's Windows computer

Open PowerShell and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
& "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\probe_sentinel1_range.ps1"
```

The first command changes execution policy only for that PowerShell process. The second runs the helper from the isolated candidate worktree; it does not modify the original `D:\FORESTPROOF` checkout.

When the Windows credential prompt appears, enter the username/email and password you use to sign into Copernicus Data Space. Keep them in that local prompt; do not paste them into chat. At the end, share only the printed result lines. If it says `ACTION NEEDED`, open the CDSE S3 credential page and revoke the credential created by this check before continuing.

To verify catalogue selection without logging in or requesting any keys or imagery, append `-MetadataOnly`:

```powershell
& "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\copernicus_direct_research\probe_sentinel1_range.ps1" -MetadataOnly
```

## Current verification boundary

On 16 December 2026, the first owner-run attempt authenticated successfully, created a temporary credential, received HTTP 403 from the object store, and confirmed revocation. No image bytes were read or saved. The cause was not captured; the first helper omitted CDSE's five-second propagation delay. The revised helper includes that delay and sanitized error-code reporting. The revised version passed PowerShell parsing, `-MetadataOnly`, and a synthetic 403 sanitizer check. The owner still needs to repeat the authenticated check. TIFF header, usable local pixels, repeated same-orbit suitability, and operating cost remain unverified.

Primary documentation: [CDSE S3 access and credentials](https://documentation.dataspace.copernicus.eu/APIs/S3.html), [CDSE STAC](https://documentation.dataspace.copernicus.eu/APIs/STAC.html), and [Sentinel-1 COG products](https://documentation.dataspace.copernicus.eu/Data/Others/Sentinel1_COG.html).
