# ForestProof — full product vision and independent consultation brief

**Prepared:** 26 December 2026 (Africa/Nairobi)  
**Purpose:** Give a new reviewer enough context to understand ForestProof's ambition, the product that exists, the limits of the evidence, the current local redesign, and the questions that most need independent challenge.

## Read this status distinction first

There are three different things that can easily be confused:

1. **The deployed public product** is the 24 December 2026 release on Contabo. Its fixed Geta study contains real, dated Sentinel-2 visibility measurements. The rolling public report is a separate experience. The public site does not offer a qualified live forest-disturbance alert service. The protected case application is a synthetic engineering demo.
2. **The current teaching and comprehension candidate** is an unpushed, unmerged local worktree on branch `codex/geta-comprehension`, based on `025df94`. It replaces the old public fictional review exercise with a read-only walkthrough of the real December study and adds page-specific teaching. It has not been deployed. A remote browser cannot see this candidate through the public site or public `main` branch; the candidate files or this brief must be supplied to a reviewer.
3. **The full ForestProof vision** is a future operational workflow connecting qualified observations to accountable human review, response, follow-up, and careful learning. Most of that complete real-world loop is not operational today.

The repository is public at <https://github.com/thegodmustwin/forestproof>. As inspected while preparing this brief, its public `main` README still describes the older fictional public tour, so a browser-based reviewer who only opens `main` will not see the local redesign. The project documents identify <https://vmi3711898.contaboserver.net/welcome> as the public entry page and <https://vmi3711898.contaboserver.net/study/geta> as the fixed Geta study. The web inspection tool used for this brief could not fetch the Contabo pages; a reviewer should say explicitly whether those pages load for them and which content they see. A local preview, when running on the owner's computer, is at `http://localhost:8766/welcome` and `http://localhost:8766/tour`; those addresses are not public links and another chatbot cannot access them from its own machine.

## 1. ForestProof in plain language

ForestProof is intended to help a legitimate environmental team answer a chain of practical questions:

- What did a source actually observe, on what date, over what place, and with what quality limits?
- Is the observation strong enough to deserve a human's attention?
- Who is responsible for reviewing it, and what additional evidence is needed?
- What decision or authorized action was recorded, by whom, and when?
- What happened at a later follow-up, and what remains unresolved?
- Can another person reconstruct the reasoning and source material later?

The product's durable value is not simply showing satellite images or producing a larger number of alerts. It is preserving the chain from a source observation to a transparent, human-owned review and a retraceable follow-up.

The project shorthand for that loop is:

> **Observation → provenance → evidence → human investigation → authorized response → dated follow-up → bounded outcome → learning**

“Provenance” means knowing where a record came from and how it was made. “Bounded outcome” means recording what the evidence supports without claiming more than was measured. A completed case is not proof that a forest was saved; a satellite signal is not proof that an incident or illegal activity occurred.

The first intended operating context is Geta and the wider Aberdare water-tower/catchment landscape in Kenya. Geta is a research focus, and the current sampled rectangle is **provisional**. It is not an official forest boundary, legal boundary, or approved operational monitoring area.

## 2. The problem and product thesis

Satellite providers and specialist programs already produce imagery and candidate alerts. A person who encounters a signal still has to interpret source quality, compare dates, understand missing coverage, find contextual records, assign a reviewer, preserve evidence, document a response, and revisit the location later. Those pieces are often separated across maps, files, email, spreadsheets, and institutional systems.

ForestProof's thesis is to coordinate that difficult work above upstream sources instead of trying to build a satellite constellation or replace every monitoring provider. The product should make the source and its limitations inspectable, preserve decisions and evidence relationships, and help a responsible organization close the loop.

The strategy has four important implications:

1. **Integrate upstream data where possible.** Do not build expensive satellite infrastructure when open or licensed providers already supply the observations.
2. **Make evidence status legible.** A visitor should be able to tell the difference between what a sensor measured, what ForestProof calculated, what someone inferred, what a qualified person verified, what is disputed, and what is unknown.
3. **Keep consequential decisions with authorized people.** ForestProof can organize evidence and a workflow; it must not pronounce an activity illegal, contact an enforcement body automatically, or turn an uncertain signal into a public accusation.
4. **Make value grow faster than marginal cost.** Start with bounded, cached, reproducible source products and a narrow real user need. Avoid recurring infrastructure or provider commitments until actual use demonstrates their value.

