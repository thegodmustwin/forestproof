from __future__ import annotations

from dataclasses import replace
import sqlite3
from datetime import datetime, timezone

import pytest

from services.worker.source_policy import (
    PolicyConflict,
    PolicyDenied,
    PolicyError,
    SourcePolicy,
    SourcePolicyRegistry,
)
from services.worker.area_geometry import canonical_area_geometry


NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
AREA_HASH = "a" * 64
EVIDENCE_HASH = "b" * 64
AREA_GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]],
}
_, AREA_GEOMETRY_SHA256 = canonical_area_geometry(AREA_GEOMETRY)


def evidence(path: str) -> dict[str, str]:
    return {
        "uri": f"https://example.invalid/{path}",
        "sha256": EVIDENCE_HASH,
        "reviewed_at": "2026-12-10T12:00:00Z",
        "reviewed_by": "reviewer",
    }


def policy_mapping(**overrides) -> dict:
    value = {
        "schema_version": 1,
        "policy_id": "fixture-policy-geta",
        "revision": 1,
        "status": "APPROVED",
        "source_id": "fixture-source",
        "product_id": "fixture-product-v1",
        "area_id": "fixture-area-v1",
        "area_sha256": AREA_HASH,
        "access_mode": "PUBLIC",
        "terms_evidence": evidence("terms"),
        "coverage_evidence": evidence("coverage"),
        "access_evidence": evidence("access"),
        "cost_evidence": evidence("cost"),
        "quota_evidence": evidence("quota"),
        "attribution": "Synthetic local fixture; no provider data.",
        "retain_source_bytes": "DENY",
        "retain_normalized_records": "ALLOW",
        "retain_receipt_metadata": "ALLOW",
        "publish_record_level": "DENY",
        "publish_aggregates": "DENY",
        "retention_days": 30,
        "max_requests_per_cycle": 4,
        "max_transfer_bytes_per_cycle": 1_000_000,
        "max_storage_bytes": 10_000_000,
        "max_vendor_cost_minor": 0,
        "currency": "USD",
        "valid_from": "2026-12-10T00:00:00Z",
        "expires_at": "2027-01-01T00:00:00Z",
        "approved_by": "owner",
        "approved_at": "2026-12-10T13:00:00Z",
    }
    value.update(overrides)
    return value


def policy_mapping_v2(**overrides) -> dict:
    value = policy_mapping()
    value.update({
        "schema_version": 2,
        "area_sha256": AREA_GEOMETRY_SHA256,
        "area_geometry": AREA_GEOMETRY,
    })
    value.update(overrides)
    return value


def authorize(registry: SourcePolicyRegistry, **overrides):
    args = {
        "policy_id": "fixture-policy-geta",
        "revision": 1,
        "source_id": "fixture-source",
        "product_id": "fixture-product-v1",
        "area_id": "fixture-area-v1",
        "area_sha256": AREA_HASH,
        "now": NOW,
    }
    args.update(overrides)
    return registry.authorize(**args)


def test_approved_policy_is_exact_scope_and_time_bounded(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "private" / "policy.sqlite3")
    policy = SourcePolicy.from_mapping(policy_mapping())
    assert registry.record(policy, recorded_at=NOW) == "inserted"

    snapshot = authorize(registry)
    assert snapshot.policy.policy_id == "fixture-policy-geta"
    assert snapshot.policy.revision == 1
    assert snapshot.sha256 == policy.fingerprint()
    assert snapshot.policy.max_vendor_cost_minor == 0
    assert snapshot.policy.retain_source_bytes == "DENY"


def test_v2_policy_pins_valid_wgs84_area_geometry_and_digest(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "private" / "policy.sqlite3")
    policy = SourcePolicy.from_mapping(policy_mapping_v2())
    assert policy.schema_version == 2
    assert policy.area_geometry == AREA_GEOMETRY
    policy.area_geometry["coordinates"][0][0][0] = 0
    assert policy.area_geometry == AREA_GEOMETRY
    registry.record(policy, recorded_at=NOW)
    assert registry.get(policy.policy_id).policy.area_geometry == AREA_GEOMETRY

    tampered = policy_mapping_v2()
    tampered["area_geometry"] = {
        "type": "Polygon",
        "coordinates": [[[-1, -1], [0.9, -1], [1, 1], [-1, 1], [-1, -1]]],
    }
    with pytest.raises(PolicyError, match="area_sha256"):
        SourcePolicy.from_mapping(tampered)


