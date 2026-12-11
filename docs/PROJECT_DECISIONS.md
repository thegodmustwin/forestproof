# ForestProof — decision and context ledger

## Retention expiry is a review trigger, not a delete instruction — 11 December 2026

Build the first retention tool as a read-only inventory over one authenticated encrypted recovery snapshot. It may identify records whose source retention deadline passed, policy was superseded/withdrawn, evidence objects do not match case metadata, or whose dependent owner-case records need review. It must not infer the appropriate retention of human-authored decisions from a satellite provider's source-byte term, and must not delete or rewrite append-only receipts, policies, or audit history.

No erasure may be claimed from one bundle. Other recovery bundles, provider-hosted copies, machine snapshots, public projections, exported dossiers, and Environmental Memory must be enumerated and handled under separately reviewed rights. Any future purge must first define what can be removed versus retained as a digest/tombstone, preserve a defensible audit record, account for all copies, and prove recovery remains valid. The inventory's output is aggregate-only and plans zero mutations. This decision approves the tool, not any provider retention or publication term, source-data intake, deletion, or production activation.

## Exact operating geometry and trusted validator are import gates — 11 December 2026

Every LIVE policy that can authorize an import must bind the exact WGS84 operating geometry to its immutable revision and digest. Every imported record must be fully covered by that geometry and accepted by code-registered validation for its exact source, product, validator ID and validator version. Receipt-supplied `PASS` values, runtime policy data and catalog footprints are not enough. Use one production registry for import, owner reads and recovery; keep it empty until the source adapter and validator are reviewed together. Recovery must re-run the validator on the retained receipt rather than trust only a stored validation label. Policy v1 may remain readable for historical compatibility but cannot authorize new LIVE imports.

This records code provenance and spatial containment, not permission, legal boundaries or source science by itself. No area, provider, access cost, retention/publication right, feed activation, merge or deployment is approved by this decision. See [LIVE area and validator contract](LIVE_AREA_VALIDATION.md).

## Single-owner session boundary — 11 December 2026

Build the first LIVE identity layer as a separate, single-owner API session service rather than extending synthetic `owner_demo` assertions or accepting a caller-supplied organization header. The API requires its server-to-server token in addition to the human credential; keep that token out of browser code. Use an scrypt password verifier, opaque HMAC-hashed session tokens, a host-only Secure/HttpOnly/SameSite=Strict cookie, exact HTTPS Origin and CSRF for mutations, idle/absolute expiry, bounded failed-login delay, and a private auth database distinct from both case databases. Make malformed-login responses generic and non-cacheable. Do not store plaintext passwords, cookies, CSRF tokens, or raw client addresses in SQLite.

This is a narrow foundation, not authorization to enable LIVE or call it production-ready. The API still has no integrated web login/proxy, LIVE case/evidence storage, credential provisioning, or restore path; all LIVE data routes remain unavailable even after a successful login. Keep the candidate behind code review and CI. The next step is a same-origin proxy/UI, followed by isolated storage and independently verified recovery. See [owner-auth design and limits](OWNER_AUTH_FOUNDATION.md).

## Operation Living Earth queue architecture — 11 December 2026

Start the autonomous acquisition foundation with the Python standard library and a dedicated, file-backed SQLite queue. This is appropriate for the single-owner, low-volume pilot while keeping operating cost and setup small; it avoids adding Redis, a broker, Celery or distributed infrastructure before measured workload needs them. Use transactional `BEGIN IMMEDIATE` state changes, expiring leases, stable idempotency, bounded attempts/bytes/requests, append-only audit events, and compare-and-swap source checkpoints. Disable claims by default and reject the configured/default DEMO database. Source adapters must remain separate and source-specific; queue state is not source evidence and cannot establish permission, scientific validity, or authenticity.

This decision authorizes the local engineering design only. It does not approve a provider, area, source query, production credential, paid service, LIVE activation, public publication, or deployment. Revisit the storage engine when measured concurrency, throughput, backup, or operational requirements exceed this single-host model. See [Operation Living Earth](OPERATION_LIVING_EARTH.md).

