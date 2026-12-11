# ForestProof launch checkpoint — 8 December 2026

This checkpoint records what was verified today and what still blocks a real-data launch. It supersedes the 7 December checkpoint only where it records newer owner-review recovery and Contabo checks.

## What visitors can use today

- The public [Satellite Visibility page](https://vmi3711898.contaboserver.net/visibility) returned HTTPS 200 with certificate verification on 8 December. It is a public research view, not a live disturbance-alert feed.
- An unauthenticated request to the app root returned HTTPS 401. The interactive preview remains protected and synthetic. The gateway configuration keeps selected research pages public, requires authentication for the app, and disables evidence uploads in this preview.
- The Contabo host-identity-checked SSH connection succeeded. The existing ForestProof web, API, and gateway containers were running; RDP remained bound to loopback. No server files, containers, firewall rules, or services were changed during these checks.

These checks establish page availability and the inspected access boundaries at that time. They do not certify the whole application, authorize real case data in the preview, or establish production security.

## Owner-review recovery

- The owner saved a new local review entry. Its private note and credentials remain on the owner's computer and are not reproduced here.
- An encrypted owner-review archive was created on removable storage and restored into a separate private local test copy. The restored SQLite database passed its integrity check and matched the latest saved review. This is a same-laptop recovery test; recovery from a lost laptop/profile or a separate device is not yet verified.
- The owner-review database is separate from the Contabo preview's synthetic API database and has a different schema. Do not copy it over or restore it into the shared preview database.
- The encrypted archive has not been transferred to Contabo. It covers the owner-review database only, not the application, the preview database, or the original NASA rasters.

## Contabo preview data boundary

Read-only checks found an existing persistent SQLite database behind the synthetic API. Its integrity check passed and its tables represent the demo observation/case workflow. The local owner-review store is a different database. Keep the two paths isolated until a deliberate, authenticated import or production storage design exists.

## Live-source qualification

NASA OPERA DIST-ALERT-HLS V1 remains the first source to qualify, not an active feed. The 7 December research record covers two acquisition dates across two overlapping tiles. The large difference in conservative quality-screen results between those dates is a reason to sample more dates; it is not a recurrence rate, accuracy estimate, freshness guarantee, or deduplicated-area coverage figure. The provisional Geta research rectangle is not an official boundary or an approved operational filter.

The current code still lacks an operational live ingestion path. Source-specific terms, permitted area, repeat usable coverage, measured host cost, authenticated owner identity, isolated durable LIVE storage, stale/unavailable behavior, source receipt/replay, and independent recovery remain launch gates. The RADD API key remains unused; its cost/quota and applicable terms are unresolved.

## Readiness decision

- **Educational research preview:** shareable today with its limitations stated.
- **Owner-only live pilot:** not ready.
- **Public live-monitoring product for general users:** not ready.

## Next sequence

1. Qualify more HLS acquisition dates and define an honest pilot-area description and minimum useful coverage/revisit rule.
2. Confirm rights, attribution, data-access terms, operating costs, and an allowed retrieval route before activation; compare RADD and GLAD-L only against the same criteria.
3. Implement a separate fail-closed LIVE path with bounded scheduled ingestion, immutable source receipts, replay/no-duplicate handling, person-level owner authentication, isolated persistence, and explicit stale/unavailable states.
4. Keep the private owner-review archive separate from the shared synthetic preview. Verify recovery access on an independent device and design a restore test for the eventual LIVE store and source receipts.
5. Carry one permitted genuine observation through review, response, follow-up, dossier export, and recovery before approving any public live projection.
