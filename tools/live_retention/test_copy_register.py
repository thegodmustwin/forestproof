from __future__ import annotations

import hashlib
import os
from unittest.mock import patch
import sys
import json
from pathlib import Path
import tempfile
import unittest

from tools.live_retention.copy_register import CopyRegisterError, audit_copy_register


def manifest_with(*copies: dict[str, object]) -> dict[str, object]:
    return {
        "schema_version": 1,
        "assessed_at": "2026-12-12T00:00:00Z",
        "copies": list(copies),
    }


def remote_copy(**overrides: object) -> dict[str, object]:
    result: dict[str, object] = {
        "copy_ref": "private-ref-7f0f",
        "copy_class": "HOST_SNAPSHOT",
        "storage_kind": "VPS_PROVIDER_SNAPSHOT",
        "locator_kind": "REMOTE_REFERENCE",
        "locator": "opaque-provider-snapshot-reference",
        "data_classes": ["LIVE_CASE_STORE", "SOURCE_RECEIPTS"],
        "operator_reported_state": "PRESENT",
        "operator_claim": "NONE",
    }
    result.update(overrides)
    return result


class TestCopyRegister(unittest.TestCase):
    def test_empty_register_does_not_mean_no_copies_exist(self) -> None:
        report = audit_copy_register(
            manifest_with(), as_of="2026-12-12T12:00:00Z",
        )
        self.assertEqual(report["declared_copy_count"], 0)
        self.assertEqual(report["copy_discovery"]["coverage"], "OPERATOR_DECLARATIONS_ONLY")
        self.assertFalse(report["copy_discovery"]["complete_discovery_proven"])
        self.assertEqual(len(report["copy_classes_not_declared"]), 6)
        self.assertEqual(report["actions"], {"planned_mutations": 0, "automatic_deletions": 0})

    def test_remote_claim_is_labeled_as_unverified_and_references_are_redacted(self) -> None:
        entry = remote_copy(
            operator_claim="RESTORE_TESTED",
            claim_date="2026-12-10T08:30:00Z",
            evidence_ref="private-restore-note-should-not-print",
        )
        report = audit_copy_register(manifest_with(entry), as_of="2026-12-12T12:00:00Z")
        rendered = json.dumps(report, sort_keys=True)
        for private_value in (
            entry["copy_ref"], entry["locator"], entry["evidence_ref"],
        ):
            self.assertNotIn(str(private_value), rendered)
        self.assertEqual(report["operator_reported_verification_claims"]["RESTORE_TESTED"], 1)
        self.assertEqual(report["declared_entry_checks"][0]["entry_number"], 1)
        self.assertEqual(report["declared_entry_checks"][0]["local_availability"], "REMOTE_NOT_CHECKED")
        self.assertEqual(report["declared_entry_checks"][0]["operator_reported_verification_claim"], "RESTORE_TESTED")
        self.assertEqual(report["copy_discovery"]["remote_references_checked"], 0)
        self.assertEqual(report["copy_discovery"]["independent_restore_tests_performed"], 0)
        self.assertFalse(report["copy_discovery"]["operator_verification_claims_independently_validated"])

    def test_local_file_digest_is_checked_without_emitting_path_or_hash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-copy.bin"
            content = b"opaque generated backup fixture"
            path.write_bytes(content)
            if os.name == "posix":
                path.chmod(0o600)
            digest = hashlib.sha256(content).hexdigest()
            entry = {
                "copy_ref": "local-copy-private-reference",
                "copy_class": "LIVE_RECOVERY_BUNDLE",
                "storage_kind": "LOCAL_DEVICE",
                "locator_kind": "LOCAL_FILE",
                "locator": str(path.resolve()),
                "data_classes": ["LIVE_CASE_STORE", "OWNER_AUTH_DATA"],
                "operator_reported_state": "PRESENT",
                "operator_claim": "NONE",
                "expected_sha256": digest,
            }
            report = audit_copy_register(manifest_with(entry), as_of="2026-12-12T12:00:00Z")
            rendered = json.dumps(report, sort_keys=True)
            self.assertEqual(report["local_file_checks"]["availability"]["PRESENT"], 1)
            self.assertEqual(report["local_file_checks"]["expected_digest"]["MATCH"], 1)
            self.assertEqual(report["declared_entry_checks"][0]["local_availability"], "PRESENT")
            self.assertEqual(report["declared_entry_checks"][0]["expected_digest_check"], "MATCH")
            self.assertNotIn(str(path), rendered)
            self.assertNotIn(digest, rendered)
            self.assertNotIn(str(entry["copy_ref"]), rendered)

            entry["expected_sha256"] = "0" * 64
            mismatch = audit_copy_register(manifest_with(entry), as_of="2026-12-12T12:00:00Z")
            self.assertEqual(mismatch["local_file_checks"]["expected_digest"]["MISMATCH"], 1)

    def test_expired_retention_is_a_review_state_not_a_deletion(self) -> None:
        report = audit_copy_register(
            manifest_with(remote_copy(retention_until="2026-12-11T00:00:00Z")),
            as_of="2026-12-12T12:00:00Z",
        )
        self.assertEqual(report["retention_windows"]["EXPIRY_REVIEW_DUE"], 1)
        self.assertEqual(report["actions"]["automatic_deletions"], 0)
        self.assertEqual(report["actions"]["planned_mutations"], 0)

    def test_invalid_or_secret_bearing_fields_fail_closed(self) -> None:
        duplicate_reference = remote_copy()
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest_with(duplicate_reference, duplicate_reference))

        secret_field = remote_copy(password="must-not-be-accepted")
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest_with(secret_field))

        unsupported_claim = remote_copy(operator_claim="RESTORE_TESTED")
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest_with(unsupported_claim))

    @unittest.skipUnless(sys.platform.startswith("linux"), "network mount classification is Linux-specific")
    @patch("tools.live_retention.copy_register._linux_filesystem_for", return_value="nfs4")
    def test_network_mounted_file_locator_is_rejected(self, _filesystem: object) -> None:
        with tempfile.TemporaryDirectory() as directory:
            entry = remote_copy(
                storage_kind="LOCAL_DEVICE",
                locator_kind="LOCAL_FILE",
                locator=str(Path(directory) / "private-copy.fpor"),
                operator_reported_state="PRESENT",
            )
            with self.assertRaises(CopyRegisterError):
                audit_copy_register(manifest_with(entry), as_of="2026-12-12T12:00:00Z")

    @unittest.skipUnless(os.name == "nt", "UNC paths are a Windows-only case")
    def test_windows_unc_local_file_is_rejected_before_any_file_check(self) -> None:
        entry = remote_copy(
            storage_kind="LOCAL_DEVICE",
            locator_kind="LOCAL_FILE",
            locator=r"\\server\share\private-copy.fpor",
            operator_reported_state="PRESENT",
        )
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest_with(entry), as_of="2026-12-12T12:00:00Z")

    def test_manifest_and_review_timestamps_must_be_timezone_qualified(self) -> None:
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest_with(remote_copy()), as_of="2026-12-12T12:00:00")
        manifest = manifest_with(remote_copy())
        manifest["assessed_at"] = "2026-12-12T00:00:00"
        with self.assertRaises(CopyRegisterError):
            audit_copy_register(manifest)


if __name__ == "__main__":
    unittest.main()
