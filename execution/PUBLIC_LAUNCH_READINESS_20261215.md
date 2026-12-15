# ForestProof public launch readiness — 15 December 2026

## Decision

**The public research preview is ready to share for feedback. The owner-only live pilot and a public live-data launch are not ready.** These are different release claims and should not be conflated.

No new ChatGPT assessment is required to continue. The remaining blockers are evidence, source permission/coverage, and deployment/operational acceptance—not missing context or a failed development environment.

## What a visitor can use today

The existing Contabo site responded successfully over HTTPS on 15 December. The intended public entry is [`/welcome`](https://vmi3711898.contaboserver.net/welcome), not `/`. The homepage says this is a public research preview, uses real geography and sampled satellite visibility, has a fictional practice case, and has no active live forest-disturbance monitoring. Public routes checked returned HTTP 200: `/welcome`, `/atlas/geta`, `/visibility`, `/tour`, `/research`, and `/guide`. The protected command center and private routes checked returned HTTP 401 without authentication. That separation is expected; changing `/` to public is not required for a visitor launch.

Suggested shareable description:

> ForestProof is a public research preview of an evidence-and-response workflow. Explore sampled satellite visibility, then try a fictional case to see how an observation can be reviewed and followed up. It is not currently a live forest-disturbance alert service.

The repository is already public: [thegodmustwin/forestproof](https://github.com/thegodmustwin/forestproof). The open First Light research PR #79 remains draft and unmerged. Candidate commit `263662c` was pushed by fast-forward after merging the four remote documentation commits without force-pushing; the merge restored the intact local status file. Fresh hosted [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/49616751626) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/49616751614) both passed on that head. PR #79 has no submitted reviews or inline review threads. The operational code is still in stacked draft PRs and not on `main` merely because the branch exists.

## Launch gates

| Gate | State | Evidence still required |
| --- | --- | --- |
| Public research pages | **Available as preview** | Collect visitor feedback; keep the preview's no-live-data statement visible. |
| One approved operating area | **Open** | Name and justify one area; verify the boundary and provider eligibility. The Geta rectangle remains provisional and is not an official forest boundary. |
| Recurring source and usable coverage | **Open** | Demonstrate repeated usable observations and suitable freshness for the same area; distinguish not-assessed, cloud/mask, no candidate, and candidate-found outcomes. The 12 December NASA sample did not assess the sampled area as land. Three scenes do not establish normal cadence. |
| Source terms and operating cost | **Open** | Resolve product use, access controls, Kenya processing/retention, attribution, publication, transfer and total hosting/backup/bandwidth costs. No feed has been activated and no paid service has been approved. |
| Automated ingestion and trusted validation | **Not operational** | The queue/import foundation is a draft candidate; no production provider runner/scheduler is connected and the production trusted-validator registry is empty. LIVE flags default off. |
| Owner-only production identity and LIVE storage | **Not deployed** | Owner-auth and isolated-store code exist in the draft stack, but production credentials/configuration and server deployment are not verified. The existing public demo is not the live store. |
| Genuine owner case | **Not complete** | Carry one real permitted source record through review, a recorded action and dated follow-up, with source-linked dossier and correct uncertainty labels. The local historical practice case and its Windows backup are not a production LIVE case. |
| Independent production recovery | **Not complete** | Restore the complete LIVE case, auth, queue, policy, receipts and evidence to an independently controlled destination and verify it. The owner's Windows recovery exercise does not prove Contabo or LIVE recovery. |
| Public live projection and operations | **Not active** | Publish only approved fields with attribution, freshness/gap/unavailable/withdrawal states; verify private-route isolation, monitoring, incident response, retention and deployed-release rollback. |

## Source position

OPERA DIST-HLS has a credible research path: the product-specific AWS registry lists CC BY 4.0 and `RequesterPays: false`; the owner completed a local 10-file sample and authenticated metadata checks. Those facts do **not** qualify the area, establish repeat usable coverage, or price the full service. The Product Specification carries an export-control notice whose scope for product files, derivatives and Kenya-hosted processing remains unresolved in project records. Do not copy the owner's sample to Contabo or publish derived live results until handling is settled. See the [source review](../docs/DIRECT_SOURCE_EVALUATION.md), the [adapter limits](../docs/NASA_DIST_HLS_ADAPTER.md), and the [prepared LP DAAC question](../docs/OPERA_SOURCE_HANDLING_INQUIRY_DRAFT.md).

RADD remains a candidate, not a fallback already cleared for use. Its dataset licence is separate from GNW API access. The key was reported protected on the owner's Windows account; no server copy, record query, price, quota, or RADD area coverage has been verified. Do not put the key in Git or chat. GLAD-L remains an alternative requiring the same area/coverage/terms review.

## Host and change boundary

The route audit and a read-only Contabo inventory were performed without changing services, firewall, DNS, data, or deployment. The existing HTTPS preview remains in place. Its canonical public URL works without a purchased domain; buying one is optional branding work, not a gate to share the current research preview. A read-only HTTPS header check saw `no-store`, a restrictive Content Security Policy, `Referrer-Policy: no-referrer` and `X-Frame-Options: DENY`. It did not see HSTS, and the response exposes a backend server banner. Review/remediate those two header choices and verify provider firewall/ingress policy before enabling live records. No security settings were changed. This report intentionally omits private host inventory details because the repository is public.

## Candidate verification performed locally

Checks were run against the isolated `codex/operation-first-light-nasa-hls` candidate using Python 3.12.4 and Node 20.18.1. The Python environment was created under the Windows temp directory. To preserve the checkout's incomplete existing `apps/web/node_modules`, locked Node dependencies were installed in a separate temp workspace and the app source was copied there for typecheck/build/smoke.

- API: 188 passed, 10 platform skips; two dependency deprecation warnings.
- Worker queue, policy, receipts, geometry, validators and OPERA adapter: 72 passed.
- Encrypted LIVE recovery: 18 tests, 10 passed and 8 Linux-only skips.
- LIVE retention inventory: 5 tests, 4 passed and 1 Linux-only skip.
- Private copy-register audit: 8 tests, 7 passed and 1 Linux-only skip.
- Owner-review encrypted backup/restore: 7 passed; synthetic public Atlas integrity: 4 passed; discovery projection/freshness: 4 passed.
- Web tests: 35 passed; typecheck passed; optimized production build passed; loopback fake-API production smoke passed.
- Python `pip-audit` reported no known vulnerabilities in the pinned API development requirements.

The first direct Node check exposed the incomplete in-checkout `node_modules`; the separate locked install allowed the web checks above to complete without replacing it. The local production build changed only the temp copy. The fresh hosted main workflow and raster workflow both passed on `263662c`; hosted Linux jobs cover the platform-specific recovery cases and container checks. These checks validate the candidate code, not a live provider, production deployment, security certification, or off-host LIVE restore.

## Next sequence

1. The local candidate is synchronized and tested; keep PR #79 draft until the stacked operational changes receive review. Do not merge the stack as a proxy for source or production approval.
2. Resolve source handling and total costs; in parallel, compare OPERA, RADD and GLAD-L against the same written area/freshness/terms criteria. No new raster download is needed for the immediate handling decision.
3. Pick one explicitly approved area and one source. If neither source fits, keep the site as a research preview while evaluating a better-supported provider/area; do not invent alerts.
4. Connect only the permitted source through the queue, exact immutable policy, registered source validator and idempotent scheduled import. Prove freshness and failure states.
5. Deploy the owner-only LIVE path separately from DEMO, complete one genuine case, and run an off-host restore before treating the owner pilot as ready.
6. Build/enable an allowlisted public live projection only after pilot acceptance; test anonymous access, private-route denial, attribution, stale/unavailable/withdrawn behavior, and rollback. Then decide whether to announce the live service and purchase a domain.

**Owner input that may eventually be needed:** approval to send the already prepared, narrowly scoped LP DAAC terms question if the published sources do not resolve handling. No username, password, token, API key, private key or additional download is needed for the work currently in progress.