## 3. What a satellite observation does—and does not—mean

An image is a dated measurement, not a complete view of the ground. Clouds, haze, shadow, sensor geometry, missing scenes, processing choices, and classification errors can make a location unassessed. “We could not assess this cell” must not be translated into “nothing changed there.”

The current public Geta study is a particularly useful teaching example because it measures **sampled optical visibility**, not forest disturbance. It uses Sentinel-2 Scene Classification Layer (SCL) information to classify sampled 20-metre cell centres as usable vegetation, bare ground, or water when the study's quality rules permit. All sampled centres remain in the denominator.

For the fixed December comparison, the whole-area sample is 27,722 centres. On 18 December 2026, 2,932 were usable; on 20 December, 7,932 were usable. Only 1,100 were usable on both dates: 1,100 / 27,722 = 4.0%. These are counts of sampled places whose observations met visibility rules. They are not counts of forest-loss incidents, damaged hectares, or verified field events. The study includes 13, 18, and 20 December passes and nine coarse comparison blocks.

The public source attribution is “Contains modified Copernicus Sentinel data [2026].” Current study assets were obtained through the Sentinel-2 COG/Earth Search route and prepared as a fixed, versioned study. The public study is read-only and does not issue a new upstream raster request for each visitor. Its source-access history, policy, retention, expiry, and exact limits are documented in `docs/GETA_DATED_STUDY.md`.

Separate this from other work:

- **Sentinel-1 radar** and NASA OPERA DIST-ALERT-HLS are being researched for possible disturbance inputs. OPERA is first in the current qualification order, but it is not an active ForestProof alert feed.
- **RADD and GLAD-L** are alternative candidate products, not automatic drop-in switches. Their access, permissions, coverage, semantics, freshness, and cost must be verified separately.
- **Historical radar tests** evaluate methods on bounded past examples. One Mount Kenya fire comparison flagged only 7.8% of mapped burn cells at the tested dual-band threshold and flagged 2.9% of matched controls. Most mapped burn went unflagged. That is a research result with substantial limitations, not detector validation or a current service.
- A successful account login, API key, HTTP response, catalog match, or small byte-range read does not qualify a source for public alerts.

## 4. Product architecture and experience today

ForestProof currently has two product surfaces with deliberately different trust and access boundaries.

### A. Public observation and research experience

These pages let a visitor learn about Geta and inspect actual, dated source-derived material without signing in. They are not a public case management system.

| Public page | What it is for | Important limit to teach |
| --- | --- | --- |
| **Welcome** (`/welcome`) | Explain the mission, orient visitors to Geta, and offer a first route into the Atlas, observations, and walkthrough. | The hero Earth image is historical/orienting, not a live satellite view. The research rectangle is provisional. |
| **Living Atlas** (`/atlas/geta`) | Locate the research rectangle, select a date/grid, relate the map to the matching observation, and read coverage context. | Map, elevation, image, and measured coverage are different layers. Optional terrain/3D is historical elevation context, not forest canopy or change. |
| **Observations / visibility** (`/visibility`) | Compare dated passes and grids, read denominators and quality/coverage status, and distinguish observation time from source-check time. | A usable-coverage count is not a change estimate or disturbance alert. Overlapping grids must not be casually added together. |
| **Discovery** (`/discovery`) | Search a small curated public collection of observations, places, research notes, and guides. | It is not a general web search, geocoder, or search of private cases. |
| **Observation walkthrough** (`/tour`) | Teach the fixed December data in a short, read-only sequence: what an observation is, compare dates, interpret coverage, and understand limits. | It creates no real case, review, response, or follow-up. In the candidate it uses real counts rather than a fictional case. |
| **Research** (`/research`) | Explain source and method experiments, denominators, results, misses, and limitations. | Research performance does not activate an alert feed or prove field conditions. |
| **Product guide** (`/guide`) | Define terms, explain the two experiences, explain sources and limits, and point to what remains unqualified. | A provider mentioned in research is not necessarily connected to the product. |
| **Fixed Geta study** (`/study/geta`) | Let a visitor inspect the approved three-date comparison, choose blocks and views, and see the underlying counts. | The release is fixed historical data with a stated publication window; it is not a live monitoring feed. |

The rolling visibility report and the fixed December study have separate meanings. A report can be checked successfully today while its newest satellite acquisition is older. Keep observation date, source publication time when available, ForestProof retrieval/check time, and website build/publication time distinct.

### B. Protected case-workflow application

