"""Review operator-declared backup copies without claiming complete discovery.

The private manifest may contain local paths and opaque storage references. The
report intentionally contains redacted entry checks and aggregate counts. Local-file checks are
read-only; remote references are never contacted; no copy is deleted or changed.
"""
from __future__ import annotations

import argparse
import ctypes
from collections import Counter
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys


MAX_REGISTER_BYTES = 1024 * 1024
MAX_COPY_ENTRIES = 500
MAX_LOCAL_HASH_BYTES = 2 * 1024 * 1024 * 1024
_COPY_CLASSES = (
    "LIVE_RECOVERY_BUNDLE",
    "HOST_SNAPSHOT",
    "DOSSIER_EXPORT",
    "ENVIRONMENTAL_MEMORY_ARCHIVE",
    "PUBLIC_PROJECTION",
    "OTHER_OFFHOST_COPY",
)
_STORAGE_KINDS = (
    "LOCAL_DEVICE",
    "VPS_FILESYSTEM",
    "VPS_PROVIDER_SNAPSHOT",
    "CLOUD_OBJECT_STORAGE",
    "PASSWORD_MANAGER",
    "EXTERNAL_SERVICE",
    "PUBLIC_HOST",
    "UNKNOWN",
)
_DATA_CLASSES = (
    "LIVE_CASE_STORE",
    "OWNER_AUTH_DATA",
    "INGESTION_QUEUE",
    "SOURCE_RECEIPTS",
    "SOURCE_PAYLOADS",
    "EVIDENCE_ASSETS",
    "ENVIRONMENTAL_MEMORY",
    "DOSSIER_EXPORTS",
    "PUBLIC_PROJECTION",
    "RUNTIME_CONFIGURATION",
)
_OPERATOR_CLAIMS = (
    "NONE",
    "PRESENCE_CHECKED",
    "INTEGRITY_CHECKED",
    "RESTORE_TESTED",
    "PROVIDER_CONFIRMED",
)
_REPORTED_STATES = ("PRESENT", "MISSING", "EXPIRED", "UNKNOWN")
_LOCAL_AVAILABILITY = ("PRESENT", "MISSING", "UNSAFE_OR_UNREADABLE", "REMOTE_NOT_CHECKED")
_LOCAL_INTEGRITY = ("NOT_REQUESTED", "MATCH", "MISMATCH", "SKIPPED_SIZE_LIMIT", "NOT_CHECKED")
_HEX_DIGEST = re.compile(r"^[0-9a-fA-F]{64}$")
_COPY_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_LINUX_REMOTE_FILESYSTEMS = {
    "9p", "autofs", "ceph", "cifs", "davfs", "fuse", "glusterfs",
    "nfs", "nfs4", "smb3", "sshfs",
}
_MANIFEST_KEYS = {"schema_version", "assessed_at", "copies"}
_COPY_REQUIRED = {
    "copy_ref", "copy_class", "storage_kind", "locator_kind", "locator",
    "data_classes", "operator_reported_state", "operator_claim",
}
_COPY_OPTIONAL = {"claim_date", "evidence_ref", "retention_until", "expected_sha256"}


class CopyRegisterError(ValueError):
    """A safe, non-sensitive copy-register validation or read error."""


def _has_link_or_reparse_component(path: Path) -> bool:
    for component in (path, *path.parents):
        try:
            metadata = component.stat(follow_symlinks=False)
        except FileNotFoundError:
            continue
        except OSError:
            return True
        if stat.S_ISLNK(metadata.st_mode) or getattr(metadata, "st_reparse_tag", 0):
            return True
    return False


def _linux_filesystem_for(path: Path) -> str | None:
    try:
        lines = Path("/proc/self/mountinfo").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    target = os.path.abspath(path)
    selected_mount = ""
    selected_type: str | None = None
    for line in lines:
        left, separator, right = line.partition(" - ")
        if not separator:
            continue
        fields = left.split()
        filesystem = right.split()
        if len(fields) < 5 or not filesystem:
            continue
        mountpoint = re.sub(
            r"\\([0-7]{3})",
            lambda match: chr(int(match.group(1), 8)),
            fields[4],
        )
        if target == mountpoint or target.startswith(mountpoint.rstrip("/") + "/"):
            if len(mountpoint) > len(selected_mount):
                selected_mount = mountpoint
                selected_type = filesystem[0]
    return selected_type