## Pre-merge archive integrity clarification — 11 December 2026

The public reader recomputes the canonical content digest for each exact archived observation version, excluding later check/retrieval timestamps. This detects a mismatch between published record content and its version ID. A plain SHA-256 digest is not a signature and cannot prove source authenticity, capture provenance, policy approval, or the truth of a measurement. Keep the reader opt-in and the real archive disabled until source/area approval and the separate operational controls exist.

## Exact-version public memory and Sentinel rights checkpoint — 10 December 2026

Public archive links identify both the stable observation and the exact SHA-256 version. The public catalog projects every version with an explicit grant under the active policy, records its revision number and whether it is the latest revision captured in the ledger, and never maps an ambiguous unpinned legacy URL to a preferred version. Expired, missing or invalid catalogs disable the archive while leaving the rolling report separate. This contract is v3 and remains an unmerged, undeployed candidate.

The Copernicus Sentinel legal notice provides a strong general basis for lawful public reuse of derived Sentinel-2 visibility measurements with the required modified-data attribution. Earth Search is free-to-use but best-effort; the AWS dataset registry reports historical backfill paused. Public access without an AWS account does not settle ForestProof's transfer/hosting costs. Record the exact review and remaining evidence in [the 10 December source review](ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md). Do not treat this research as approval to ingest or activate a production archive: retain the fail-closed gate, provisional-area label and owner's explicit policy decision.

## Durable observation identity and gated memory — 9 December 2026

Treat a public observation link as a request for one exact source/date/grid/product record. Stable identity must include a validated provider item when available; date/grid fallback is limited to non-archival report cases. If the record is outside the current report/archive, explain that it is unavailable and never silently choose a clearer or newer pass. The current report remains a one-to-three-acquisition rolling projection.

Environmental Memory is a separate, source-and-area-specific capability. Retention, derived measurements, source metadata publication and measurement publication need explicit reviewed permission, pinned terms and attribution. The first SQLite module is a local candidate and may not ingest or publish until policy is actually verified; it does not imply that source ownership, licensing or the provisional Geta rectangle authorizes retention or redistribution. Keep the service on the current rolling projection until a reviewed cumulative catalog is available. No deployment or launch scope changes by this decision.

## Planet to landscape to evidence — 20 November 2026

The owner supplied a detailed Living Atlas 2 transformation directive and authorized replacing misaligned visual elements. Deliver a connected planetary entrance and real Geta atlas first; preserve the existing observation report, source semantics and protected workflows. MapLibre stays within the existing stack. Use bounded self-hosted terrain with inspected source rights instead of introducing a paid map service. Keep clear performance budgets and a functional 2D/no-WebGL experience. The historical research extent may be displayed as a provisional research rectangle; it must not become an official forest boundary or a claim of live alert eligibility.


## Dark public workbench and concept integrity — 20 November 2026

The owner supplied an immersive dark mint observation/dossier concept after requesting a clearer product journey. Use its depth and hierarchy to support real observation imagery, evidence interpretation and connected human review. Do not turn illustrative anomaly polygons, canopy patches, coverage percentages, radar thresholds or topography into claimed measurements. Geta is the provisional Kenyan research area and public visibility is an optical Sentinel-2 diagnostic. A public practice export must remain explicitly fictional and unsigned; actual verification signatures require a real identity and integrity model.


## Public product understanding - 19 November 2026

The owner rejected sending visitors to GitHub for the product tour, research and explanations. Those are now on-site experiences. Main navigation and primary actions must remain on the product; external links are optional citations and developer material. Meaningful visuals must explain actual observations, measured comparisons or a clearly labelled fictional workflow. The static image comparison preserves exact dates and provenance; it must not masquerade as selected-pass live imagery.


## Living Atlas design evolution — 19 November 2026