The repository contains a Next.js/React/TypeScript/MapLibre application, a FastAPI/Pydantic service, deterministic synthetic fixtures, and a SQLite development store. The interface exercises a command center, landscape explorer, investigation desk, case workspace, legal context, data-sources screen, and outcome relationships.

The synthetic software demo can demonstrate how a record might be reviewed, assigned, acted on, followed up, and exported as a dossier. Its people, cases, events, actions, evidence, and outcomes are synthetic. It is not a real Geta investigation and does not prove that a reviewer or intervention happened. The legal library has no verified operative court-order or permit corpus. A missing document in the app is not evidence that no document exists in the world.

The app's existing workflow is useful for demonstrating interaction design and the intended case loop. It is **not yet the production live workflow**. The live path still requires a qualified source and area, owner identity, non-demo data contracts, private storage and access control, reliability/health handling, recovery, and an approved operational process.

### C. Technical layers and maturity

- **Public pages and scheduled visibility checking:** implemented and publicly released at the stated aggregate research scope.
- **Protected Next.js application and FastAPI workflow:** usable as synthetic DEMO software; does not accept a genuine operational alert through a qualified live path.
- **SQLite:** used for development/demo persistence. Production PostGIS and a production data/storage design are not established by the repository's schema alone.
- **Source adapters and research tools:** contain bounded experiments and source checks at differing maturity levels. A provider adapter or script is not automatically a production service.
- **Environmental Memory / source catalog:** the long-term idea is immutable, version-pinned, source-derived history with rights and retention checks. It remains gated/opt-in; code and a hash do not prove source truth or grant publication rights.
- **Outcome Graph:** the P0 software model can relate an observation, case, action, and follow-up. The links organize records; they do not prove causal environmental impact.

## 5. Full product vision

The long-term product can be understood as six connected capabilities. These are product concepts, not a claim that all six are operational now.

1. **ForestChange — source observations.** Normalize observations from legitimate upstream providers with source identity, acquisition time, footprint, processing version, quality, uncertainty, and exact provenance. Keep provider data distinct from ForestProof-derived measurements and interpretations.
2. **ForestLaw — legal and land context.** Bring source-linked, time- and location-scoped documents into a review surface. A human must verify authority, scope, currency, and amendments. The software must show uncertainty and must not infer illegality from a signal or a missing record.
3. **EvidenceProof — evidence and reproducibility.** Preserve source receipts, evidence references, versions, integrity metadata, decision history, and a dossier another reviewer can retrace. A checksum establishes byte identity only; it does not establish authenticity, truth, or lawful acquisition.
4. **InterventionRouter — accountable workflow.** Give a legitimate case an owner, explicit status, next step, authorized actions, dates, audit history, and follow-up. The system records what authorized people did; it does not perform enforcement by itself.
5. **CatchmentRisk — later environmental prioritization.** If validated inputs and a real user need support it, develop transparent risk/priority context for catchments and water systems. This is not currently a validated water-yield, flood, or causal model.
6. **Forest Intervention Outcome Graph — learning from cases.** Link permissioned observations, reviews, decisions, actions, follow-ups, and measured results so an organization can learn where its process is effective or incomplete. Keep confounders, missing data, and causal uncertainty visible. More stored links do not by themselves establish impact.

The north-star experience should make it possible for an authorized user to open a real sourced observation, inspect its quality and date, decide whether to investigate, document evidence and a human decision, record a response and follow-up, export a reproducible dossier, and later understand what changed. A public visitor should be able to understand the same evidence boundaries without access to private case records.

## 6. Users and the first useful product

The first likely paying organization is hypothesized to be a conservation, watershed, restoration, water-utility, forest-risk, or environmental monitoring team that already has a responsibility to review observations and prepare reports. This is a **hypothesis**, not validated customer demand. No customer, design partner, endorsement, willingness-to-pay result, or measured time savings is established.

The smallest meaningful pilot is not “monitor the planet.” It is one authorized owner/team, one honestly described area, one source whose access/use/coverage/freshness is qualified, and one complete review journey with real provenance and recovery. Start with what the operator can actually act on. Broader geography and multi-organization service come only after evidence and operational ownership justify them.

Likely user roles (to validate, not assume) include:

- a monitoring analyst who checks observations and source quality;
- an accountable case owner who assigns or records next steps;
- a field or partner reviewer who may supply follow-up evidence under controlled access;
- a supervisor or auditor who needs to reconstruct the case and its decisions;
- a public visitor who needs to understand what the public evidence does and does not mean.

