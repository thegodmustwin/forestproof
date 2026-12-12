# LIVE retention inventory

This is a **read-only review tool** for one or more authenticated ForestProof LIVE recovery bundles. It is not a retention policy, deletion command, complete backup catalog, or proof that all copies have been found.

The command prompts for the bundle's recovery passphrase without echoing it, authenticates/decrypts through `tools.live_recovery.encrypted_bundle`, and inspects validated SQLite snapshots and evidence objects in process memory. It writes only the aggregate JSON report to stdout. It never writes plaintext recovery files, changes a database, expires a backup, or deletes evidence.

## Run

Install the already-required LIVE recovery dependencies in the private operator environment, then run:

```sh
python -m tools.live_retention.inventory --bundle /private/path/forestproof-live.fpor
```

To inspect several encrypted snapshots in one run, repeat `--bundle`. Each hidden passphrase is requested separately. Snapshot reports remain separate because the same records may be present in multiple backups; their counts are never added together.

```sh
python -m tools.live_retention.inventory \
  --bundle /private/path/forestproof-live-2026-12-01.fpor \
  --bundle /private/path/forestproof-live-2026-12-08.fpor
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
- The exact scope gaps: the command sees only the supplied encrypted snapshots. Host snapshots, exports, Environmental Memory archives, laptop copies and external services still need separate inventory.

## How to read a `review_required` result

It means a human must resolve the source's current rights, the intended retention of the associated investigation record, and every backup/export copy before any erasure is considered. It does **not** mean “delete this row now.” A source-retention expiry does not itself decide how long ForestProof may preserve human decisions, case notes, or an audit trail. Policy and audit ledgers are append-only in the current schemas. The tool always reports zero planned mutations and zero automatic deletions.

The output is aggregate-only: it includes no record IDs, source record IDs, geometry, review notes, evidence names, usernames, secrets, recovery passphrase, or paths. It is not a public status feed and should remain within the owner-operated environment.

## Current limitation

The tool accepts at most 100 recovery bundles per invocation and reports each independently. It does not search a server, backup account, laptop, object store, Bitwarden, or other archives, and it cannot identify overlap between distinct snapshots. The companion private declared-copy register is described below; any purge process still requires separately approved policy and implementation. The currently registered LIVE source-validator set is empty, so an imported LIVE record will fail recovery/inventory validation until its exact approved source validator is installed. This is intentional fail-closed behavior.


## Private declared-copy register

`python -m tools.live_retention.copy_register --manifest <private-register.json>` reads a strict operator-maintained JSON register and prints aggregate counts plus redacted per-entry checks indexed by manifest order. Start from `tools/live_retention/copy-register.example.json`, but keep the working copy outside the repository (for example, in a private ForestProof operations directory). The example contains no real paths or storage references.

A register entry is a declaration, not discovery. Include only a copy you can identify; use `UNKNOWN` for uncertain storage and UNKNOWN for uncertain reported state. Copy classes include LIVE recovery bundles, host snapshots, dossier exports, Environmental Memory archives, public projections, and other off-host copies. Classes absent from the report mean “not declared in this manifest,” not “no such copy exists.”

Remote references are never contacted. Operator claims such as “integrity checked,” “restore tested,” or “provider confirmed” remain unverified claims in the report. An explicitly declared local file is checked read-only for a regular single-link file and reported only as present, missing, or unsafe/unreadable. If an expected SHA-256 is supplied, the tool streams files up to 2 GiB and reports only match/mismatch; files above that limit are not hashed. A match is only a comparison with the operator-supplied value: it does not prove the value is trusted, the file is encrypted, decryptable, valid, or restorable. No file is created, edited, expired, moved or deleted.

The report omits all locators, references, evidence labels and digests; the anonymous entry number lets the operator find the declaration in the private manifest. On Linux, the manifest must be a regular file owned by the operator with mode 0600, inside an operator-owned directory with mode 0700. On Windows, the tool rejects UNC paths, network drives, and reparse-point paths, but does not inspect ACLs; store the manifest in a user-protected location and do not place it in Git. On Linux, known network and FUSE mount types are rejected. The CLI never contacts remote storage or any provider.

A recorded retention deadline produces `EXPIRY_REVIEW_DUE`, never an erase action. Reports always say `complete_discovery_proven: false`, zero restore tests performed, zero planned mutations, and zero automatic deletions. The operator must separately verify each backup by using the recovery verifier and restore workflow. An empty manifest is valid but only means there are no declarations yet.

Example:

~~~
python -m tools.live_retention.copy_register --manifest /private/forestproof-ops/copy-register.private.json --as-of 2026-12-12T12:00:00Z
~~~

The manifest is limited to 1 MiB and 500 declarations. It should remain private because local paths and external storage references can be sensitive even though the report redacts them.