The owner requested the orbital observatory, understandable pass explorer, persistent map, evidence laboratory and record-backed lineage described in the new design assessment. Reuse the existing Next.js/MapLibre/API stack and the existing Contabo host. A locally served, credited NASA historical composite provides the Earth view. Optional terrain uses the documented anonymous Mapzen terrain route. Preserve the current source qualifications, data labels, private review and recovery requirements.

This is the compact record of durable owner choices and important unresolved facts. Keep it current; do not use it to imply an implementation is complete.

## NASA DIST-HLS first for bounded source qualification — 2026-12-07

Prioritize NASA OPERA DIST-ALERT-HLS V1 as the first source to qualify for ForestProof 1.0, while retaining RADD and GLAD-L as alternatives. This is a reversible research order, not source activation or a declaration that the product is production-ready. The reason is concrete sample access, recent HLS footprints over the provisional research area, product-specific CC BY 4.0 terms, and no listed source subscription. The remaining coverage, repeatability, geography, cost-to-operate, owner identity, storage and recovery gates are recorded in `docs/DIRECT_SOURCE_EVALUATION.md`.

Do not treat OPERA DIST-S1 as a current radar fallback for this area: its 2026-12-07 CMR check had no 4 November–7 December footprints and its newest local-window acquisition was 28 March 2026. Revisit if newer catalog entries appear or RADD/GLAD-L qualification changes.

## Confirmed owner choices

| Date | Decision | Consequence |
| --- | --- | --- |
| 2026-12-07 | Prioritize NASA OPERA DIST-ALERT-HLS V1 as the first source to qualify for ForestProof 1.0; keep RADD and GLAD-L as alternatives. | This changes engineering order only. The source is not activated or accepted for the pilot. Repeat usable coverage, approved geography, product attribution, operating cost, owner identity, isolated live storage, receipt/replay and recovery gates remain open; see `docs/DIRECT_SOURCE_EVALUATION.md`. |
| 2026-11-10 | Use the existing Contabo VPS `vmi3711898` as the target for future ForestProof hosting; OVH is the previous host. | Laptop read-only strict-host-key SSH reached that hostname. Preserve existing projects, services and private RDP tunnel; do not use `content-engine-vps` (the old OVH alias). Backup transfer and Cloud access are unverified. |
| 2026-10-29 | Keep moving without waiting indefinitely for an official Geta GIS boundary; the owner accepts a provisional approach. | A future owner-only pilot may monitor an explicitly labeled broader region after the area assumptions, permitted data use, coverage and pilot controls are verified. Do not represent the coarse rectangle as a forest boundary or claim that a pixel lies inside Geta Forest. The current research envelope is not yet activated for LIVE use. |
| 2026-10-26 | Keep momentum while KFS boundary and provider access questions are pending by using the PFMP's published coordinate extent as a provisional Geta research envelope. | Use only for source-coverage research and engineering dry-runs. It is not a forest boundary, not approved for live filtering, and does not settle data reuse, API cost, legal scope, or alert validity. Replace it when authoritative GIS geometry and terms are verified. |
| 2026-10-26 | Initially prioritize GFW RADD for the first feed adapter; keep GLAD-L as a comparison and defer GFW Integrated Alerts. | This was the earlier engineering order based on RADD's Sentinel-1 radar and documented scope. It was superseded on 2026-12-07 by the NASA DIST-HLS-first qualification decision above. RADD remains an alternative; validate native eligibility, terms and cost before any record query or LIVE use. |
| 2026-10-25 | Use the owner's personal GitHub account thegodmustwin and initially private repository thegodmustwin/forestproof; default branch is main. | Historical initial visibility choice, superseded by the owner's later request to make the repository public. The current repository is public; secrets, private case data and credentials remain excluded. |
| 2026-10-25 | Continue development in Codex Cloud to reduce laptop capacity pressure. | Prepare a repository-backed Cloud environment; preserve context in GitHub because desktop chat history is not the project source of truth. |
| 2026-10-25 | Do not make local Docker a prerequisite for the owner's workflow. | Prefer Cloud setup and CI-equivalent Python/npm checks. Docker Compose may remain for optional use. |
| 2026-10-25 | The first production pilot is owner-only and requires a live provider feed. | Build for one authenticated owner first; do not treat a manual-only observation workflow as satisfying the pilot requirement. Verify an appropriate record-level feed before enabling LIVE. |
| 2026-10-25 | Prefer the existing OVH VPS for eventual hosting; its hostname is temporary. | Historical hosting decision, superseded by the 2026-11-10 Contabo choice above. |
| 2026-10-25 | Railway is not the owner's current hosting preference. | Railway guide is historical; do not follow it unless the owner changes the decision. |