The owner wants to be the first novice barometer: if the owner cannot explain where to start, what a measurement means, and why the product matters without prior GIS/data knowledge, the experience is not yet clear enough. That is valuable formative feedback, but it is not independent novice validation.

## 7. What changed in the current local candidate

The candidate is a **targeted real-data-first comprehension change**, not a complete reimagining of every screen.

### Public journey changes

- Replaced the old public `/tour` fictional case/dossier story with a read-only walkthrough of the actual 18 and 20 December measurements (and the three-date study context).
- Shows 2,932 usable centres on 18 December, 7,932 on 20 December, and 1,100/27,722 (4.0%) usable on both. Explains what “usable on both” means in plain language.
- Explains that missing/obscured/unusable places are unknown, not proof that nothing happened.
- Explicitly says the walkthrough does not establish forest loss, cause, authorization, illegality, ground conditions, human action, or conservation impact.
- Ends by linking to the real fixed study and the Atlas.
- Updated homepage, Atlas, Discovery, guide, and route copy to refer to real observations and the read-only path rather than the former public fictional case.
- Retained the existing dark, green, editorial visual identity and the homepage's historical Earth composite. This work did **not** remove all globe imagery or complete the broader map/UI visual overhaul the owner has asked to explore.

### Teaching controls added or connected in the candidate

- The public `Help & tour` layer provides route-specific steps on Welcome, Atlas, observations, the real observation walkthrough, research, Discovery, guide, and fixed study pages.
- Public help can be opened from the page, stepped through, skipped/closed, and reopened. Contextual `?` explanations are attached near important page elements.
- The protected application has a persistent `Page guide` control. Its step content changes by route (command center, landscape explorer, investigation desk, case workspace, outcomes, legal context, data sources). The modal explains what each screen is for, what a control changes, and the synthetic-data boundary.
- Synthetic case-action placeholders were changed to ask for a “synthetic example” rather than a “fictional” one. The protected workflow remains synthetic by design.

### Verification boundary

- The candidate's public `/tour` route returned HTTP 200 in a loopback preview. Python compilation, JavaScript syntax check, and `git diff --check` passed for the stated paths.
- A fresh visual browser review of the new candidate timed out. The protected app build stopped before type-checking because the local web dependencies lack `maplibre-gl`; dependencies were not installed. Therefore the new protected Page guide has not been confirmed in a running browser.
- No new automated suite was run for this latest teaching change, and no visitor comprehension has been measured.
- The candidate is local and unpushed/unmerged/undeployed. The deployed 24 December release remains unchanged. A browser consultant cannot inspect the latest candidate from the public site or GitHub `main` without receiving candidate files or a future published review link.

## 8. Economics, reliable data, and the “inexhaustible” goal

The owner wants a supply of useful data that is as sustainable and inexpensive as possible, because recurring costs could stop the project before it proves value. The right objective is **reliable and affordable over a bounded service promise**, not literally inexhaustible or guaranteed-free.

Public/open data can still have constraints: coverage gaps, acquisition cadence, latency, licensing/attribution requirements, provider change or outage, request quotas, egress bandwidth, processing/storage costs, retries, backups, and the cost of serving users. A public bucket or free account is not a guarantee of unlimited transfer or a stable product. One source may also be abundant but unsuitable for the intended decision.

The candidate cost posture is:

1. Prefer existing open/licensed upstream data when its meaning, permissions, and coverage fit the use case.
2. Use bounded source checks and snapshots; do not make an upstream raster request for every page view.
3. Cache and version permitted derived products, label observation and check age, and fail visibly when stale/unavailable.
4. Measure bytes, CPU, storage, request cadence, retries, and host transfer on the actual path before promising service levels.
5. Keep a documented fallback and make a missing source state visible rather than silently substituting a demo or another date.
6. Avoid a new recurring service, managed database, paid imagery, or provider plan until a concrete need, terms, cost, and owner approval are documented.

The short-run product can remain low cost by being a transparent historical research/observation experience while the team qualifies one operational source. That does not make the future live service free. A credible public-data product still needs explicit service limits, provenance, source status, budget, recovery, and an honest response when sources fail.

## 9. What would make the product meaningfully launch-ready?

“Public launch” has two meanings and must be separated:

### Public research experience