def test_v2_policy_rejects_invalid_polygon_topology():
    bow_tie = {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 1], [0, 1], [1, 0], [0, 0]]],
    }
    with pytest.raises(PolicyError, match="area_geometry"):
        SourcePolicy.from_mapping(policy_mapping_v2(area_geometry=bow_tie))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("source_id", "another-source"),
        ("product_id", "another-product"),
        ("area_id", "another-area"),
        ("area_sha256", "c" * 64),
    ],
)
def test_policy_rejects_every_scope_mismatch(tmp_path, field, value):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    registry.record(SourcePolicy.from_mapping(policy_mapping()), recorded_at=NOW)
    with pytest.raises(PolicyDenied):
        authorize(registry, **{field: value})


def test_policy_rejects_before_start_and_at_expiry(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    registry.record(SourcePolicy.from_mapping(policy_mapping()), recorded_at=NOW)

    with pytest.raises(PolicyDenied, match="validity window"):
        authorize(registry, now=datetime(2026, 12, 9, tzinfo=timezone.utc))
    with pytest.raises(PolicyDenied, match="validity window"):
        authorize(registry, now=datetime(2027, 1, 1, tzinfo=timezone.utc))
    with pytest.raises(PolicyDenied, match="timezone"):
        authorize(registry, now=datetime(2026, 12, 11))


@pytest.mark.parametrize(
    "status",
    ["PROPOSED", "SUSPENDED", "WITHDRAWN"],
)
def test_non_approved_policy_never_authorizes(tmp_path, status):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    registry.record(SourcePolicy.from_mapping(policy_mapping(status=status)), recorded_at=NOW)
    with pytest.raises(PolicyDenied, match="not approved"):
        authorize(registry)


def test_new_proposed_revision_suspends_old_approval_without_mutating_history(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    first = SourcePolicy.from_mapping(policy_mapping())
    registry.record(first, recorded_at=NOW)

    second_values = policy_mapping(revision=2, status="PROPOSED")
    second = SourcePolicy.from_mapping(second_values)
    assert registry.record(second, recorded_at=NOW) == "inserted"
    with pytest.raises(PolicyDenied, match="superseded"):
        authorize(registry)
    assert registry.get("fixture-policy-geta", 1).policy.status == "APPROVED"
    assert registry.get("fixture-policy-geta").policy.status == "PROPOSED"


def test_registry_revalidates_dataclass_instances_before_recording(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    invalid = replace(SourcePolicy.from_mapping(policy_mapping()), max_storage_bytes=0)
    with pytest.raises(PolicyError, match="APPROVED policy"):
        registry.record(invalid, recorded_at=NOW)


def test_policy_revisions_are_ordered_and_same_revision_is_immutable(tmp_path):
    registry = SourcePolicyRegistry(tmp_path / "policy.sqlite3")
    policy = SourcePolicy.from_mapping(policy_mapping())
    assert registry.record(policy, recorded_at=NOW) == "inserted"
    assert registry.record(policy, recorded_at=NOW) == "unchanged"

    changed = SourcePolicy.from_mapping(policy_mapping(attribution="Changed credit"))
    with pytest.raises(PolicyConflict):
        registry.record(changed, recorded_at=NOW)

    skipped = SourcePolicy.from_mapping(policy_mapping(revision=3, status="PROPOSED"))
    with pytest.raises(PolicyError, match="in order"):
        registry.record(skipped, recorded_at=NOW)


def test_registry_append_only_triggers_reject_updates_and_deletes(tmp_path):
    path = tmp_path / "policy.sqlite3"
    registry = SourcePolicyRegistry(path)
    registry.record(SourcePolicy.from_mapping(policy_mapping()), recorded_at=NOW)
    with sqlite3.connect(path) as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("UPDATE policy_revisions SET payload_json = '{}' WHERE revision = 1")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM policy_revisions WHERE revision = 1")


def test_policy_digest_detects_database_tampering(tmp_path):
    path = tmp_path / "policy.sqlite3"
    registry = SourcePolicyRegistry(path)
    registry.record(SourcePolicy.from_mapping(policy_mapping()), recorded_at=NOW)
    with sqlite3.connect(path) as db:
        db.execute("DROP TRIGGER policy_revisions_no_update")
        db.execute("UPDATE policy_revisions SET payload_json = '{}' WHERE revision = 1")
    with pytest.raises(PolicyError, match="integrity"):
        registry.get("fixture-policy-geta", 1)


def test_approved_policy_requires_reviewed_rights_cost_and_bounded_budgets():
    for evidence_field in (
        "terms_evidence", "coverage_evidence", "access_evidence",
        "cost_evidence", "quota_evidence",
    ):
        with pytest.raises(PolicyError, match="APPROVED policy"):
            SourcePolicy.from_mapping(policy_mapping(**{evidence_field: None}))

    unknown_right = policy_mapping(publish_aggregates="UNKNOWN")
    with pytest.raises(PolicyError, match="resolve every"):
        SourcePolicy.from_mapping(unknown_right)

    unknown_access = policy_mapping(access_mode="UNKNOWN")
    with pytest.raises(PolicyError, match="access mode"):
        SourcePolicy.from_mapping(unknown_access)

    unknown_cost = policy_mapping(max_vendor_cost_minor=None, currency=None)
    with pytest.raises(PolicyError, match="APPROVED policy"):
        SourcePolicy.from_mapping(unknown_cost)


def test_approved_policy_requires_explicit_retention_and_receipt_permission():
    no_retention_period = policy_mapping(retention_days=None)
    with pytest.raises(PolicyError, match="retention period"):
        SourcePolicy.from_mapping(no_retention_period)
    metadata_only = policy_mapping(
        retention_days=None, retain_source_bytes="DENY", retain_normalized_records="DENY",
    )
    with pytest.raises(PolicyError, match="retention period"):
        SourcePolicy.from_mapping(metadata_only)

    no_receipt_permission = policy_mapping(retain_receipt_metadata="DENY")
    with pytest.raises(PolicyError, match="receipt metadata"):
        SourcePolicy.from_mapping(no_receipt_permission)


def test_invalid_evidence_uri_hash_and_approval_order_are_rejected():
    bad_uri = policy_mapping(terms_evidence=evidence("terms?token=unsafe"))
    with pytest.raises(PolicyError, match="HTTPS"):
        SourcePolicy.from_mapping(bad_uri)

    bad_hash = evidence("terms")
    bad_hash["sha256"] = "not-a-digest"
    with pytest.raises(PolicyError, match="SHA-256"):
        SourcePolicy.from_mapping(policy_mapping(terms_evidence=bad_hash))

    after_approval = evidence("coverage")
    after_approval["reviewed_at"] = "2026-12-11T14:00:00Z"
    with pytest.raises(PolicyError, match="no later"):
        SourcePolicy.from_mapping(policy_mapping(coverage_evidence=after_approval))


def test_policy_json_rejects_duplicate_unknown_and_secret_fields():
    with pytest.raises(PolicyError, match="duplicate"):
        SourcePolicy.from_json(b'{"schema_version":1,"schema_version":1}')

    unknown = policy_mapping(unreviewed_flag=True)
    with pytest.raises(PolicyError, match="schema"):
        SourcePolicy.from_mapping(unknown)

    secret = policy_mapping(api_key="must never be stored")
    with pytest.raises(PolicyError, match="Secret-like"):
        SourcePolicy.from_mapping(secret)


def test_registry_must_be_file_backed_and_separate_from_demo_and_queue(tmp_path):
    with pytest.raises(ValueError, match="file-backed"):
        SourcePolicyRegistry(":memory:")

    shared = tmp_path / "shared.sqlite3"
    with pytest.raises(ValueError, match="separate"):
        SourcePolicyRegistry(shared, demo_database=shared)
    with pytest.raises(ValueError, match="separate"):
        SourcePolicyRegistry(shared, queue_database=shared)


def test_malformed_json_types_fail_closed():
    bad_revision = policy_mapping(revision=True)
    with pytest.raises(PolicyError, match="revision"):
        SourcePolicy.from_mapping(bad_revision)

    bad_right = policy_mapping(retain_source_bytes=[])
    with pytest.raises(PolicyError, match="UNKNOWN"):
        SourcePolicy.from_mapping(bad_right)