## Current implementation decisions — 2026-12-11

- The owner-facing LIVE import accepts only an opaque completed worker job ID. The browser cannot supply observations, source identity, policies, receipts, geometry or digests. Server-side code resolves and verifies the private worker job, immutable receipt, exact current policy and normalized record before import.
- LIVE observations are stored with append-only receipt/policy/area/job lineage in schema v2. Same-job replay is idempotent. A fixture/rehearsal result is never eligible for LIVE import. The feature stays disabled by default; this bridge does not activate a provider or imply that a real source is approved.
- Owner reads must revalidate the exact current policy and retention window, not just the approval state at ingestion. If the policy is suspended, superseded or expired, the record becomes unavailable. Automated cross-store expiry deletion remains required before real data use.

## Product decisions and hypotheses

- Build an evidence-and-accountability layer that uses existing observation infrastructure rather than competing first on global satellite coverage.
- Start with the Aberdare water tower / Geta context, while treating the map boundary and any individual disturbance as unverified until a lawful source supports them.
- Prefer a private institutional workflow with a carefully governed public-interest surface. Initial customer hypothesis: an organization already responsible for a forest, watershed, restoration programme, or environmental compliance. This is not validated customer demand.
- The core workflow is observation → evidence/context → human-owned case → authorized action → follow-up → evidence-bounded outcome.
- DEMO-first development is acceptable only when every synthetic item is unmistakably labeled; live providers must never silently fall back to fabricated observations.
- Use a relational/PostGIS architecture when justified; do not adopt a graph database merely because the long-term product asset is called an outcome graph.
- No recurring paid service, public deployment, external outreach, or consequential legal/enforcement communication is authorized merely by inclusion in a roadmap.

## Historical claims requiring fresh verification

The original prompts mention October 2026 court reporting, a reported logging restriction, and an expected Geta Forest visit. They are preserved in docs/origin/ as historical prompt content. No official order, case number, operative text, current scope, amendment, or qualified legal review is present in the current implementation. Do not display or apply the reported restriction as current law without independent authoritative verification.

The prompts also discuss candidate providers, grants, customer types, and market scores. These are research hypotheses from the source prompts, not validated feed access, grant eligibility, partnership, pricing, or commercial traction. See the current evidence in the respective domain docs.

## Operational facts still to establish

- Contabo `vmi3711898`: on 2026-11-10 a read-only SSH test from the owner's laptop succeeded with its existing key and strict host-key checking; the host reported Ubuntu 24.04.5 LTS and RDP was listening on loopback. Cloud access, current service/port inventory, firewall, deployment, and transfer and restore verification of the owner's reported laptop backup remain open. The desktop uses `ubuntu` and an SSH tunnel according to the owner; keep RDP private, preserve other services, and never use `content-engine-vps` for Contabo.

