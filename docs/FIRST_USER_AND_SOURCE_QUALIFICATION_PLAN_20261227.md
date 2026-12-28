# ForestProof first-user and source qualification plan

**Prepared:** 27 December 2026 · visual review updated 28 December 2026

**Status:** Working plan for the `codex/geta-comprehension` candidate. The branch is public for review in draft [PR #80](https://github.com/thegodmustwin/forestproof/pull/80), stacked on draft PR #67. UI/render commit `7b7a55d44b49a4d61fe293bc3895ff10c8434bf7` passed both hosted workflows, including Node 20 web tests/typecheck/build/smoke. The subsequent documentation-only commit `d54e1eb2047921941a63fbe770ad9d0e753bb06f` also passed both workflows. This records those verified revisions; later commits need their own check results. The PR remains a draft and is not merged or deployed. This is not a release approval, deployment instruction, provider agreement, or claim that a live alert product exists.

## Why this plan exists

ForestProof has useful real, dated satellite-observation research and a separate protected software demo. The public Geta study shows how much of a small research area could be assessed on selected Sentinel-2 dates. The protected case workspace teaches how a human might organize a review and follow-up, but its records and actions are synthetic. ForestProof does **not** yet operate a live forest-disturbance alert service or a real-case management service.

The candidate adds page-by-page teaching and a public read-only visual observation walkthrough. It has not replaced the 24 December public release and has not been merged or deployed. UI/render commit `7b7a55d44b49a4d61fe293bc3895ff10c8434bf7` passed hosted `Verify ForestProof` and `Raster research checks`, including Node 20 web tests, typecheck, build and smoke; the following documentation-only commit `d54e1eb2047921941a63fbe770ad9d0e753bb06f` passed both workflows as well. On 28 December, the tour was rebuilt as five visual steps using only existing provenance-recorded imagery, elevation context and the fixed study counts. The November image comparison is explicitly separate from the December pair; the count bar is labelled as aggregate data, not a map. The common Help panel now links to the visual tour.

The 28 December candidate rendered locally at 1440 × 900, 390 × 844 and 320 × 900. All three source images loaded, the December partition summed to 27,722, no viewport had horizontal overflow, and no page/console or off-site request errors were observed. All 78 sentinel Python tests passed in the existing Python 3.12 raster environment. These are implementation checks, not evidence that the owner or another visitor understands the page. The owner-local preview is running at `http://127.0.0.1:18913/tour`; the draft PR remains a source review, not an interactive hosted preview. The local preview has no approved study fixture, so the final study button opens the currently published 24 December site, not a local candidate study. The protected Next.js Page guide still needs a rendered review: the local build cannot resolve `maplibre-gl`, though hosted CI built and smoke-checked the web app. The saved Cloud environment tracks public `main`, so PR CI is used for the candidate instead of treating the main-based environment as its preview.

This means the immediate objective is not to announce a launch. It is to establish, in order, whether a first-time visitor can understand the real report, whether the candidate actually renders cleanly, and whether any upstream source can support a useful, legally permitted, affordable, repeatable alert workflow.

## The product direction in one sentence

Help a human move from a dated environmental observation to a source-linked, reproducible review and a recorded next action, while making uncertainty, provenance, access limits, and human responsibility visible at every step.

“Users will love it” is an ambition, not evidence. The first product proof is a repeated task that a clearly identified user can complete more accurately, quickly, and confidently with ForestProof than without it. The project should learn which user and task that is before promising a universal monitoring service.

## Product truth that every test must preserve

| Experience | What it currently means | What it does not mean |
| --- | --- | --- |
| Public Geta observation study | A fixed, historical comparison of selected Sentinel-2 observations and usable-coverage counts in a provisional research rectangle | A live feed, official forest boundary, forest-loss map, confirmed event, legal finding, or alert service |
| “Shared usable” count | Sampled cell centres meeting the study’s usability rules on both selected dates | Forest changed at those points, or the unshared area had no change |
| “Unassessed” | The observation did not provide a usable classification for that sampled centre under the method | No trees, a disturbance, or a source failure by itself |
| Protected case workspace | Synthetic records that let a visitor exercise review, response, and follow-up controls | Real people, real cases, real field evidence, real interventions, or conservation outcomes |
| Provider/source research | Bounded technical and access checks, each with a stated scope | A production feed, measured reliability, an approved publication right, or demonstrated detector accuracy |

The 1,100/27,722 (4.0%) shared count in the walkthrough is specific to its chosen pair and grid. It says little by itself about optical monitoring generally, another date pair, another place, radar, or a disturbance provider. Do not use it to claim that a source is or is not suitable for operational alerts.

## Five steps, with evidence gates

### Step 1 — Render and inspect this exact candidate

**Purpose:** Confirm that the actual pages look and behave as the text describes before asking a visitor to judge them.

**What is true now:** Draft PR #80 is the public source-review location; it does not provide a running website preview. The deployed Contabo site and public `main` are a different release. The current owner-local candidate was rendered at 1440 × 900, 390 × 844 and 320 × 900. Its five-step visual guide rendered without page/console errors or horizontal overflow. All three displayed images loaded, the count categories summed to 27,722, and no off-site request occurred. The latest candidate tour is reachable locally at `http://127.0.0.1:18913/tour` while the loopback server runs. The absent local `/visibility` report and `/study/geta` record are expected missing-state conditions, not provider results. The protected Next.js web tests, typecheck, build and smoke passed in hosted CI; only an exact visual review of its Page guide remains open. The saved Cloud environment does not track this candidate.

**Owner review sequence for the local candidate:**

1. Open Welcome at desktop and phone widths. Confirm the first screen states what can be explored and whether its data is fixed or live.
2. Follow the primary “Explore Geta” path without reading the guide. Confirm the visitor can reach a dated observation and return.
3. Open **Help & tour**; close it, reopen it, and use a page-level `?` hint. Confirm it never blocks navigation or changes study state.
4. Open the five-step visual observation walkthrough. Check that the 8/13 November image example is distinct from the December 18/20 count diagram, explain the 1,100/27,722 shared count in your own words, and confirm the conceptual unknown-point diagram is not a mapped location. Confirm no control creates a real case or implies a field event.
5. Visit research and source pages. Confirm candidate sources are visibly labelled “research” until qualification is complete.
6. Open the protected app separately. Confirm every workflow page says its records are synthetic and the guides explain what its controls do. Test keyboard focus, Escape, and return focus.
7. Check a wide desktop, approximately 390-pixel phone width, and a narrow 320-pixel width. Look for hidden controls, clipped text, overflow, and modal buttons below the fold.
8. Record browser, exact branch/commit, viewport, result, and any screenshot. Do not call the candidate ready based on `main` or on a source-code-only review.

**Gate:** Candidate renders with no blocking page errors or broken primary task; the visible data matches its own fixed study record; synthetic workflow status remains unmistakable. A failed/missing build or inaccessible branch remains a blocker, not a pass.

**Current constraint:** UI/render commit `7b7a55d44b49a4d61fe293bc3895ff10c8434bf7` passed both hosted workflows: [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/52122032696) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/52122032706). The following documentation-only commit `d54e1eb2047921941a63fbe770ad9d0e753bb06f` passed [Verify ForestProof](https://github.com/thegodmustwin/forestproof/actions/runs/52123771242) and [Raster research checks](https://github.com/thegodmustwin/forestproof/actions/runs/52123771200). The public source review does not itself let a visitor click through the running candidate. The local preview is `http://127.0.0.1:18913/welcome` while its preview server is running on the owner’s computer; it has no rolling report fixture. A full local dependency install remains deferred under the owner’s Cloud-first and laptop-capacity constraints.

### Step 2 — Founder first-user session (diagnostic only)

The owner is an important first barometer because the current page already causes real confusion. This is a **diagnostic self-session**, not independent evidence that a new visitor understands the product: the owner knows the project and has seen prior versions.

**Set-up:** Use the exact build whose branch/commit is written in the notes. Do not open GitHub, this plan, or the on-page guide for the first two tasks. Start from the actual page a new visitor would receive. Use a timer. Write the first interpretation down before trying to correct it. The test can be stopped at any time.

**Tasks and what to write down:**

1. **Purpose (30 seconds):** “In your own words, what does this product let you do today?” Capture the exact words used for “today”; do not read site copy back.
2. **First route (45 seconds):** “Find one real observation and tell me what date and place it describes.” Note first tap, time, detours, and whether the date/place came from the page or a guess.
3. **Read a coverage number:** “What does this count say was visible or usable? What remains unknown?” Ask the visitor to identify the denominator. Do not hint at the answer.
4. **Compare dates:** “What changed in the comparison when you select another date pair?” Ask whether the count proves forest loss, an incident, or cause. Record the first inference before correcting anything.
5. **Find limits and source:** “Where would you check how this was measured and what it cannot tell you?” Record the label the visitor looked for and whether it was found.
6. **Find the page teacher:** “If you forgot what this page means, how would you get help and get back out?” Test page Help, skip/close, and reopening.
7. **Synthetic boundary:** “If you open the case workspace, are you recording a real event?” This checks whether the boundary travels across the public-to-protected transition.

**Capture only:** task attempted/completed; seconds; first tap; wrong turn; exact misunderstood word; help opened; whether the user returned to the task; one severity label (`blocks`, `misleads`, `slows`, or `cosmetic`). Do not capture account details, credentials, sensitive case information, or personal field reports. Do not collect video/audio unless a separate consent and storage plan exists.

**Interpretation:** Any false belief that the current service is live, proves forest loss, accepts real cases, or sends action is a high-severity comprehension failure. A slow task is not automatically a design bug; first check whether the task and audience are well-defined. One founder session can uncover confusing language, but cannot validate adoption or novice comprehension.

### Step 3 — Make only evidence-led first-visit changes

Group observed errors by cause: unclear product promise, hidden primary action, unfamiliar term, missing context, mismatch between count and explanation, lack of page-specific help, or contradiction between real and synthetic experiences.

For each proposed change, record: observed failure; who experienced it; exact page/word/control; proposed change; what user behavior should change; and how the change will be checked. Prioritize anything that creates a false belief about live data, confirmed events, real cases, legal status, or external actions. Then fix repeated task blockers. Cosmetic polish comes after meaning is correct.

Do not remove the Discovery route, collapse pages, remove maps, or redesign the overall navigation solely because a remote reviewer proposed it without opening the candidate. Those are testable hypotheses. Keep route-specific help reachable from each page, but let the page explain the next useful action in place. Keep a compact “what this shows / what it cannot tell you / what you can do next” pattern next to consequential numbers.

**Provisional review target:** In a later set of six independent, consented first-time sessions, aim for at least five visitors to complete each critical task without coaching and zero visitors to leave believing the fixed study is a live forest-loss feed or that the synthetic app action affected a real person/event. This is a practical release target, not statistical proof. Report each task denominator; do not turn six people into a population claim.

### Step 4 — Validate with practitioners without sending anyone unsolicited messages

Before broad promotion, identify one primary user and one recurring job. Candidate roles to investigate—not selected users yet—include forest/land monitoring analysts, conservation programme staff, and environmental compliance/research teams. Ask which role owns the task, what decision follows, what evidence standard they trust, and how often they repeat it.

When the owner later chooses to recruit, use five or six individual sessions, with consent, no real sensitive incident records, and the same fixed task script. A session should ask the participant to:

1. locate and interpret one real dated observation;
2. identify what is measured, missing, and uncertain;
3. follow a source/provenance link;
4. say whether the available evidence is enough to take a human-owned next step;
5. explain what extra information or reviewer would be needed;
6. tell us what they would revisit next week and what would make this worth returning to.

Ask about current workarounds and consequence of being wrong before showing a feature roadmap. Do not frame answers toward ForestProof. Record anonymous task outcomes and quotes only with consent. Do not contact prospective participants or partners through tools as part of this plan.

**Evidence gate:** A real user can name a repeat job, a trusted input, the decision owner, a tolerable evidence gap, and a reason to return. If no recurring job is found, keep the product as a research explainer/demo and reconsider the market promise before building alert automation.

### Step 5 — Qualify an affordable, repeatable observation supply

There is no literally inexhaustible source with guaranteed free access, complete coverage, zero cost, and no terms. Public satellite archives may continue to grow, but observations are intermittent; clouds and geometry leave gaps; data products and provider endpoints can change; authentication, quotas, latency, egress, storage, computation, and permitted reuse differ. The sustainable route is a small number of independently understandable upstream products, bounded queries, cached immutable outputs, and honest failure/age states—not copying an entire archive or promising continuous observation.

For every candidate source, qualify all of the following before it is described as operational:

| Gate | Evidence required |
| --- | --- |
| Exact product | Provider, product/version, asset/band, spatial resolution, processing level, release status, and canonical source documentation |
| Eligibility | Intended geography, ecosystem, season, baseline/mask limitations, and whether an observation applies to the user’s actual question |
| Repeatability | Release cadence, delivery lag, expected revisits, gap distribution, reprocessing/correction policy, and failure behavior |
| Scientific meaning | What the field/value detects; whether it is an alert pixel, scene-quality measurement, or derived proxy; validated labels and known misses/false alarms |
| Rights and attribution | Data access, public display, derived output, caching/retention, redistribution, attribution, user-created evidence, deletion, and applicable territory/time restrictions |
| Access and cost | Registration/API key requirement, current quota/rate limit, per-request/compute/egress/storage cost, free-tier expiry/credit, billing alarms, and a bounded worst case |
| Operational behavior | Host-based latency and failures, stale-age threshold, retry policy, caching and deduplication, monitoring needed, and tested restore path |
| Human use | Who reviews a candidate, required corroboration, how a correction/dispute/withdrawal works, and what is never auto-decided |

**Known research evidence and next check:**

| Source or check | What is established | What remains open; safe next step |
| --- | --- | --- |
| Fixed Geta Sentinel-2 visibility | A dated, static study and local/public recount exist. The measurements describe visibility under the documented method. | It is not continuous monitoring. Measure how a visitor understands it; do not turn visibility into a forest-loss alert. |
| NASA OPERA DIST-ALERT HLS | A small, authenticated sample operation was completed locally. It showed selected historical HLS-derived product assets could be fetched under that bounded setup. | Recheck exact current version, geography, source terms, update/revision semantics, useful multi-season continuity, and bounded host cost before public use. This is not live-feed verification. |
| NASA OPERA DIST-S1 | NASA JPL product pages list a Sentinel-1-derived disturbance product in the DIST suite; documentation/status signals are not fully aligned. | First verify whether an operational distributable collection exists for the target geography and dates, then version, delivery, caveats, rights, and API. Treat it as a candidate, not a currently integrated source. |
| GFW / RADD API paths | Some bounded requests returned data or aggregate counts; separate row-level/spatial forms returned HTTP 403 or 500. The same confidence/date aggregate in two adjacent releases is not proof of an incident count or even a source change. | Do not interpret the status code as a bad key or no coverage. Review the provider’s current account/key domain, entitlement, endpoint and query semantics without another broad query; ask the provider through the owner if the written docs remain ambiguous. Establish actual cost/quota first. |
| Copernicus Sentinel-1 object range | A documented one-time 16 KiB byte-range read succeeded with a temporary credential and was revoked afterward. | This establishes narrow authenticated object access only. It does not establish pixel usefulness, sustained access, processing, cost, user eligibility, or public alert rights. |
| Copernicus openEO | Authentication succeeded in an earlier attempt, but a bounded estimate returned a provider `FeatureUnsupported` response. | No completed process, useful output, or cost result. Do not repeat a costly process just to test it; first confirm the supported endpoint/process and cap. |

Official product status needs a date-stamped check. The current JPL product pages list OPERA products, while the OPERA software documentation has historically used an “expected” status for DIST-S1. That discrepancy means the team should verify the actual distributable CMR/STAC record and a minimal permitted asset-access check before changing source status. See [JPL OPERA products](https://www.jpl.nasa.gov/go/opera/products/), [OPERA documentation](https://nasa-opera.github.io/docs/products/), and the [DIST product suite](https://www.jpl.nasa.gov/go/opera/products/dist-product-suite/). For HLS product identity, see [NASA HLS data products](https://hls.gsfc.nasa.gov/data-products/). For RADD’s stated scope and caveats, see [WUR’s RADD product page](https://www.wur.nl/en/research/products-services/radd-forest-disturbance-alert).

**Low-cost engineering strategy:**

- Read a narrow area and bounded time window; avoid full-archive downloads.
- Store immutable, permission-checked source receipts and compact derived outputs only when terms allow it.
- Cache by exact provider product/version/area/date; deduplicate repeated requests; do not poll just to look busy.
- Surface `as of`, source, date, assessed coverage, unknown area, stale data, failure, and correction state.
- Keep distinct source families separate; correlate candidate alerts only after semantics and validation are established.
- Set maximum request count, bytes, processing time, storage and retry budget before enabling any scheduled run.
- Make source-specific costs measurable on the intended host. A free key or free credits are not a long-term unit cost.

**First bounded research experiment:** before any recurring job, write one one-off study card containing the area/time window, exact product and version, one bounded retrieval, expected bytes/calls, stop condition, possible provider charges, output location, retention rule, and what the result can/cannot prove. Review rights and cost first. Then compare a labelled set of genuine and control dates spanning different weather/seasons against independent evidence. A single successful download or one pair of observations cannot establish alert performance.

## Decision log for the current external assessment

An external chatbot’s critique was supplied by the owner, but it did not inspect the live public site or local candidate. Therefore its page-by-page statements are hypotheses, not independent interface findings. Useful hypotheses to test include whether the public route is too broad, whether the globe/Atlas framing suggests global live monitoring, whether fixed and rolling study concepts confuse people, and whether novice pages provide a clear next action.

The following assertions are not accepted as established evidence without qualification:

- A single 4% shared-coverage value does not prove optical-only alerting is unsuitable.
- A 20-minute task, a particular job title, removing Discovery, and collapsing the site into a particular number of screens are product hypotheses.
- “SQLite is unacceptable” is too absolute without a threat, concurrency, sensitivity, backup, and recovery analysis. A database choice alone does not prove or prevent safe recovery.
- A visually polished 3D map does not establish product usefulness, source rights, event truth, detector quality, or operational continuity.

## The next concrete action

1. The candidate code and docs are pushed to PR #80; UI/render commit `7b7a55d` and its documentation follow-up `d54e1eb` both passed the hosted workflows linked above. The public PR is still a draft and is not a running web preview.
2. The local candidate was rendered at desktop and phone widths, including a 320 px narrow viewport. The protected app's page-specific guide still needs its own rendered browser review.
3. The immediate next action is the owner's uncoached first-user session at `http://127.0.0.1:18913/welcome`, while that local preview is running. Start by saying what the product appears to do before opening Help or reading this plan.
4. Bring back only worksheet observations (first tap, exact confusing words, task success, and false inferences), not credentials or sensitive data. Use those observations for the next UX change, then repeat the relevant render and CI checks. Schedule practitioner sessions only after the owner selects participants; qualify source/status/rights/cost before choosing any alert provider.

## Release language we can support today

“ForestProof lets you explore a fixed, historical satellite-visibility study for a provisional Geta research area, learn what the measurements can and cannot show, and inspect a clearly synthetic case-review workflow. It is not a live forest-loss monitor, does not confirm illegal activity, and does not accept real cases.”

Do not shorten this to “real-time forest protection,” “detects illegal logging,” “automated proof,” or another phrase that implies a capability the evidence does not support.
