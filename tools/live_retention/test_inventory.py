from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from services.worker.source_policy import SourcePolicy
from tools.live_recovery import encrypted_bundle as recovery
from tools.live_recovery import test_encrypted_bundle as fixtures
from tools.live_retention.inventory import (
    _MAX_BUNDLES_PER_RUN,
    _parser,
    classify_receipt_retention,
    combine_snapshot_reports,
    inventory_envelope,
)


class TestLiveRetentionInventory(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix", "LIVE recovery bundle fixture creation is Linux-only")
    def test_inventory_reports_aggregates_without_changing_or_restoring_bundle(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        private = root / "private"
        private.mkdir(mode=0o700)
        private.chmod(0o700)
        case_db = private / "case.sqlite3"
        auth_db = private / "auth.sqlite3"
        queue_db = private / "queue.sqlite3"
        policy_db = private / "policy.sqlite3"
        evidence = private / "evidence"
        evidence.mkdir(mode=0o700)
        evidence.chmod(0o700)
        api_secrets = private / "api-secrets.env"
        web_secrets = private / "web-secrets.env"
        runtime_config = private / "runtime.json"
        fixtures.make_case_database(case_db)
        fixtures.make_auth_database(auth_db)
        fixtures.make_queue_database(queue_db)
        fixtures.make_policy_database(policy_db)
        evidence_file = evidence / "source" / "receipt.bin"
        fixtures.private_file(evidence_file, b"original-receipt-fixture")
        evidence_file.parent.chmod(0o700)
        fixtures.private_file(
            api_secrets,
            b"# generated fixture\n"
            b"FORESTPROOF_OWNER_PASSWORD_VERIFIER=scrypt$32768$8$1$"
            b"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa$"
            b"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\n"
            b"FORESTPROOF_OWNER_SESSION_PEPPER=" + b"B" * 43 + b"\n"
            b"FORESTPROOF_INTERNAL_API_TOKEN=" + b"A" * 43 + b"\n",
        )
        fixtures.private_file(web_secrets, b"FORESTPROOF_INTERNAL_API_TOKEN=" + b"A" * 43 + b"\n")
        config = {
            "schema_version": 1,
            "mode": "live",
            "owner_auth_enabled": True,
            "live_case_store_enabled": True,
            "live_acquisition_enabled": False,
            "public_projection_enabled": False,
            "owner_subject": "owner",
            "web_origin": "https://forestproof.example",
            "storage": {
                "case_database": str(case_db),
                "owner_auth_database": str(auth_db),
                "queue_receipts_database": str(queue_db),
                "source_policy_database": str(policy_db),
                "evidence_directory": str(evidence),
            },
        }
        fixtures.private_file(runtime_config, json.dumps(config, sort_keys=True).encode())
        envelope = recovery.create_bundle(
            case_database=case_db, owner_auth_database=auth_db,
            queue_receipts_database=queue_db, source_policy_database=policy_db,
            evidence_directory=evidence, api_secrets_file=api_secrets,
            web_secrets_file=web_secrets, runtime_config_file=runtime_config,
            passphrase=fixtures.PASSPHRASE,
        )
        input_files = (
            case_db, auth_db, queue_db, policy_db,
            api_secrets, web_secrets, runtime_config, evidence_file,
        )
        before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in input_files}

        report = inventory_envelope(
            envelope, fixtures.PASSPHRASE, as_of="2026-12-11T12:00:00Z",
        )
        repeated_snapshot = inventory_envelope(
            envelope, fixtures.PASSPHRASE, as_of="2026-12-11T12:00:00Z",
        )
        combined = combine_snapshot_reports(
            [report, repeated_snapshot], as_of="2026-12-11T12:00:00Z",
        )

        self.assertEqual(report["mode"], "READ_ONLY_DRY_RUN")
        self.assertEqual(combined["snapshot_count"], 2)
        self.assertEqual(combined["snapshots"][0]["inventory"]["source_receipts"]["count"], 1)
        self.assertEqual(combined["snapshots"][1]["inventory"]["source_receipts"]["count"], 1)
        self.assertEqual(combined["automatic_deletions"], 0)
        self.assertEqual(combined["planned_mutations"], 0)
        self.assertEqual(report["retention_plan"]["automatic_deletions"], 0)
        self.assertEqual(report["retention_plan"]["planned_mutations"], 0)
        self.assertEqual(report["source_receipts"]["count"], 1)
        self.assertEqual(report["source_receipts"]["retention_states"], {"WITHIN_RECORDED_WINDOW": 1})
        self.assertEqual(report["evidence_objects"]["count"], 1)
        self.assertEqual(report["evidence_objects"]["missing_referenced_objects"], 0)
        self.assertEqual(report["evidence_objects"]["digest_or_size_mismatches"], 0)
        self.assertEqual(report["inventory_integrity"]["case_lineage_status"], "NOT_PRESENT_LEGACY_SCHEMA")
        self.assertEqual(report["inventory_integrity"]["status"], "REVIEW_REQUIRED")
        rendered = str(report)
        for private_value in ("fixture-live-case", "fixture-record", "hash-only-fixture", "FORESTPROOF_INTERNAL_API_TOKEN"):
            self.assertNotIn(private_value, rendered)
        self.assertEqual(before, {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in input_files})
        self.assertEqual(sorted(path.name for path in root.iterdir()), ["private"])
        with self.assertRaises(recovery.RecoveryError):
            inventory_envelope(envelope, "wrong-recovery-phrase-long-enough", as_of="2026-12-11T12:00:00Z")

    def test_policy_deadline_and_supersession_require_review_not_deletion(self) -> None:
        policy = fixtures.fixture_policy()

        within = classify_receipt_retention(
            acquired_at="2026-12-03T00:00:00Z", imported_policy=policy, latest_policy=policy,
            as_of="2026-12-11T12:00:00Z",
        )
        self.assertEqual(within["state"], "WITHIN_RECORDED_WINDOW")
        self.assertFalse(within["review_required"])
        self.assertEqual(within["deadline"], "2027-01-02T00:00:00Z")

        expired = classify_receipt_retention(
            acquired_at="2026-12-03T00:00:00Z", imported_policy=policy, latest_policy=policy,
            as_of="2027-01-02T00:00:00Z",
        )
        self.assertTrue(expired["deadline_passed"])
        self.assertTrue(expired["review_required"])

        withdrawn = SourcePolicy.from_mapping({**policy.as_dict(), "revision": 2, "status": "WITHDRAWN"})
        superseded = classify_receipt_retention(
            acquired_at="2026-12-03T00:00:00Z", imported_policy=policy, latest_policy=withdrawn,
            as_of="2026-12-11T12:00:00Z",
        )
        self.assertEqual(superseded["state"], "POLICY_SUPERSEDED_REVIEW")
        self.assertTrue(superseded["review_required"])

    def test_malformed_recovery_bundle_never_returns_an_inventory(self) -> None:
        with self.assertRaises(recovery.RecoveryError):
            inventory_envelope(b"not-a-recovery-bundle", "unused-long-recovery-phrase", as_of="2026-12-11T00:00:00Z")

    def test_multiple_snapshots_remain_separate_and_are_not_summed(self) -> None:
        snapshot = {
            "mode": "READ_ONLY_DRY_RUN",
            "source_receipts": {"count": 3},
            "retention_plan": {"automatic_deletions": 0, "planned_mutations": 0},
        }
        report = combine_snapshot_reports(
            [snapshot, snapshot], as_of="2026-12-11T12:00:00Z",
        )
        self.assertEqual(report["snapshot_count"], 2)
        self.assertEqual(report["snapshots"][0]["inventory"]["source_receipts"]["count"], 3)
        self.assertEqual(report["snapshots"][1]["inventory"]["source_receipts"]["count"], 3)
        self.assertEqual(report["automatic_deletions"], 0)
        self.assertEqual(report["planned_mutations"], 0)
        self.assertIn("not summed or deduplicated", report["scope_note"])

    def test_multi_snapshot_limit_and_repeated_bundle_cli_argument(self) -> None:
        report = {"mode": "READ_ONLY_DRY_RUN"}
        with self.assertRaises(ValueError):
            combine_snapshot_reports([report] * (_MAX_BUNDLES_PER_RUN + 1), as_of="2026-12-11T12:00:00Z")
        args = _parser().parse_args(["--bundle", "one.fpor", "--bundle", "two.fpor"])
        self.assertEqual([path.name for path in args.bundle], ["one.fpor", "two.fpor"])


if __name__ == "__main__":
    unittest.main()
