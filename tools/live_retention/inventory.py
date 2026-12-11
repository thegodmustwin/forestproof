"""Build an aggregate-only, read-only retention review from an encrypted LIVE bundle.

The bundle is authenticated and decrypted by the existing recovery validator,
inside this process. No plaintext snapshot is written to disk. This tool never
deletes or edits records, evidence, backups, secrets, or policy history.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import getpass
import hashlib
import hmac
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import stat
import sys
import warnings
from typing import Mapping

from services.worker.source_policy import SourcePolicy
from services.worker.source_receipts import SourceReceipt
from tools.live_recovery import encrypted_bundle as recovery


_REQUIRED_BUNDLE_MEMBERS = recovery.REQUIRED_ENTRIES
_MAX_BUNDLE_BYTES = recovery.MAX_ENVELOPE_BYTES
_MAX_SNAPSHOT_BYTES = recovery.MAX_DATABASE_BYTES
_MAX_BUNDLES_PER_RUN = 100
_RETENTION_RIGHTS = ("retain_source_bytes", "retain_normalized_records", "retain_receipt_metadata")


def _instant(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("The review time must be an ISO 8601 timestamp with a timezone.") from None
    else:
        raise ValueError("The review time must be an ISO 8601 timestamp with a timezone.")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("The review time must be an ISO 8601 timestamp with a timezone.")
    return parsed.astimezone(timezone.utc)


def classify_receipt_retention(
    *,
    acquired_at: str,
    imported_policy: SourcePolicy,
    latest_policy: SourcePolicy,
    as_of: datetime,
) -> dict[str, object]:
    """Classify a receipt for human review; never turns expiry into a delete command."""
    now = _instant(as_of)
    try:
        acquired = _instant(acquired_at)
    except ValueError:
        return {
            "deadline_passed": False,
            "policy_current": False,
            "review_required": True,
            "state": "ACQUISITION_TIME_UNREADABLE",
        }

    days = imported_policy.retention_days
    if days is None:
        deadline = None
        deadline_passed = False
        state = "RETENTION_RULE_MISSING"
    else:
        try:
            deadline = acquired + timedelta(days=days)
        except OverflowError:
            return {
                "deadline_passed": False,
                "policy_current": False,
                "review_required": True,
                "state": "RETENTION_DEADLINE_UNCOMPUTABLE",
            }
        deadline_passed = now >= deadline
        state = "RETENTION_DEADLINE_PASSED" if deadline_passed else "WITHIN_RECORDED_WINDOW"

    current = latest_policy
    same_revision = (current.policy_id, current.revision) == (
        imported_policy.policy_id, imported_policy.revision
    )
    validity = False
    if current.valid_from and current.expires_at:
        try:
            validity = _instant(current.valid_from) <= now < _instant(current.expires_at)
        except ValueError:
            validity = False
    rights_allow = all(getattr(current, right) == "ALLOW" for right in _RETENTION_RIGHTS)
    policy_current = same_revision and current.status == "APPROVED" and validity and rights_allow

    if not same_revision:
        state = "POLICY_SUPERSEDED_REVIEW"
    elif current.status != "APPROVED":
        state = "POLICY_NOT_APPROVED_REVIEW"
    elif not validity:
        state = "POLICY_OUTSIDE_VALIDITY_REVIEW"
    elif not rights_allow:
        state = "RETENTION_RIGHTS_UNCLEAR_REVIEW"

    review_required = state != "WITHIN_RECORDED_WINDOW" or not policy_current
    return {
        "deadline_passed": deadline_passed,
        "policy_current": policy_current,
        "review_required": review_required,
        "state": state,
        "deadline": deadline.isoformat().replace("+00:00", "Z") if deadline else None,
    }


def _memory_database(data: bytes) -> sqlite3.Connection:
    if not isinstance(data, bytes) or not 0 < len(data) <= _MAX_SNAPSHOT_BYTES:
        raise recovery.RecoveryError("A database snapshot is outside its supported size limit.")
    connection = sqlite3.connect(":memory:")
    try:
        connection.deserialize(data)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        return connection
    except (sqlite3.Error, ValueError):
        connection.close()
        raise recovery.RecoveryError("A database snapshot could not be inspected safely.") from None


def _count(connection: sqlite3.Connection, sql: str, params: tuple[object, ...] = ()) -> int:
    return int(connection.execute(sql, params).fetchone()[0])


def _safe_evidence_key(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise recovery.RecoveryError("An evidence reference is not a safe relative key.")
    key = PurePosixPath(value)
    if key.is_absolute() or key.as_posix() != value or any(part in {"", ".", ".."} for part in key.parts):
        raise recovery.RecoveryError("An evidence reference is not a safe relative key.")
    return key.as_posix()


def _policy_snapshots(connection: sqlite3.Connection) -> tuple[dict[tuple[str, int], SourcePolicy], dict[str, SourcePolicy]]:
    history: dict[tuple[str, int], SourcePolicy] = {}
    latest: dict[str, SourcePolicy] = {}
    rows = connection.execute(
        "SELECT policy_id, revision, payload_json, sha256 FROM policy_revisions ORDER BY policy_id, revision"
    )
    for row in rows:
        policy = SourcePolicy.from_json(row["payload_json"])
        digest = hashlib.sha256(row["payload_json"].encode("utf-8")).hexdigest()
        if (policy.policy_id != row["policy_id"] or policy.revision != row["revision"]
                or not hmac.compare_digest(digest, row["sha256"])):
            raise recovery.RecoveryError("A source-policy revision failed its digest check.")
        key = (policy.policy_id, policy.revision)
        history[key] = policy
        latest[policy.policy_id] = policy
    return history, latest


def _inspect_validated_bundle(
    files: Mapping[str, bytes],
    *,
    as_of: str | datetime,
    encrypted_bundle_bytes: int,
) -> dict[str, object]:
    """Inspect already decrypted bundle members and return counts, never source fields."""
    now = _instant(as_of)
    if not _REQUIRED_BUNDLE_MEMBERS.issubset(files):
        raise recovery.RecoveryError("The encrypted bundle is missing a required recovery component.")

    with ExitStack() as stack:
        case_db = stack.enter_context(_Closing(_memory_database(files["case.sqlite3"])))
        auth_db = stack.enter_context(_Closing(_memory_database(files["owner-auth.sqlite3"])))
        queue_db = stack.enter_context(_Closing(_memory_database(files["queue-receipts.sqlite3"])))
        policy_db = stack.enter_context(_Closing(_memory_database(files["source-policies.sqlite3"])))

        case_version = int(case_db.execute("PRAGMA user_version").fetchone()[0])
        case_observations = _count(case_db, "SELECT COUNT(*) FROM observations")
        case_rows = _count(case_db, "SELECT COUNT(*) FROM investigation_cases")
        event_rows = _count(case_db, "SELECT COUNT(*) FROM case_events")
        audit_rows = _count(case_db, "SELECT COUNT(*) FROM audit_events")
        evidence_rows = case_db.execute(
            "SELECT id, case_id, storage_key, sha256, byte_size FROM evidence_assets"
        ).fetchall()

        evidence_objects = {
            name.removeprefix("evidence/"): data
            for name, data in files.items() if name.startswith("evidence/")
        }
        evidence_total_bytes = sum(len(data) for data in evidence_objects.values())
        referenced_keys: set[str] = set()
        evidence_missing = 0
        evidence_mismatched = 0
        for row in evidence_rows:
            key = _safe_evidence_key(row["storage_key"])
            referenced_keys.add(key)
            data = evidence_objects.get(key)
            if data is None:
                evidence_missing += 1
            elif len(data) != row["byte_size"] or hashlib.sha256(data).hexdigest() != row["sha256"]:
                evidence_mismatched += 1

        live_schema_has_lineage = case_version >= 2
        lineages: dict[str, sqlite3.Row] = {}
        if live_schema_has_lineage:
            lineages = {
                row["receipt_id"]: row
                for row in case_db.execute(
                    "SELECT receipt_id, observation_id, policy_id, policy_revision FROM live_import_ledger"
                )
            }
        linked_observations = len(lineages)
        unbound_observations = max(0, case_observations - linked_observations)
        imported_cases = case_db.execute(
            """SELECT COUNT(DISTINCT c.id)
               FROM investigation_cases c
               JOIN live_import_ledger l ON l.observation_id = c.observation_id"""
        ).fetchone()[0] if live_schema_has_lineage else 0

        policy_history, latest_policies = _policy_snapshots(policy_db)
        receipts = queue_db.execute(
            """SELECT receipt_id, metadata_json, envelope_sha256, payload_sha256, payload_bytes, payload
               FROM source_receipts"""
        ).fetchall()
        receipt_count = len(receipts)
        receipt_payload_bytes = 0
        category_counts: Counter[str] = Counter()
        review_receipt_ids: set[str] = set()
        imported_receipt_ids = set(lineages)
        past_deadline_payload_bytes = 0
        past_deadline_normalized_bytes = 0
        imported_case_ids: set[str] = set()
        imported_case_event_ids: set[str] = set()
        imported_case_action_ids: set[str] = set()
        imported_case_follow_up_ids: set[str] = set()
        imported_case_evidence_ids: set[str] = set()
        review_case_ids: set[str] = set()
        review_case_event_ids: set[str] = set()
        review_action_ids: set[str] = set()
        review_follow_up_ids: set[str] = set()
        review_evidence_ids: set[str] = set()
        evidence_size_by_id = {row["id"]: int(row["byte_size"]) for row in evidence_rows}

        for row in receipts:
            payload = bytes(row["payload"])
            receipt = SourceReceipt.from_stored(row["metadata_json"], payload, row["envelope_sha256"])
            if (receipt.payload_sha256 != row["payload_sha256"]
                    or receipt.payload_bytes != row["payload_bytes"]):
                raise recovery.RecoveryError("A retained source payload failed its size or digest check.")
            receipt_payload_bytes += receipt.payload_bytes
            imported_policy = policy_history.get((receipt.policy_id, receipt.policy_revision))
            latest_policy = latest_policies.get(receipt.policy_id)
            if imported_policy is None or latest_policy is None:
                raise recovery.RecoveryError("A retained source receipt has no matching policy history.")
            retention = classify_receipt_retention(
                acquired_at=receipt.acquired_at, imported_policy=imported_policy,
                latest_policy=latest_policy, as_of=now,
            )
            category = str(retention["state"])
            category_counts[category] += 1
            if retention["review_required"]:
                review_receipt_ids.add(receipt.receipt_id)
            if retention["deadline_passed"]:
                past_deadline_payload_bytes += receipt.payload_bytes
                normalized = receipt.normalized_observation_json
                if normalized is not None:
                    past_deadline_normalized_bytes += len(normalized.encode("utf-8"))

            lineage = lineages.get(receipt.receipt_id)
            if lineage is not None:
                observation_id = lineage["observation_id"]
                cases = case_db.execute(
                    "SELECT id FROM investigation_cases WHERE observation_id = ?", (observation_id,)
                ).fetchall()
                for case in cases:
                    case_id = case["id"]
                    imported_case_ids.add(case_id)
                    event_ids = {row[0] for row in case_db.execute(
                        "SELECT id FROM case_events WHERE case_id = ?", (case_id,)
                    )}
                    action_ids = {row[0] for row in case_db.execute(
                        "SELECT id FROM case_actions WHERE case_id = ?", (case_id,)
                    )}
                    follow_up_ids = {row[0] for row in case_db.execute(
                        "SELECT id FROM follow_up_assessments WHERE case_id = ?", (case_id,)
                    )}
                    evidence_ids = {row[0] for row in case_db.execute(
                        "SELECT id FROM evidence_assets WHERE case_id = ?", (case_id,)
                    )}
                    imported_case_event_ids.update(event_ids)
                    imported_case_action_ids.update(action_ids)
                    imported_case_follow_up_ids.update(follow_up_ids)
                    imported_case_evidence_ids.update(evidence_ids)
                    if receipt.receipt_id in review_receipt_ids:
                        review_case_ids.add(case_id)
                        review_case_event_ids.update(event_ids)
                        review_action_ids.update(action_ids)
                        review_follow_up_ids.update(follow_up_ids)
                        review_evidence_ids.update(evidence_ids)

        job_states = Counter(row[0] for row in queue_db.execute(
            "SELECT status FROM ingestion_jobs"
        ))
        ungoverned_counts = {
            "worker_jobs": _count(queue_db, "SELECT COUNT(*) FROM ingestion_jobs"),
            "worker_audit_events": _count(queue_db, "SELECT COUNT(*) FROM queue_audit_events"),
            "source_checkpoints": _count(queue_db, "SELECT COUNT(*) FROM source_checkpoints"),
            "source_policy_revisions": len(policy_history),
            "owner_auth_audit_events": _count(auth_db, "SELECT COUNT(*) FROM owner_auth_events"),
            "case_audit_events": audit_rows,
            "encrypted_bundle_contains_runtime_secrets": True,
        }
        active_sessions = revoked_sessions = inactive_sessions = unreadable_sessions = 0
        for session in auth_db.execute(
            "SELECT last_seen_at, expires_at, revoked_at FROM owner_sessions"
        ):
            if session["revoked_at"] is not None:
                revoked_sessions += 1
                continue
            try:
                active = _instant(session["expires_at"]) > now and _instant(session["last_seen_at"]) > now - timedelta(minutes=30)
            except ValueError:
                unreadable_sessions += 1
                continue
            if active:
                active_sessions += 1
            else:
                inactive_sessions += 1
        login_limit_rows = _count(auth_db, "SELECT COUNT(*) FROM owner_login_limits")

        report = {
            "report_schema_version": 1,
            "mode": "READ_ONLY_DRY_RUN",
            "as_of": now.isoformat().replace("+00:00", "Z"),
            "snapshot": {
                "encrypted_bytes": encrypted_bundle_bytes,
                "inspected_bundle_count": 1,
                "all_recovery_components_authenticated": True,
                "plaintext_written_to_disk": False,
            },
            "live_case_store": {
                "schema_version": case_version,
                "observations": case_observations,
                "lineage_bound_observations": linked_observations,
                "unbound_or_legacy_observations": unbound_observations,
                "cases": case_rows,
                "cases_linked_to_lineage": int(imported_cases),
                "case_events_linked_to_lineage_cases": len(imported_case_event_ids),
                "actions_linked_to_lineage_cases": len(imported_case_action_ids),
                "follow_ups_linked_to_lineage_cases": len(imported_case_follow_up_ids),
                "evidence_metadata_rows_linked_to_lineage_cases": len(imported_case_evidence_ids),
                "all_case_events": event_rows,
                "all_audit_events": audit_rows,
            },
            "source_receipts": {
                "count": receipt_count,
                "imported": len(imported_receipt_ids),
                "not_imported": max(0, receipt_count - len(imported_receipt_ids)),
                "payload_bytes": receipt_payload_bytes,
                "retention_states": dict(sorted(category_counts.items())),
                "receipts_requiring_owner_review": len(review_receipt_ids),
                "payload_bytes_past_recorded_deadline": past_deadline_payload_bytes,
                "normalized_bytes_past_recorded_deadline": past_deadline_normalized_bytes,
                "dependent_cases_requiring_review": len(review_case_ids),
                "dependent_case_events_requiring_review": len(review_case_event_ids),
                "dependent_actions_requiring_review": len(review_action_ids),
                "dependent_follow_ups_requiring_review": len(review_follow_up_ids),
                "dependent_evidence_rows_requiring_review": len(review_evidence_ids),
                "dependent_evidence_metadata_bytes_requiring_review": sum(
                    evidence_size_by_id.get(asset_id, 0) for asset_id in review_evidence_ids
                ),
            },
            "evidence_objects": {
                "count": len(evidence_objects),
                "bytes": evidence_total_bytes,
                "metadata_rows": len(evidence_rows),
                "missing_referenced_objects": evidence_missing,
                "digest_or_size_mismatches": evidence_mismatched,
                "unreferenced_objects": len(set(evidence_objects) - referenced_keys),
            },
            "owner_auth": {
                "active_sessions_at_review_time": active_sessions,
                "inactive_or_expired_sessions": max(0, inactive_sessions),
                "revoked_sessions": revoked_sessions,
                "unreadable_session_timestamps": unreadable_sessions,
                "login_limit_records": login_limit_rows,
                "append_only_auth_events": ungoverned_counts["owner_auth_audit_events"],
            },
            "queue_and_policy_history": {
                "jobs_by_state": dict(sorted(job_states.items())),
                "append_only_worker_audit_events": ungoverned_counts["worker_audit_events"],
                "source_checkpoints": ungoverned_counts["source_checkpoints"],
                "append_only_policy_revisions": ungoverned_counts["source_policy_revisions"],
            },
            "retention_plan": {
                "automatic_deletions": 0,
                "planned_mutations": 0,
                "review_required_receipts": len(review_receipt_ids),
                "dependent_case_records_are_preserved_pending_separate_policy": True,
                "append_only_audit_and_policy_history_are_not_delete_targets": True,
                "status": "REVIEW_ONLY_NO_DELETE_ACTIONS",
            },
            "not_inventoried_by_this_snapshot": [
                "other encrypted backups or host snapshots",
                "exports copied outside this recovery bundle",
                "Environmental Memory archives outside the LIVE recovery bundle",
                "copies stored on other machines or services",
            ],
            "retention_rules_still_needed_for": [
                "human case notes, decisions, actions and follow-ups",
                "owner authentication and append-only audit records",
                "backup expiry and withdrawal propagation",
                "external dossier exports and copies",
                "evidence files whose source permission changes",
            ],
            "inventory_integrity": {
                "status": "REVIEW_REQUIRED" if (
                    evidence_missing or evidence_mismatched or case_version < 2 or unbound_observations
                ) else "CHECKS_PASSED",
                "case_lineage_status": "VALIDATED_V2" if case_version >= 2 else "NOT_PRESENT_LEGACY_SCHEMA",
                "receipt_to_policy_lineage_validated": True,
                "evidence_object_links_checked": True,
                "governs_source_truth_or_legal_meaning": False,
            },
            "scope_note": (
                "Counts describe one authenticated encrypted recovery snapshot. They are not a purge order, "
                "a source-rights decision, or proof that all copies have been found."
            ),
        }
        return report


class _Closing:
    """Tiny context-manager adapter for sqlite connections used with ExitStack."""

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def __enter__(self) -> sqlite3.Connection:
        return self.connection

    def __exit__(self, *_exc: object) -> None:
        self.connection.close()


def inventory_envelope(
    envelope: bytes,
    passphrase: str,
    *,
    as_of: str | datetime,
) -> dict[str, object]:
    """Authenticate, validate and inspect a bundle without writing decrypted files."""
    files = recovery.decrypt_bundle(envelope, passphrase)
    return _inspect_validated_bundle(
        files, as_of=as_of, encrypted_bundle_bytes=len(envelope),
    )


def combine_snapshot_reports(
    reports: list[dict[str, object]],
    *,
    as_of: str | datetime,
) -> dict[str, object]:
    """Keep multiple backup snapshots distinct so duplicated records are not summed."""
    if not 2 <= len(reports) <= _MAX_BUNDLES_PER_RUN:
        raise ValueError(f"A multi-snapshot inventory requires between 2 and {_MAX_BUNDLES_PER_RUN} reports.")
    if any(report.get("mode") != "READ_ONLY_DRY_RUN" for report in reports):
        raise ValueError("Every snapshot must be a completed read-only inventory.")
    now = _instant(as_of)
    return {
        "report_schema_version": 2,
        "mode": "READ_ONLY_DRY_RUN",
        "as_of": now.isoformat().replace("+00:00", "Z"),
        "snapshot_count": len(reports),
        "automatic_deletions": 0,
        "planned_mutations": 0,
        "snapshots": [
            {"snapshot_index": index + 1, "inventory": report}
            for index, report in enumerate(reports)
        ],
        "scope_note": (
            "Each authenticated backup is reported separately. Counts are not summed or deduplicated across "
            "snapshots; the same record may appear in more than one backup. This does not discover other copy types."
        ),
    }


def _read_private_bundle(path: Path) -> bytes:
    absolute = Path(os.path.abspath(path))
    if any(component.is_symlink() for component in (absolute, *absolute.parents)):
        raise recovery.RecoveryError("Bundle paths cannot contain symbolic links.")
    try:
        metadata = absolute.stat(follow_symlinks=False)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise recovery.RecoveryError("The encrypted bundle must be a regular single-link file.")
        if os.name == "posix" and (
            metadata.st_uid != os.geteuid() or stat.S_IMODE(metadata.st_mode) != 0o600
            or absolute.parent.stat(follow_symlinks=False).st_uid != os.geteuid()
            or stat.S_IMODE(absolute.parent.stat(follow_symlinks=False).st_mode) != 0o700
        ):
            raise recovery.RecoveryError("The encrypted bundle and its directory must be private.")
        if metadata.st_size <= 0 or metadata.st_size > _MAX_BUNDLE_BYTES:
            raise recovery.RecoveryError("The encrypted bundle is empty or exceeds its supported size.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(absolute, flags)
        try:
            opened = os.fstat(descriptor)
            if (not stat.S_ISREG(opened.st_mode) or opened.st_dev != metadata.st_dev
                    or opened.st_ino != metadata.st_ino or opened.st_nlink != 1):
                raise recovery.RecoveryError("The encrypted bundle changed while it was opened.")
            if os.name == "posix" and (
                opened.st_uid != os.geteuid() or stat.S_IMODE(opened.st_mode) != 0o600
            ):
                raise recovery.RecoveryError("The encrypted bundle permissions changed while it was opened.")
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                content = stream.read(_MAX_BUNDLE_BYTES + 1)
            after = os.fstat(descriptor)
            if (after.st_size != opened.st_size or after.st_mtime_ns != opened.st_mtime_ns
                    or after.st_ino != opened.st_ino or after.st_dev != opened.st_dev):
                raise recovery.RecoveryError("The encrypted bundle changed while it was read.")
        finally:
            os.close(descriptor)
    except OSError:
        raise recovery.RecoveryError("The encrypted bundle could not be read safely.") from None
    if len(content) != metadata.st_size or len(content) > _MAX_BUNDLE_BYTES:
        raise recovery.RecoveryError("The encrypted bundle changed or exceeds its supported size.")
    return content


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create an aggregate-only, read-only retention review from encrypted LIVE backups."
    )
    parser.add_argument(
        "--bundle", required=True, action="append", type=Path,
        help="private encrypted .fpor recovery bundle; repeat to inspect multiple snapshots separately",
    )
    parser.add_argument(
        "--as-of", help="review time as a timezone-qualified ISO 8601 timestamp (defaults to current UTC time)"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if len(args.bundle) > _MAX_BUNDLES_PER_RUN:
        print("Retention inventory supports at most 100 encrypted bundles per run.", file=sys.stderr)
        return 2
    if not sys.stdin.isatty():
        print("A private interactive terminal is required for the hidden recovery prompt.", file=sys.stderr)
        return 2
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            review_time = args.as_of or datetime.now(timezone.utc)
            reports: list[dict[str, object]] = []
            for index, bundle_path in enumerate(args.bundle, start=1):
                envelope = _read_private_bundle(bundle_path)
                passphrase = getpass.getpass(f"Recovery passphrase for snapshot {index} (hidden): ")
                reports.append(inventory_envelope(envelope, passphrase, as_of=review_time))
                del passphrase, envelope
        report = reports[0] if len(reports) == 1 else combine_snapshot_reports(reports, as_of=review_time)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except (recovery.RecoveryError, OSError, sqlite3.Error, ValueError, UnicodeError, getpass.GetPassWarning):
        print("Retention inventory did not complete; no files or records were changed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
