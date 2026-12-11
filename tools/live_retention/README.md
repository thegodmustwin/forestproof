# LIVE retention inventory

This is a **read-only review tool** for one authenticated ForestProof LIVE recovery bundle. It is not a retention policy, deletion command, backup catalog, or proof that all copies have been found.

The command prompts for the bundle's recovery passphrase without echoing it, authenticates/decrypts through `tools.live_recovery.encrypted_bundle`, and inspects validated SQLite snapshots and evidence objects in process memory. It writes only the aggregate JSON report to stdout. It never writes plaintext recovery files, changes a database, expires a backup, or deletes evidence.

## Run

Install the already-required LIVE recovery dependencies in the private operator environment, then run:

```sh
python -m tools.live_retention.inventory --bundle /private/path/forestproof-live.fpor
```

Optionally pin the evaluation instant for a reproducible report:

```sh
python -m tools.live_retention.inventory --bundle /private/path/forestproof-live.fpor --as-of 2026-12-11T12:00:00Z
```

The bundle path must be a regular file. On Linux it and its parent directory must be owned by the service account with modes `0600` and `0700`. The passphrase is entered at a hidden interactive prompt; never place it on the command line or in chat.

## What it reports

- Counts for LIVE observations, lineage-bound imports, cases, actions, follow-ups, receipts, queue jobs, policy revisions and owner sessions.
- For each retained receipt, an aggregate state based on its recorded retention period and the latest immutable policy revision: within the recorded window, deadline passed, policy superseded/not active, or retention rule missing.
- Counts and bytes for source receipt payloads, expired-by-date source and normalized material, and their dependent case/action/follow-up/evidence metadata.
- Evidence object counts/bytes and whether object hashes and sizes match their case metadata.
- The exact scope gaps: the command sees only the one supplied encrypted snapshot. Other host snapshots, recovery bundles, exports, Environmental Memory archives, laptop copies and external services need separate inventory.

## How to read a `review_required` result

It means a human must resolve the source's current rights, the intended retention of the associated investigation record, and every backup/export copy before any erasure is considered. It does **not** mean “delete this row now.” A source-retention expiry does not itself decide how long ForestProof may preserve human decisions, case notes, or an audit trail. Policy and audit ledgers are append-only in the current schemas. The tool always reports zero planned mutations and zero automatic deletions.

The output is aggregate-only: it includes no record IDs, source record IDs, geometry, review notes, evidence names, usernames, secrets, recovery passphrase, or paths. It is not a public status feed and should remain within the owner-operated environment.

## Current limitation

Only a single recovery bundle can be inspected per invocation. The tool does not search a server, backup account, laptop, object store, Bitwarden, or other archives. Repeat inspection of all copies and a separately approved purge process are later work. The currently registered LIVE source-validator set is empty, so an imported LIVE record will fail recovery/inventory validation until its exact approved source validator is installed. This is intentional fail-closed behavior.
