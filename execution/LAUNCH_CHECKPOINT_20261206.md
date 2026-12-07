# ForestProof launch checkpoint — 6 December 2026

This checkpoint records the 6 December operational audit and was updated on 7 December with the completed owner-review restore result. Older dated entries below describe historical releases and checks; use it for the current public preview, source qualification, recovery and launch gates.

## What a visitor can use today

The public research preview is available at [ForestProof Welcome](https://vmi3711898.contaboserver.net/welcome). It is designed to teach a visitor how to explore dated satellite coverage and interpret its limits. Public routes checked on 6 December 2026 returned HTTP 200: `/welcome`, `/visibility`, `/discovery`, `/atlas/geta`, `/tour`, `/research`, and `/guide`. The root path `/` returned HTTP 401 and is not the visitor entry point.

The visibility page reported a successful source check on 5 December 2026 at 15:15 EAT and a latest sampled Sentinel-2 observation dated 3 December 2026. This is an optical usable-coverage report. It does not publish forest-disturbance alerts or prove forest loss, cause, legality, or field conditions. The Geta research rectangle remains provisional, not an official forest boundary.

## Runtime and repository alignment

A read-only check of Contabo on 6 December found the public web/API gateway, visibility service and refresh timer, MariaDB, PHP-FPM, SSH, and remote desktop services running. RDP remained bound to loopback. No server service, configuration, database, or deployment was changed during this check.

The public visibility service points to source `a3edd00b80c247dcc9bc01ce5a89a71b28a62ffb`; the protected synthetic web image is `37934a5d41d7f086ae11b31ade2a35b557f1b30d`. GitHub `main` is `0215a7d15736448a232f33aa78796993620d8c61`. The 13 commits between the public visibility source and current `main` change workflow files, documentation, and owner-review encrypted-backup tooling; they do not change the public web or visibility runtime. No app redeploy is needed solely to align those commits.

GitHub Actions initially reported one failure in the “Public geographic experience” browser check on `main`. A rerun of only that failed job passed, and all five workflow jobs passed on attempt 2 with no source-code change. Treat the first failure as non-reproducing for now; if it recurs, inspect the exact browser assertion instead of weakening the check. [Workflow run](https://github.com/thegodmustwin/forestproof/actions/runs/46112852934).

## Feed and area qualification

- The public RADD dataset metadata resolved to release `v20261129`, content date 29 November 2026, with metadata updated 2 December. This was metadata inspection only; no alert-record query was made and no feed was activated.
- WUR describes RADD as a 10 m Sentinel-1 disturbance product limited by a primary-humid-tropical-forest baseline. It includes natural as well as human-caused disturbance; the baseline can be locally inconsistent. WUR lists CC BY 4.0 for the dataset and requests attribution. The approximately USD 0.0075/km²/month EECU figure on WUR is a producer-side compute estimate, not a quote for ForestProof or a GNW API price. The exact Geta research area's native-baseline eligibility, usable record coverage, GNW API price/quota, and terms for our intended automated use remain unverified. See [WUR RADD details and license](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert).
- GNW/WRI requires an account API key for API requests and says each dataset has its own license and restrictions. Dataset reuse rights do not establish API access cost or quota. See [GNW terms](https://globalnaturewatch.org/terms/).
- A GLAD-L direct tile and its update marker were present when checked, but file existence/update metadata does not establish useful Geta alert pixels, repeat cadence, or reuse rights. UMD describes GLAD-L as a 30 m Landsat early indicator, updated where quality observations are acquired, and not for area estimates. See [UMD GLAD alerts](https://glad.umd.edu/dataset/glad-forest-alerts).
- Earth Engine use requires a Cloud project registered for commercial or eligible noncommercial use. No commercial plan was selected, no billing was activated, and the separate `foresight-engine` project must not be treated as a ForestProof project. See [Earth Engine access rules](https://developers.google.com/earth-engine/guides/access).

## Recovery state — restore verified 7 December 2026

The owner restored the encrypted owner-review SQLite ledger from removable storage into a new local recovery file. The restore tool verified the encrypted envelope, SQLite integrity, archived documents, source receipt and review linkage before writing. A separate read-only check confirmed case FP-RESEARCH-001, one saved review with a follow-up, and that the original receipt bytes match the existing owner ledger. Private notes and hashes were not printed.

This proves that the encrypted ledger can be restored from removable media onto the same Windows computer. It does not prove recovery after loss of the laptop or Windows profile, or independent access to the Bitwarden recovery phrase from another device. The ledger backup does not contain the ten original NASA raster files or the website/server deployment. A plaintext test restore remains locally for verification and should be removed after inspection; it is not in GitHub. This is not yet complete disaster recovery.

No passwords, API keys, recovery phrases, private receipts, or hashes belong in this public repository.

## Launch decision

**Ready to share as a research and education preview:** yes. Direct visitors to `/welcome`; explain that the dated optical coverage and research pages are real source-derived context, while the practice investigation is fictional and there is no operational live alert feed.

**Ready as a live public forest-monitoring service:** no. The launch gates are still:

1. Approve one operating area and verify source eligibility inside that exact geography.
2. Confirm automated access cost/quota, attribution, retention and redistribution terms before making provider requests or enabling ingestion.
3. Deploy person-level owner authentication and isolated durable live storage; the existing synthetic owner candidate is not production authentication.
4. Implement scheduled, idempotent ingestion with source receipts, provenance, freshness and stale/unavailable behavior.
5. Complete one genuine observation through owner review and dated follow-up.
6. Complete an independent recovery exercise on another device using independently accessible credentials, including the ledger and permitted original source evidence.
7. Publish only approved fields, then invite first users to a clearly labelled pilot.

## Next actions

1. Remove the temporary plaintext restore file after inspection, and verify access to the Bitwarden recovery phrase from a separate device without sharing it. The local ledger restore itself has passed.
2. Qualify RADD, GLAD-L and the NASA research alternative against the same explicitly bounded area using documented repeat observations, exact source terms, access cost and usable pixels. Do not activate paid usage or query alert records until those terms are understood.
3. Once one source and area pass, build the smallest source-neutral live ingestion and owner-review vertical slice. Keep it isolated from the synthetic public dataset.
4. Verify real-case provenance, stale-feed behavior, access control and an independent restore before calling the live pilot launch-ready.

The most useful immediate owner action is the restore rehearsal; no API login, new download, account creation or server change is needed for it.
