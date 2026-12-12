# LIVE retention inventory and dry-run contract

**Status:** implementation candidate, read-only. No real LIVE data has been inspected. The LIVE database/import and encrypted LIVE backup path are not enabled, and this document does not establish provider terms or an owner-approved retention period.

## Purpose

The source-bound import candidate already fails closed when its approved source policy or retention window is no longer current. That prevents an owner read from treating withdrawn or expired authority as active. It does not remove retained payload bytes, normalized observations, private evidence, queue metadata, or old recovery copies. Those copies can outlive the UI's access decision.

Before any retention erasure is designed, ForestProof needs to see what depends on a source observation and where a reviewed snapshot still carries those records. The first step is deliberately an inventory, not a purge.

## What the implementation inspects

`python -m tools.live_retention.inventory --bundle <private-encrypted-bundle>` prompts for the hidden recovery passphrase and uses `tools.live_recovery.encrypted_bundle.decrypt_bundle` to authenticate, decrypt, and validate that snapshot. Repeat `--bundle` (up to 100 total) to inspect multiple snapshots; each is prompted separately and returned as a separate report. Decrypted bytes stay in process memory. The tool opens SQLite images as in-memory, `query_only` databases and returns aggregate JSON only.

The report covers:

- LIVE observation and append-only import-lineage counts, including legacy/unbound records.
- Queue job states, source-receipt payload counts/bytes, policy history, and owner-session state.
- For every receipt, the recorded acquisition time plus the exact linked policy's retention period, alongside whether that revision remains the latest currently approved and in-date revision with all three source-retention rights set to `ALLOW`.
- Cases, case events, actions, follow-ups, and evidence metadata that depend on lineage-bound observations or receipts requiring review.
- Evidence object count/bytes and storage-key, byte-length, and SHA-256 agreement with evidence metadata.
- Data classes whose lifecycle has no policy in the current schemas, and copies the supplied snapshots cannot find.

The receipt result is a review category, not an instruction. A passed deadline, a superseded/withdrawn policy, a missing retention period, or unclear permission always requires an owner rights and case-retention review. Nothing is automatically deleted. The output includes no record identifiers, source record IDs, geometry, case text, evidence filenames, usernames, secrets, recovery phrase, or filesystem paths.

## What the tool does not inspect

Each encrypted bundle is one point-in-time view. The command can inspect several explicitly supplied bundles, but it reports them separately and cannot discover a hosting-provider snapshot, a laptop copy, an object-store version, a published projection, or an exported dossier. Environmental Memory is a separate archive candidate and is outside the LIVE recovery format. No complete-erasure conclusion can be drawn until those places are enumerated.

The current source validator registry is empty. If a bundle contains a LIVE import, the same recovery validator gate requires its exact trusted source validator to be present; otherwise bundle inspection fails closed. This keeps inventory aligned with recovery rather than accepting a saved `PASS` label alone.

The current LIVE store has append-only import lineage, source-receipt, source-policy, queue-audit, and owner-auth-audit records. The tool reports their counts; it does not rewrite them. Human decisions and legal holds have no separate retention policy in the current schema. Source-provider rights cannot decide that question by themselves.

## Before an actual deletion system

Define independent, source-linked rules for raw source bytes, normalized records, receipt metadata, evidence attachments, human-authored case notes/decisions, authentication events, audit ledgers, published projections, exports, and each backup class. For withdrawal, distinguish immediate access revocation from eventual payload erasure and from the minimum tombstone/provenance that must survive. Then enumerate all copies, record an authorized deletion event, propagate or expire every affected copy, and prove the remaining case/recovery format still validates without retaining material that the source forbids.

Do not remove an immutable receipt or its queue job before a versioned tombstone/recovery format exists. Existing recovery validates exact receipt and policy links; deleting dependencies without a deliberate schema and validator change would break reproducibility or incorrectly make recovery pass. A post-erase restore drill and source-owner review are required before calling the process complete.

## Current verification boundary

The Windows Python 3.12 inventory suite now runs 5 cases (4 passed; the Linux-only bundle fixture test is skipped on Windows), and `compileall` passes. Hosted Verify ForestProof run [48836832249](https://github.com/thegodmustwin/forestproof/actions/runs/48836832249) passed all seven jobs for the initial implementation. Current-head run [48840563856](https://github.com/thegodmustwin/forestproof/actions/runs/48840563856) passed all seven jobs for multi-snapshot commit `18d011f`, including the Linux-only encrypted-bundle integration with generated fixtures. This tool has not been run against a production bundle or the Contabo server. No source records, owner credentials, real case, public projection, or personal evidence were used.

## Private declared-copy register

The companion `python -m tools.live_retention.copy_register --manifest <private-register.json>` command accepts a strict, operator-maintained declaration of known copies. It classifies copy type, storage kind, data classes, owner-reported state, owner-reported verification and optional retention date. It checks only explicitly named local files for safe regular-file presence and, optionally, match to a user-supplied SHA-256. It emits aggregate counts and redacted per-entry statuses indexed by manifest order, and never returns paths, storage locators, evidence references or hashes. The manifest must remain outside Git.

This is not device scanning or provider discovery. Remote storage is never contacted; reported claims are not independently verified; no restore is attempted; and unlisted copies may exist. A digest match does not prove authenticity, encryption, decryptability or restore. Linux checks private modes for the register and local files and rejects known network/FUSE mounts. Windows UNC/network drives and reparse-point paths are rejected, but Windows ACLs are not verified. Expiry means review, not deletion. The report always marks discovery incomplete and zeroes restore tests, mutations and deletions. The empty example file is a schema aid only; it does not describe the owner's actual backup set. Implementation commit `471c382` passed all seven hosted jobs in [run 48934272870](https://github.com/thegodmustwin/forestproof/actions/runs/48934272870); no production bundle or copy register was supplied.

Run it only in an operator-controlled environment:

~~~
`python -m tools.live_retention.copy_register --manifest /private/forestproof-ops/copy-register.private.json`
~~~