Visitors can explore dated source material, read methods and limits, and access the public repository. The fixed Geta study is already a published, approved, dated research experience. The local candidate improves its surrounding explanation but is not yet the hosted experience. The release window and withdrawal terms are in `docs/GETA_DATED_STUDY.md`.

### Operational live monitoring and real case workflow

This is **not complete**. Before calling ForestProof a live alert product or accepting a real operational case, the project needs evidence for at least:

1. **A defined operating question and lawful area** — a reviewed geography description that is not confused with an official boundary.
2. **A qualified record-level source** — repeated useful observations, known latency/gaps, acceptable false positives/misses for the intended task, source terms/attribution, and measurable cost.
3. **A separate LIVE data path** — non-demo provider contract, persistent source/version receipts, stale/empty/error behavior, idempotency, and no mixing with synthetic records.
4. **Real identity and access** — person-level owner authentication and case privacy appropriate to any evidence or notes.
5. **A complete human-owned case loop** — genuine observation, named reviewer, source-linked evidence, decision, authorized action, dated follow-up, and a dossier that can be reconstructed.
6. **Independent recovery and rollback** — backup of the real workflow and a successful restore test from a separate protected location; ability to return to the previous service safely.
7. **Rights, retention, corrections, and responsibility** — explicit policy for provider content, case material, logs, backups, correction/withdrawal, who reviews alerts, and who owns service incidents.
8. **Usability evidence** — new users can complete tasks and explain limits without coaching; the product reduces a real practitioner's time or risk in a measured way.

The target host documented in the project is the existing Contabo VPS. A successful code build or an authenticated provider request does not equal a safe live deployment. No deployment was authorized by this consultation brief.

## 10. Highest-value questions for an independent reviewer

Please challenge ForestProof on these questions rather than assuming the founder's framing is already correct:

1. **Product identity:** Is the clearest product “environmental intelligence,” “evidence/case workflow,” a public observatory, or a sequence that intentionally starts with one and leads to another? What should a newcomer think ForestProof is after 15 seconds?
2. **First user and task:** Which real role has the most urgent, repeated, budgeted task? What exact real-world job should the first pilot finish, and what should it explicitly not attempt?
3. **Public versus private boundary:** Does the public real-data observatory help a new user understand value, or does a separate synthetic case workspace make the product feel falsely operational? How should the two be connected without conflating their evidence?
4. **Getting started:** Is Welcome → Atlas → Observations → Walkthrough → Research/Guide a clear path? Which labels, controls, or pages remain jargon-heavy? What is the shortest successful first task?
5. **Per-page teaching:** Is a reusable on-demand Page guide a good answer to “I don't know what this page is”? Should explanations be inline, progressive, interactive, or task-based? How can help be detailed without overwhelming or covering useful controls?
6. **Visual coherence:** Does the current dark-green editorial style support understanding, or does the homepage Earth image still feel decorative? What should be map, data visualization, source imagery, and explanatory diagram? Propose a coherent visual grammar without inventing data.
7. **Interpretation safety:** Can an unfamiliar user correctly explain “usable coverage,” “both dates,” “unassessed,” “source check,” “research rectangle,” and “synthetic DEMO”? What content is most likely to cause a false forest-loss or legal interpretation?
8. **Data strategy:** What is the smallest source stack that can support one useful pilot? Compare relevant candidate products by semantics, cadence, coverage, access/terms, quality, false positives/misses, attribution, reliability, and cost. Do not assume any source is free, unlimited, stable, or operational until supported.
9. **Economics:** Which workload can be served from a fixed published snapshot, which needs recurring acquisition, and which requires per-organization isolation? What cost measurements and caps are needed before scaling?
10. **Trust and accountability:** What is the minimum provenance, permissions, human ownership, private storage, auditability, and recovery needed before a real case is accepted?
11. **Release sequencing:** What should be finished now, what should be deferred, and which smallest end-to-end slice would genuinely prove product value? Separate public research release, private owner pilot, and broad public live monitoring.
12. **Evidence of usefulness:** What tasks and measures would demonstrate comprehension, repeat use, time saved, reliable follow-up, and eventual environmental relevance without claiming causal impact prematurely?
13. **Inconsistencies:** Identify outdated docs, public labels, links, or claims that could mislead a reviewer. Treat dated release records as time-scoped and ask for evidence when current deployment state is unclear.

## 11. Copy-and-paste consultation prompt