def _uses_supported_local_filesystem(path: Path) -> bool:
    if os.name == "nt":
        drive = path.drive
        if not drive or drive.startswith("\\\\") or not re.fullmatch(r"[A-Za-z]:", drive):
            return False
        try:
            drive_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW(f"{drive}\\")
        except (AttributeError, OSError):
            return False
        return drive_type in {2, 3}  # removable or fixed local disk
    if sys.platform.startswith("linux"):
        filesystem = _linux_filesystem_for(path)
        if filesystem is None:
            return False
        return filesystem.lower() not in _LINUX_REMOTE_FILESYSTEMS and not filesystem.lower().startswith("fuse.")
    return False


def _instant(value: object, label: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise CopyRegisterError(f"{label} must be a timezone-qualified ISO 8601 timestamp.") from None
    else:
        raise CopyRegisterError(f"{label} must be a timezone-qualified ISO 8601 timestamp.")
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise CopyRegisterError(f"{label} must be a timezone-qualified ISO 8601 timestamp.")
    return parsed.astimezone(timezone.utc)


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise CopyRegisterError("The private copy register contains a duplicate JSON key.")
        result[key] = value
    return result


def _read_private_manifest(path: Path) -> dict[str, object]:
    absolute = Path(os.path.abspath(path))
    if not _uses_supported_local_filesystem(absolute) or _has_link_or_reparse_component(absolute):
        raise CopyRegisterError("The private copy-register path must stay on a supported local filesystem.")
    try:
        metadata = absolute.stat(follow_symlinks=False)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise CopyRegisterError("The copy register must be a regular single-link file.")
        if metadata.st_size <= 0 or metadata.st_size > MAX_REGISTER_BYTES:
            raise CopyRegisterError("The copy register is empty or exceeds its supported size.")
        if os.name == "posix" and (
            metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o600
            or absolute.parent.stat(follow_symlinks=False).st_uid != os.geteuid()
            or stat.S_IMODE(absolute.parent.stat(follow_symlinks=False).st_mode) != 0o700
        ):
            raise CopyRegisterError("The copy register and its directory must be private to the operator account.")
        descriptor = os.open(absolute, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            opened = os.fstat(descriptor)
            if (
                not stat.S_ISREG(opened.st_mode)
                or opened.st_dev != metadata.st_dev
                or opened.st_ino != metadata.st_ino
                or opened.st_nlink != 1
            ):
                raise CopyRegisterError("The copy register changed while it was opened.")
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                raw = stream.read(MAX_REGISTER_BYTES + 1)
            after = os.fstat(descriptor)
            if (after.st_size != opened.st_size or after.st_mtime_ns != opened.st_mtime_ns):
                raise CopyRegisterError("The copy register changed while it was read.")
        finally:
            os.close(descriptor)
    except FileNotFoundError:
        raise CopyRegisterError("The private copy register could not be read.") from None
    except OSError:
        raise CopyRegisterError("The private copy register could not be read safely.") from None
    if len(raw) != metadata.st_size or len(raw) > MAX_REGISTER_BYTES:
        raise CopyRegisterError("The copy register changed or exceeds its supported size.")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except (UnicodeError, json.JSONDecodeError):
        raise CopyRegisterError("The copy register is not valid UTF-8 JSON.") from None
    if not isinstance(value, dict):
        raise CopyRegisterError("The copy register must contain a JSON object.")
    return value


def _required_text(value: object, label: str, *, maximum: int = 256) -> str:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > maximum
        or any(ord(char) < 32 for char in value)
    ):
        raise CopyRegisterError(f"{label} is missing or invalid.")
    return value.strip()


def _validate_manifest(manifest: object) -> tuple[datetime, list[dict[str, object]]]:
    if not isinstance(manifest, dict) or set(manifest) != _MANIFEST_KEYS:
        raise CopyRegisterError("The manifest must contain only schema_version, assessed_at, and copies.")
    version = manifest.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool) or version != 1:
        raise CopyRegisterError("The copy-register schema version is unsupported.")
    assessed_at = _instant(manifest.get("assessed_at"), "assessed_at")
    entries = manifest.get("copies")
    if not isinstance(entries, list) or len(entries) > MAX_COPY_ENTRIES:
        raise CopyRegisterError(f"copies must be a list of no more than {MAX_COPY_ENTRIES} entries.")

    references: set[str] = set()
    validated: list[dict[str, object]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise CopyRegisterError("Each copy declaration must be a JSON object.")
        keys = set(entry)
        if not _COPY_REQUIRED.issubset(keys) or keys - _COPY_REQUIRED - _COPY_OPTIONAL:
            raise CopyRegisterError("A copy declaration has missing or unsupported fields.")
        copy_ref = _required_text(entry["copy_ref"], "copy_ref", maximum=128)
        if not _COPY_REF.fullmatch(copy_ref) or copy_ref in references:
            raise CopyRegisterError("Copy references must be unique opaque labels without path separators.")
        references.add(copy_ref)
        copy_class = _required_text(entry["copy_class"], "copy_class", maximum=64)
        storage_kind = _required_text(entry["storage_kind"], "storage_kind", maximum=64)
        locator_kind = _required_text(entry["locator_kind"], "locator_kind", maximum=32)
        locator = _required_text(entry["locator"], "locator", maximum=2048)
        if copy_class not in _COPY_CLASSES or storage_kind not in _STORAGE_KINDS:
            raise CopyRegisterError("A copy declaration uses an unsupported class or storage kind.")
        if locator_kind not in {"LOCAL_FILE", "REMOTE_REFERENCE"}:
            raise CopyRegisterError("locator_kind must be LOCAL_FILE or REMOTE_REFERENCE.")
        if locator_kind == "LOCAL_FILE" and storage_kind not in {"LOCAL_DEVICE", "VPS_FILESYSTEM"}:
            raise CopyRegisterError("A local file must use a local device or VPS filesystem storage kind.")
        local_path = Path(locator)
        if locator_kind == "LOCAL_FILE" and (
            not local_path.is_absolute() or not _uses_supported_local_filesystem(local_path)
        ):
            raise CopyRegisterError("A local file locator must be an absolute path on a supported local filesystem.")

        data_classes = entry["data_classes"]
        if (
            not isinstance(data_classes, list)
            or not data_classes
            or len(data_classes) > len(_DATA_CLASSES)
            or any(not isinstance(item, str) or item not in _DATA_CLASSES for item in data_classes)
            or len(set(data_classes)) != len(data_classes)
        ):
            raise CopyRegisterError("data_classes must be a non-empty list of unique supported data classes.")

        reported_state = _required_text(entry["operator_reported_state"], "operator_reported_state", maximum=32)
        claim = _required_text(entry["operator_claim"], "operator_claim", maximum=32)
        if reported_state not in _REPORTED_STATES or claim not in _OPERATOR_CLAIMS:
            raise CopyRegisterError("A copy declaration uses an unsupported reported state or verification claim.")

        claim_date_value = entry.get("claim_date")
        evidence_ref_value = entry.get("evidence_ref")
        if claim == "NONE":
            if claim_date_value is not None or evidence_ref_value is not None:
                raise CopyRegisterError("A NONE claim cannot include a claim date or evidence reference.")
            claim_date = None
            evidence_ref = None
        else:
            claim_date = _instant(claim_date_value, "claim_date")
            evidence_ref = _required_text(evidence_ref_value, "evidence_ref", maximum=2048)

        retention_until_value = entry.get("retention_until")
        retention_until = (
            _instant(retention_until_value, "retention_until")
            if retention_until_value is not None else None
        )
        expected_sha_value = entry.get("expected_sha256")
        if expected_sha_value is not None:
            if locator_kind != "LOCAL_FILE" or not isinstance(expected_sha_value, str) or not _HEX_DIGEST.fullmatch(expected_sha_value):
                raise CopyRegisterError("expected_sha256 must be a 64-character hex digest for a local file.")
            expected_sha = expected_sha_value.lower()
        else:
            expected_sha = None

        validated.append({
            "copy_ref": copy_ref,
            "copy_class": copy_class,
            "storage_kind": storage_kind,
            "locator_kind": locator_kind,
            "locator": locator,
            "data_classes": data_classes,
            "operator_reported_state": reported_state,
            "operator_claim": claim,
            "claim_date": claim_date,
            "evidence_ref": evidence_ref,
            "retention_until": retention_until,
            "expected_sha256": expected_sha,
        })
    return assessed_at, validated


def _check_local_file(locator: str, expected_sha256: str | None) -> tuple[str, str]:
    """Check only a declared local regular file; never return its path or digest."""
    absolute = Path(os.path.abspath(locator))
    if not _uses_supported_local_filesystem(absolute) or _has_link_or_reparse_component(absolute):
        return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"
    try:
        metadata = absolute.stat(follow_symlinks=False)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"
        if os.name == "posix" and (
            metadata.st_uid != os.geteuid()
            or stat.S_IMODE(metadata.st_mode) != 0o600
            or absolute.parent.stat(follow_symlinks=False).st_uid != os.geteuid()
            or stat.S_IMODE(absolute.parent.stat(follow_symlinks=False).st_mode) != 0o700
        ):
            return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"
        if expected_sha256 is None:
            return "PRESENT", "NOT_REQUESTED"
        if metadata.st_size > MAX_LOCAL_HASH_BYTES:
            return "PRESENT", "SKIPPED_SIZE_LIMIT"

        descriptor = os.open(absolute, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        try:
            opened = os.fstat(descriptor)
            if (
                not stat.S_ISREG(opened.st_mode)
                or opened.st_dev != metadata.st_dev
                or opened.st_ino != metadata.st_ino
                or opened.st_nlink != 1
            ):
                return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"
            digest = hashlib.sha256()
            total_bytes = 0
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                while chunk := stream.read(1024 * 1024):
                    total_bytes += len(chunk)
                    if total_bytes > MAX_LOCAL_HASH_BYTES:
                        return "PRESENT", "SKIPPED_SIZE_LIMIT"
                    digest.update(chunk)
            after = os.fstat(descriptor)
            if (
                after.st_size != opened.st_size
                or after.st_mtime_ns != opened.st_mtime_ns
                or after.st_dev != opened.st_dev
                or after.st_ino != opened.st_ino
            ):
                return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"
        finally:
            os.close(descriptor)
        return "PRESENT", "MATCH" if hmac.compare_digest(digest.hexdigest(), expected_sha256) else "MISMATCH"
    except FileNotFoundError:
        return "MISSING", "NOT_CHECKED"
    except OSError:
        return "UNSAFE_OR_UNREADABLE", "NOT_CHECKED"


def audit_copy_register(manifest: object, *, as_of: str | datetime | None = None) -> dict[str, object]:
    """Return aggregate and redacted per-entry findings from a private declaration."""
    assessed_at, copies = _validate_manifest(manifest)
    now = datetime.now(timezone.utc) if as_of is None else _instant(as_of, "as_of")
    classes = Counter({item: 0 for item in _COPY_CLASSES})
    storage = Counter({item: 0 for item in _STORAGE_KINDS})
    data_classes = Counter({item: 0 for item in _DATA_CLASSES})
    reported_states = Counter({item: 0 for item in _REPORTED_STATES})
    claims = Counter({item: 0 for item in _OPERATOR_CLAIMS})
    availability = Counter({item: 0 for item in _LOCAL_AVAILABILITY})
    integrity = Counter({item: 0 for item in _LOCAL_INTEGRITY})
    retention_states = Counter({"NO_EXPIRY_RECORDED": 0, "WITHIN_RECORDED_WINDOW": 0, "EXPIRY_REVIEW_DUE": 0})
    contradictory_local_state = 0
    expired_copy_still_present = 0
    remote_not_checked = 0
    entry_checks: list[dict[str, object]] = []

    for entry_number, copy in enumerate(copies, start=1):
        copy_class = str(copy["copy_class"])
        storage_kind = str(copy["storage_kind"])
        locator_kind = str(copy["locator_kind"])
        reported_state = str(copy["operator_reported_state"])
        classes[copy_class] += 1
        storage[storage_kind] += 1
        reported_states[reported_state] += 1
        claims[str(copy["operator_claim"])] += 1
        for data_class in copy["data_classes"]:
            data_classes[str(data_class)] += 1

        if locator_kind == "LOCAL_FILE":
            presence, hash_state = _check_local_file(str(copy["locator"]), copy["expected_sha256"])
        else:
            presence, hash_state = "REMOTE_NOT_CHECKED", "NOT_CHECKED"
            remote_not_checked += 1
        availability[presence] += 1
        integrity[hash_state] += 1
        if presence == "MISSING" and reported_state == "PRESENT":
            contradictory_local_state += 1
        if presence == "PRESENT" and reported_state == "MISSING":
            contradictory_local_state += 1

        retention_until = copy["retention_until"]
        if retention_until is None:
            retention_state = "NO_EXPIRY_RECORDED"
        elif now >= retention_until:
            retention_state = "EXPIRY_REVIEW_DUE"
            if presence == "PRESENT":
                expired_copy_still_present += 1
        else:
            retention_state = "WITHIN_RECORDED_WINDOW"
        retention_states[retention_state] += 1
        entry_checks.append({
            "entry_number": entry_number,
            "copy_class": copy_class,
            "storage_kind": storage_kind,
            "operator_reported_presence": reported_state,
            "operator_reported_verification_claim": str(copy["operator_claim"]),
            "local_availability": presence,
            "expected_digest_check": hash_state,
            "retention_window": retention_state,
        })

    absent_classes = [item for item in _COPY_CLASSES if classes[item] == 0]
    return {
        "report_schema_version": 1,
        "mode": "READ_ONLY_DECLARATION_AUDIT",
        "as_of": now.isoformat().replace("+00:00", "Z"),
        "manifest_assessed_at": assessed_at.isoformat().replace("+00:00", "Z"),
        "declared_copy_count": len(copies),
        "declared_entry_checks": entry_checks,
        "copies_by_class": dict(sorted(classes.items())),
        "copies_by_storage_kind": dict(sorted(storage.items())),
        "copy_classes_not_declared": absent_classes,
        "data_classes_by_declared_copy": dict(sorted(data_classes.items())),
        "operator_reported_presence": dict(sorted(reported_states.items())),
        "operator_reported_verification_claims": dict(sorted(claims.items())),
        "local_file_checks": {
            "availability": dict(sorted(availability.items())),
            "expected_digest": dict(sorted(integrity.items())),
            "operator_state_disagreements": contradictory_local_state,
            "expired_local_copies_still_present": expired_copy_still_present,
        },
        "retention_windows": dict(sorted(retention_states.items())),
        "copy_discovery": {
            "coverage": "OPERATOR_DECLARATIONS_ONLY",
            "complete_discovery_proven": False,
            "remote_references_checked": 0,
            "remote_references_declared": remote_not_checked,
            "independent_restore_tests_performed": 0,
            "operator_verification_claims_independently_validated": False,
        },
        "actions": {"planned_mutations": 0, "automatic_deletions": 0},
        "sensitive_references_emitted": False,
        "scope_note": (
            "This report summarizes only copies listed in the private manifest. Local-file checks establish presence "
            "or a match to an operator-supplied digest; they do not prove decryptability or restore. Remote references "
            "and operator-reported checks are not independently verified. Unlisted copies may exist."
        ),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit a private copy register without contacting remote services or changing files."
    )
    parser.add_argument("--manifest", required=True, type=Path, help="private operator-maintained JSON register")
    parser.add_argument("--as-of", help="review time as a timezone-qualified ISO 8601 timestamp")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        manifest = _read_private_manifest(args.manifest)
        report = audit_copy_register(manifest, as_of=args.as_of)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    except (CopyRegisterError, OSError, TypeError, ValueError):
        print("Copy-register review did not complete; no files or records were changed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