- OVH service details: a prior session inspected the server and verified HTTPS for the deployed synthetic preview. Current access, server state, backup/restore and the production deployment path remain to be established.
- Codex Cloud: environment setup and CI-equivalent checks completed in the onboarding task; saved install/start instructions are present. Fresh-task restoration is not independently verified, and a narrow egress allowlist for public source documentation awaits review/publication.
- Data: a lawfully usable and accurately labeled area, one suitable record-level source, product license and attribution, latency/coverage, successful bounded request and provenance. A PFMP-derived provisional envelope supports non-operational research today; a wider-area pilot can be considered without asserting an official forest boundary once its remaining gates pass.
- **GNW account update (2026-11-11):** The owner supplied a screenshot of the laptop setup reporting successful creation and Windows CurrentUser DPAPI-protected storage of an API key, after successful email/password authentication and a zero-item existing-key check. The reviewed helper is designed to read back and verify its encrypted file before reporting success. A subsequent nonsecret metadata check independently confirmed that the protected file exists and the pending marker is absent; the key itself and live-record access were not independently tested. The protected file is `%LOCALAPPDATA%\ForestProof\gnw-api-key.secure.txt` on that Windows account. It is not automatically available to Codex Cloud or Contabo. Never put the key, its file, passwords or tokens in chat, Git, logs or screenshots. No alert-record query or feed activation was made. API price, quota, applicable terms, attribution, retention, source coverage and real feed access remain unverified; no paid subscription is authorized.
- Product validation: first legitimate practitioner interview, design partner, pilot criteria, and willingness to pay.
- Production security: authentication, role boundaries, tenant isolation, object-store access, retention, backup and restore, monitoring, incident handling.

Do not put server passwords, SSH private keys, personal evidence, or access tokens in this ledger or in Git.

## Decision entry template

    Date:
    Decision:
    Reason / evidence:
    Alternatives:
    Consequences:
    Revisit when:



## 2026-10-28 owner direction

Historical direction, superseded on 2026-11-10 by the Contabo target: continue toward an owner-only pilot with a verified live feed. The owner reports Ubuntu 24.04 and working remote desktop access. Preserve existing VPS services and remote desktop; inventory the host before proposing changes. Codex Cloud environment publishing is not a prerequisite for OVH. Check any new paid service cost with the owner, and never request passwords, API keys, or private keys in chat. This direction authorizes pilot preparation; the source, authentication, backup, and host-readiness gates still require evidence.


### Owner-provided OVH terminal screenshot, 2026-10-28

The owner showed a terminal on host vps-8071f70a reporting Ubuntu 24.04.4 LTS. The screenshot's TCP listener list shows port 22 on IPv4/IPv6 wildcard addresses, port 3389 bound to 127.0.0.1, and port 3350 bound to IPv6 loopback. SSH, xrdp, xrdp-sesman, Docker and containerd services were running. Ports 80 and 443 were not shown as TCP listeners in that snapshot. This does not establish firewall reachability, TLS, UDP listeners, container inventory, backup state, SSH authentication, service ownership, or future port availability. Preserve the existing remote desktop, SSH and container services.


### Read-only SSH inventory, 2026-10-28

The agent verified the ED25519 host fingerprint against the owner's VPS terminal screenshot and connected as ubuntu using existing local SSH credentials; no password or key was shared. Ubuntu reported Python 3.12.3 and Git 2.43.0. Root filesystem had approximately 90 GB available. The UFW status reported active, default deny incoming, with a rate-limited SSH rule; the screenshot showed xrdp listening on loopback. Docker and containerd were running, and sudo docker ps -a returned no containers at that moment. Node, npm, GitHub CLI, Caddy, nginx and Apache were not found on the account's PATH. No application backup was verified by the timer inventory; other backup mechanisms and OVH snapshots remain unknown. Firewall reachability, ports, running services and containers can change and must be rechecked before changes. This was read-only; no service, firewall or VPS software was changed.


## 2026-10-28 time-sensitive shared synthetic preview

The owner requested a shareable friends-and-family test today. A password-protected synthetic preview was deployed to the existing OVH hostname to support feedback while the live feed, authorized AOI, production storage, backups and identity controls remain open. This does not change the decision that an owner-only live pilot requires verified data and protected production operation, and it is not a claim of production readiness. No paid service or provider activation was added.