```text
You are an independent product, UX, geospatial-data, and launch reviewer for ForestProof. Please read the attached “ForestProof — full product vision and independent consultation brief” completely before giving recommendations.

Be candid and specific. Do not praise the idea by default, invent users/customers/data/partners, call the service live, call a measurement a confirmed incident, or treat a research result as detector validation. Distinguish (1) the deployed public product, (2) the unpushed local comprehension candidate, and (3) the long-term vision. The candidate is not reachable from the public site or GitHub main; do not imply that you inspected it unless I supply code/screenshots or a review link.

First, restate in plain language what ForestProof is, what it does today, what the long-term product is, and what the current public data actually means. Call out any mismatch between that vision and the current visitor journey. If you open a website or repository, state the exact pages/revision you could access and what you could not inspect.

Then answer these questions:
1. What is the strongest, clearest product definition and first user/job to focus on?
2. Where is the visitor likely to become confused or over-trust the data? Name exact terms, controls, and moments.
3. Is the public real-observation path plus separate synthetic protected workflow coherent? How should they relate?
4. What would you change in the full first-time user journey, page by page? Explain why, and identify the smallest changes with the largest clarity gains.
5. What should each page help a first-time user understand and do? Is the proposed per-page tour/help model adequate, or would another pattern work better?
6. Which parts of the visual direction support comprehension, and what still feels decorative, dense, or disconnected? Do not propose visualizations based on data that does not exist.
7. What is the lowest-cost credible way to supply the first useful observations? Evaluate reliability, coverage, freshness, permissions/attribution, cost, egress, and fallback. Do not assume “open” means infinite or free to operate.
8. What are the minimum gates for (a) publishing the research experience, (b) a private real-data owner pilot, and (c) public live monitoring?
9. What should be built next, what should be deleted/deferred, and how would you sequence the next 30 days?
10. Design a novice usability test with concrete tasks, neutral prompts, measurable pass criteria, and a way to distinguish comprehension from memorized tour text.

End with: (a) your five highest-priority findings, (b) the three assumptions most likely to be wrong, (c) the smallest next product slice you recommend, and (d) questions you need answered before making a stronger claim. Separate evidence-backed conclusions from hypotheses and recommendations.
```

## 12. Recommended materials to give the reviewer

Attach this brief. Also give them the public repository link and ask them to inspect the currently published site for baseline context. Because the local candidate is not public, attach the candidate source files or a patch if you want code-level critique. For visual critique, supply genuine screenshots of the exact candidate after it has been rendered; screenshots from an earlier release are not evidence of the current candidate. Do not include API keys, passwords, private case records, backup passphrases, private evidence, or sensitive locations.

Useful public links:

- Public repository: <https://github.com/thegodmustwin/forestproof>
- Project's documented site entry: <https://vmi3711898.contaboserver.net/welcome>
- Published fixed Geta study: <https://vmi3711898.contaboserver.net/study/geta>
- Candidate branch and latest teaching changes: local only; supply the candidate files or a later review link if available.

## 13. Project source documents

The canonical source documents behind this brief are:

- `docs/PROJECT_CONTEXT.md` — purpose, product thesis, origin, operating context, current implementation truth, and product boundary.
- `PROJECT_BRAIN.md` — north star, P0 workflow, evidence rules, current status, and deferred capabilities.
- `docs/PROJECT_MAP.md` — repository architecture and route/domain map.
- `docs/PUBLIC_GUIDE.md` — current public data meanings, route descriptions, research results, and limitations.
- `docs/GETA_DATED_STUDY.md` — exact December study scope, publication/withdrawal, source review, and verification.
- `docs/DIRECT_SOURCE_EVALUATION.md` and `docs/ENVIRONMENTAL_MEMORY_SOURCE_REVIEW_20261210.md` — source qualification and data-rights/cost evidence.
- `docs/LAUNCH_STRATEGY.md`, `execution/CURRENT_STATUS.md`, `execution/NEXT_ACTIONS.md`, and `execution/ROADMAP.md` — staged pilot and release gates.
- `tools/sentinel_visibility/observation-tour.html` and `assets/learning-tour.js` — local candidate public teaching flow.
- `apps/web/src/components/page-guide.tsx` and `app-shell.tsx` — local candidate protected workspace teaching flow.

If these documents conflict, use the newest dated status entry for implementation/deployment facts, actual code and verification evidence for behavior, maintained project decisions for intent, and archived prompts only as historical intent. Ask for clarification where current external state cannot be independently verified.
