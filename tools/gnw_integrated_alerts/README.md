# GNW integrated-alert research snapshot

`capture_geta_snapshot.py` makes one owner-run, read-only **25-row diagnostic
sample** request against the fixed `gfw_integrated_dist_alerts/v20261220`
release. It is a local research utility only. It does not capture a complete
release and is not wired into the ForestProof API, worker, LIVE store,
scheduler, map, or Contabo deployment.

## Run on the owner's Windows laptop

From PowerShell, run:

```powershell
py -3.12 "$env:USERPROFILE\.codex\worktrees\operation-first-light\forestproof\tools\gnw_integrated_alerts\capture_geta_snapshot.py"
```

The utility reads the established research rectangle from
`%LOCALAPPDATA%\ForestProof\query_gfw_dist_alerts_geta.ps1`. It does not print
or add that rectangle to the repository. It shows the release, one-request
limit, and local output location, then waits for the exact text `RUN`. Press
Enter to cancel. After `RUN`, the GFW API key is requested through a hidden
terminal prompt. The key is not accepted as a command-line argument or
environment variable and is not written to a file. Python cannot guarantee
immediate erasure of immutable secret strings from process memory; close the
terminal after completion.

The single request has a 25-row guardrail, an 8 MiB response limit, a
45-second timeout, no automatic retry, and no redirect following. Hitting a
guardrail stops the capture without writing an output bundle. The helper keeps
only returned cell centres that fall inside the research rectangle and counts
any returned centres outside it. This local point filter does not establish
that the provider response is spatially complete.

Three owner attempts against the same pinned release returned HTTP 403 and
wrote no output. The third request was reduced from the earlier 10,000-row
ceiling and six selected fields to 25 rows and four fields (`latitude`,
`longitude`, alert date, confidence). HTTP 403 means the provider refused the
request; it is not a zero-alert result and does not by itself prove that the
API key is wrong. The local key-creation helper requested an empty `domains`
list, so a domain allowlist is unlikely if the same key was pasted. Earlier
successful PowerShell queries used `latest` with date/confidence fields only
or grouped summaries; they did not ask for coordinates. The difference between
coordinate-field access and the Python HTTP client remains unresolved. Stop
provider requests until this difference is understood. Do not paste the key or
provider response body into chat.

Successful output is written outside the repository to
`%LOCALAPPDATA%\ForestProof\GNWResearch\geta-v20261220-*` with:

- `source-response.json`: exact response body for this one selected query;
- `snapshot.geojson`: a local sample point view with provider alert date and
  confidence;
- `manifest.json`: fixed release, check time, counts, guardrails and hashes.

The output is **private research material**. Do not commit, upload, email, or
deploy it. A successful query is not proof of full coverage, a ground-confirmed
event, forest loss, an incident count, area, cause, legality, or a live feed.
The source's release/check time must stay separate from its alert dates. The
public field catalogue did not describe an intensity unit. No numeric API
quota or cost was available from the reviewed public documentation, and the
request may consume account credits or quota.

If the tool reports `CAPTURE DID NOT COMPLETE`, share only that status line
and the HTTP status if present. Never paste the API key, source response,
GeoJSON, coordinates, or individual rows into chat.
