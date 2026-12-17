# ForestProof — verified readiness and launch strategy

## Release decision — 15 December 2026

ForestProof has two different launch stages. The existing public research preview is online and ready to share for feedback at [`/welcome`](https://vmi3711898.contaboserver.net/welcome). The public research pages explain that the practice case is fictional and that live forest-disturbance monitoring is not active. The owner-only operational pilot and a public live-data service are **not ready**. The protected `/` command center is not the public homepage, and it does not need to become anonymous for the preview to be shareable.

The remaining work is not blocked by the laptop, Contabo access or missing ChatGPT context. It is blocked by source/area qualification, processing and publication terms, a connected production ingest path, deployed owner identity and LIVE storage, a genuine reviewed case, and independent production recovery. The code foundations are in an unmerged draft stack and default off. See the [15 December readiness report](../execution/PUBLIC_LAUNCH_READINESS_20261215.md) for the route check and evidence gate matrix.

## Current source qualification order — 15 December 2026

NASA OPERA DIST-ALERT-HLS V1 remains a research candidate: three local scene sets replay, a 10-file sample is integrity-checked, and authenticated metadata HEAD checks once returned HTTP 200. The 12 December sample's masks did not assess the provisional area as land. This establishes neither repeat useful coverage nor a functioning feed. The product registry lists CC BY 4.0 and `RequesterPays: false`, while the Product Specification carries a notice whose scope for product files, derivatives and Kenya-hosted processing is unresolved in project records. RADD and GLAD-L are alternatives, not cleared fallbacks. No source has an approved operating-area policy, confirmed recurring access/cost, or production validator. See the [current source review](DIRECT_SOURCE_EVALUATION.md) and [15 December launch gates](../execution/PUBLIC_LAUNCH_READINESS_20261215.md).

## Public experience update — 19 November 2026

The public visitor journey is available on Contabo at `/welcome`, `/atlas/geta`, `/visibility`, `/tour`, `/research` and `/guide`; these paths responded successfully in the 15 December read-only route check. The live data feed is not active. See [the current release record](../execution/PUBLIC_LAUNCH_READINESS_20261215.md) for the route and access boundaries. Older deployment and interface notes below are historical where superseded by that report.

The next launch milestone remains one source-qualified genuine record through actual owner review, documented follow-up and independently tested recovery. The UI release does not qualify the detector, a live record feed, publication rights or production owner authentication. Keep those source, identity and storage requirements explicit while sharing the public research experience.

**Verified preview update (2026-11-13):** Contabo `vmi3711898` now serves the protected synthetic preview from pinned source `38881dc79f04de9d21997fe85dea8712ef78e91d`. The API/web release kept the existing demo SQLite volume and gateway. TLS, anonymous denial, authenticated DEMO health and source labels, gateway/API upload denial, and a private local database snapshot plus separate restore were checked; existing SSH, RDP, MariaDB and PHP-FPM stayed active. The deployed browser was not visually inspected. This does not complete the owner-only live pilot: person-level identity, separate live storage, off-host recovery and a verified, authorized feed remain open. See [the release evidence](../execution/CURRENT_STATUS.md). The older dated assessment below is historical where it describes Contabo as undeployed.

**Earlier hosting update, 2026-11-10:** The current target is Contabo `vmi3711898`; the old OVH host and `content-engine-vps` alias are historical. Read-only SSH from the laptop reached Contabo with strict host-key checking; Cloud access, safe host inventory, backup transfer and a ForestProof deployment on Contabo remain unverified. Keep RDP private via its existing SSH tunnel and preserve other services. Do not treat the old OVH preview as a Contabo deployment.

**GNW account update (2026-11-11):** The owner supplied a screenshot of the laptop setup reporting successful creation and Windows CurrentUser DPAPI-protected storage of an API key, after successful email/password authentication and a zero-item existing-key check. The reviewed helper is designed to read back and verify its encrypted file before reporting success. A subsequent nonsecret metadata check independently confirmed that the protected file exists and the pending marker is absent; the key itself and live-record access were not independently tested. The protected file is `%LOCALAPPDATA%\ForestProof\gnw-api-key.secure.txt` on that Windows account. It is not automatically available to Codex Cloud or Contabo. Never put the key, its file, passwords or tokens in chat, Git, logs or screenshots. No alert-record query or feed activation was made. API price, quota, applicable terms, attribution, retention, source coverage and real feed access remain unverified; no paid subscription is authorized.

**Assessed:** 2026-11-06 (Africa/Nairobi). Code inspected and exercised: private main `85dbc77` (handoff merge). This assessment is a plan and dated verification record, not a production release or provider authorization.

## Product and first customer

ForestProof turns a sourced environmental observation into an accountable review, documented response, follow-up and source-linked dossier. Its first commercial hypothesis is a forest/restoration project manager or contracted monitoring team with a real review/reporting duty. Public alerts are an input; the useful product is completing and retaining that review trail. No paying customer, practitioner validation, measured savings or ecological impact is established.

The first live release remains one authenticated owner, one explicitly described provisional region and one verified record-level source. A wider Geta research region can support this without claiming an official forest boundary. Do not expand into multi-organization onboarding, billing, legal determinations, public accusations or automated enforcement for this milestone.

## What is ready and what is not

| Area | Verified state | Remaining launch work |
| --- | --- | --- |
| Public preview | HTTPS pages are reachable without sign-in at `/welcome`, `/atlas/geta`, `/visibility`, `/tour`, `/research` and `/guide`; the page explains it has no live disturbance monitoring. | Keep preview wording accurate; collect user feedback. A custom domain is optional. |
| Research | NASA OPERA sample files and receipts pass local integrity/replay checks; metadata access was verified once. | Resolve handling terms; prove repeated useful coverage in one approved area; measure staleness and total costs. RADD/GLAD-L also need qualification. |
| Live workflow code | Draft default-off queue, receipt, policy, validator boundary, owner auth/store, import and encrypted recovery components exist. | Integrate a permitted provider retrieval/scheduler, register and review a real validator, deploy/configure the owner-only path, and prove failure/stale states. |
| Genuine case and recovery | A historical local practice case and owner review backup/restore were exercised on Windows. | Process one real permitted source record in the deployed LIVE environment; complete review/action/follow-up/dossier and restore the entire LIVE set off host. |
| Public live service | The existing site has public research pages and protected private routes. | Build an allowlisted live projection only after the owner pilot; verify attribution, gaps, withdrawal, security, monitoring and rollback. |

**Do not turn on live mode by adding a key to the demo.** Source authorization, area policy, cost, validator, storage, backup and publication gates must pass first. The full current checklist is [here](../execution/PUBLIC_LAUNCH_READINESS_20261215.md).

## Accounts: the minimum useful set

- **Existing personal GitHub:** already usable for private source; keep the university account separate.
- **Existing Contabo:** inventory current access, occupied ports, services and backup/restore before selecting a deployment; do not order another host by default.
- **My GNW / GFW Data API:** needed if the RADD route is selected. The owner has authenticated and the laptop helper reported creation and Windows-protected storage of a key. This does not verify feed authorization or pricing; keep secrets out of chat and Git and choose appropriate private server/environment secret handling after terms are reviewed.
- **ArcGIS:** no current application SDK/integration or established technical requirement. Do not buy credits or an upgrade for ForestProof without a demonstrated need and approval.
- **NASA Earthdata:** only if the OPERA alternative is selected and validated. Do not create it alongside MyGFW merely for completeness.
- **Copernicus account:** not required for the implemented anonymous, bounded scene-catalog lookup; scenes are context, not the requested alert feed.
- **Earth Engine, hosted auth/database/storage, email and billing accounts:** no blanket requirement for this owner-only milestone. Select only after a specific operational need, terms and cost are known.

## Delivery sequence and acceptance

### 1. Share the research preview accurately

Use the current public entry [`/welcome`](https://vmi3711898.contaboserver.net/welcome), then invite visitors to explore Geta and try the fictional walkthrough. The existing HTTPS route was checked and no server configuration changed during the 15 December readiness review. Tell visitors this is a research preview; it is not a live forest-alert product. A domain purchase is not required to share it.

### 2. Qualify the source and operating area

Resolve actual source terms, attribution, controlled access, area eligibility, repeat usable coverage, release delay, revision semantics and total cost. Use the same explicit criteria for OPERA, RADD and GLAD-L. Keep the Geta rectangle provisional until an authorized operational scope is documented.

### 3. Connect a separate owner-only LIVE path

Connect only a source whose use and cost are understood. Integrate scheduled/idempotent retrieval with immutable receipts and exact approved source/product/area policy; register an independently reviewed validator. Deploy owner authentication and isolated LIVE storage without mixing DEMO data. Keep field/personal uploads off for the first pilot unless a defined use case justifies them.

### 4. Complete a real case and independent recovery

Take one real, permitted observation through owner review, recorded action and dated follow-up. Preserve its source receipt and export a reproducible dossier. Back up the entire LIVE case/auth/policy/queue/receipt/evidence set and restore it to a separately controlled host. A successful Windows practice restore is not a substitute.

### 5. Publish an allowlisted live view

Only after the pilot passes, publish approved fields with attribution and explicit observation/check times, freshness gaps, unavailable states and withdrawal behavior. Verify private routes remain private, observe the actual deployed release, test rollback and restore, and publish a clear source/limitations page. This step needs a real release review; it is not implied by preview access.

### 6. Expand after evidence of value

Use the current research preview for selected feedback while source qualification proceeds. Invite practitioners only with the owner's explicit outreach instruction. Measure task completion and repeat use before expanding regions or promising impact. Do not describe hypothetical demand, funding, or conservation outcomes as achieved.

## UI review session

Use actual rendered behavior and one continuous task. Prioritize the monitoring screen and source detail, then the case workspace, action/follow-up, dossier, queue/dashboard and source-health page. Ask at each point: what is known, what is uncertain, what can the user do next, and what proves it was saved? Check a narrow phone view, keyboard navigation and an empty/error state alongside the normal flow.

The redesigned opening provides a strong identity. For repeated operational use, assess whether its large introduction delays the saved-case queue, especially on mobile. Do not spend the next iteration only restyling the already redesigned homepage. The useful first experience is reviewing one observation and reaching a clear next step.

## Cost and user involvement

No new paid data, hosting or other recurring service was ordered in this assessment. The RADD dataset is documented royalty-free; the GFW API fee/quota remain unknown, not assumed paid or free. Existing OVH, backup entitlement, Codex usage and GitHub Actions allowance/billing are not inspected. Display an actual budget before any paid commitment.

The useful remaining checks are (1) the applicable API price, quota and source terms, and (2) whether a secure Cloud connection to Contabo can be configured if required. Screens or text used for these checks must omit secrets. A domain purchase, ArcGIS upgrade, new database subscription or additional Cloud publication attempt is not a prerequisite to continuing code and design work.

## Verification in this assessment

- Python 3.12 API suite: 106 tests passed; one Starlette/httpx deprecation warning.
- Node 24 web suite: 19 tests passed; typecheck and production build passed.
- Isolated owner-demo browser flow: saved case, action, follow-up, closure, exact observation navigation and error/empty states passed with synthetic data. No separate Caddy gateway binary was supplied, so gateway authentication was not exercised in this run.
- Actual dashboard captures at 1440px desktop and 390px mobile were visually inspected; automated overflow and brand-bound checks passed. No WCAG certification is claimed.
- No current OVH deployment, live alert request, provider terms refresh, latest exact-commit CI status or new dependency audit was verified by these local checks. The handoff records an earlier successful GitHub run.
- Three original design skill folders were copied into this runtime's `/home/agent/.codex/skills/` and hash-verified, with concise UI-scoped user guidance. No existing skill/instruction was replaced. Repository copies remain available. The executor skill catalog still returned no entries; automatic discovery and persistence after runtime replacement/fresh-session startup are unverified. This is not account-wide sync and no reusable environment configuration was published.
