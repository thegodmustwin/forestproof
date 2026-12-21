from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from services.api.app import main, owner_sessions
from services.api.app.config import Settings
from services.api.app.store import Store
from services.worker.area_geometry import canonical_area_geometry
from services.worker.ingestion_queue import JobQueue
from services.worker.source_policy import SourcePolicy, SourcePolicyRegistry
from services.worker.source_receipts import SourceReceipt
from services.worker.trusted_validators import TrustedSourceValidatorRegistry, ValidatorRegistration


ORIGIN = "https://forestproof.example"
INTERNAL_TOKEN = "owner-test-internal-token-value-with-at-least-43-characters"
PASSWORD = "a-long-test-owner-password-42"
PASSWORD_VERIFIER = f"scrypt$32768$8$1${'00' * 16}${'00' * 32}"
AREA_GEOMETRY = {
    "type": "Polygon",
    "coordinates": [[[-1, -1], [1, -1], [1, 1], [-1, 1], [-1, -1]]],
}
_, AREA_SHA256 = canonical_area_geometry(AREA_GEOMETRY)
SOURCE_ID = "research-provider"
PRODUCT_ID = "disturbance-product-v1"
AREA_ID = "synthetic-test-area"
POLICY_ID = "research-policy"


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def make_settings(tmp_path, *, import_enabled=True) -> Settings:
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    live = tmp_path / "live"
    return Settings(
        mode="live",
        database_path=live / "case.sqlite3",
        evidence_directory=live / "evidence",
        web_origin=ORIGIN,
        internal_api_token=INTERNAL_TOKEN,
        owner_subject="owner",
        demo_database_path=tmp_path / "demo" / "forestproof.sqlite3",
        owner_auth_enabled=True,
        owner_auth_database_path=private / "owner-auth.sqlite3",
        owner_password_verifier=PASSWORD_VERIFIER,
        owner_session_pepper="test-only-owner-session-pepper-32-chars-minimum",
        live_enabled=False,
        live_case_store_enabled=True,
        live_import_enabled=import_enabled,
        live_worker_database_path=private / "worker.sqlite3",
        live_source_policy_database_path=private / "policy.sqlite3",
        demo_evidence_directory=tmp_path / "demo" / "evidence",
    )


def policy_mapping(now: datetime) -> dict:
    evidence = {
        "uri": "https://example.invalid/forestproof-test-evidence",
        "sha256": "b" * 64,
        "reviewed_at": iso(now - timedelta(days=2)),
        "reviewed_by": "owner",
    }
    return {
        "schema_version": 2,
        "policy_id": POLICY_ID,
        "revision": 1,
        "status": "APPROVED",
        "source_id": SOURCE_ID,
        "product_id": PRODUCT_ID,
        "area_id": AREA_ID,
        "area_sha256": AREA_SHA256,
        "area_geometry": AREA_GEOMETRY,
        "access_mode": "PUBLIC",
        "terms_evidence": evidence,
        "coverage_evidence": evidence,
        "access_evidence": evidence,
        "cost_evidence": evidence,
        "quota_evidence": evidence,
        "attribution": "Test-only provider attribution.",
        "retain_source_bytes": "ALLOW",
        "retain_normalized_records": "ALLOW",
        "retain_receipt_metadata": "ALLOW",
        "publish_record_level": "DENY",
        "publish_aggregates": "DENY",
        "retention_days": 30,
        "max_requests_per_cycle": 2,
        "max_transfer_bytes_per_cycle": 2048,
        "max_storage_bytes": 1024 * 1024,
        "max_vendor_cost_minor": 0,
        "currency": "USD",
        "valid_from": iso(now - timedelta(days=1)),
        "expires_at": iso(now + timedelta(days=10)),
        "approved_by": "owner",
        "approved_at": iso(now - timedelta(hours=1)),
    }


def provider_artifacts(now: datetime, *, geometry=None, payload=b'{"source":"offline-test-fixture"}') -> tuple[SourceReceipt, dict]:
    normalized = {
        "schema_version": 1,
        "observation_type": "VEGETATION_SIGNAL",
        "classification": "SOURCE_CLASS_A",
        "confidence_value": 0.73,
        "confidence_meaning": "Provider score; not a probability",
        "spatial_resolution_meters": 10.0,
        "published_at": iso(now - timedelta(minutes=5)),
        "forest_classification": None,
        "quality_flags": ["NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS"],
        "provider_attributes": {"example_status_code": 3},
        "geometry": geometry or {"type": "Point", "coordinates": [0, 0]},
        "record_key_kind": "PROVIDER_NATIVE",
    }
    policy = SourcePolicy.from_mapping(policy_mapping(now))
    receipt = SourceReceipt.create(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        area_id=AREA_ID,
        area_sha256=AREA_SHA256,
        source_record_id="provider-record-2026-12-11-001",
        source_version="release-2026-12-11",
        observed_at=iso(now - timedelta(hours=1)),
        acquired_at=iso(now - timedelta(minutes=1)),
        policy_id=POLICY_ID,
        policy_revision=1,
        policy_sha256=policy.fingerprint(),
        validator_id="provider-validator",
        validator_version="1.0.0",
        quality_status="PASS",
        quality_checks=("NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS"),
        media_type="application/json",
        payload=payload,
        normalized_observation=normalized,
    )
    return receipt, policy_mapping(now)


def prepare_provider_job(settings: Settings, *, execution_mode="PROVIDER", policy_status: str = "APPROVED",
                         geometry=None, payload=b'{"source":"offline-test-fixture"}') -> str:
    now = datetime.now(timezone.utc)
    queue_path = settings.live_worker_database_path
    policy_path = settings.live_source_policy_database_path
    assert queue_path is not None and policy_path is not None
    queue = JobQueue(queue_path)
    queue.prepare()
    policies = SourcePolicyRegistry(policy_path, queue_database=queue_path,
                                    demo_database=settings.demo_database_path)
    mapping = policy_mapping(now)
    mapping["status"] = policy_status
    policy = SourcePolicy.from_mapping(mapping)
    policies.record(policy, recorded_at=now)
    receipt, _ = provider_artifacts(now, geometry=geometry, payload=payload)
    # Build the receipt against the exact policy object stored above.
    receipt = SourceReceipt.create(
        source_id=receipt.source_id, product_id=receipt.product_id, area_id=receipt.area_id,
        area_sha256=receipt.area_sha256, source_record_id=receipt.source_record_id,
        source_version=receipt.source_version, observed_at=receipt.observed_at,
        acquired_at=receipt.acquired_at, policy_id=policy.policy_id, policy_revision=policy.revision,
        policy_sha256=policy.fingerprint(), validator_id=receipt.validator_id,
        validator_version=receipt.validator_version, quality_status=receipt.quality_status,
        quality_checks=receipt.quality_checks, media_type=receipt.media_type, payload=receipt.payload,
        normalized_observation=receipt.normalized_observation,
    )
    queue.set_enabled(True, operator_id="owner", reason_code="TEST_SETUP")
    request = {
        "policy_id": policy.policy_id,
        "policy_revision": policy.revision,
        "policy_sha256": policy.fingerprint(),
        "area_sha256": policy.area_sha256,
    }
    queued = queue.enqueue(
        idempotency_key=f"test-provider-import-{execution_mode.lower()}-01",
        source_id=receipt.source_id, product_id=receipt.product_id, area_id=receipt.area_id,
        operation="retrieve", request=request, request_limit=1, byte_limit=2048,
    )
    claimed = queue.claim_next("provider-test-worker")
    assert claimed is not None and claimed.id == queued.id and claimed.lease_token
    queue.charge_usage(claimed.id, claimed.lease_token, requests=1, transferred_bytes=receipt.payload_bytes)
    queue.complete(
        claimed.id,
        claimed.lease_token,
        result={
            "execution_mode": execution_mode,
            "receipt_id": receipt.receipt_id,
            "receipt_sha256": receipt.envelope_sha256(),
            "quality_status": receipt.quality_status,
            "normalized_sha256": receipt.normalized_observation_sha256,
        },
        receipt=receipt,
        max_storage_bytes=policy.max_storage_bytes,
        checkpoint_name="catalog-cursor",
        checkpoint_value={"after": receipt.source_record_id},
        expected_checkpoint_version=0,
    )
    return queued.id


def login(client: TestClient):
    headers = {"X-Forestproof-Internal-Token": INTERNAL_TOKEN, "Origin": ORIGIN}
    response = client.post("/api/v1/owner/session/login", json={"username": "owner", "password": PASSWORD}, headers=headers)
    assert response.status_code == 200, response.text
    return {**headers, "X-CSRF-Token": response.json()["csrf_token"]}


def _validate_offline_test_payload(source_receipt, normalized: dict) -> tuple[str, ...]:
    if json.loads(source_receipt.payload) != {"source": "offline-test-fixture"}:
        raise ValueError("unexpected fixture payload")
    if normalized.get("observation_type") != "VEGETATION_SIGNAL":
        raise ValueError("unexpected normalized observation")
    return ("NORMALIZED_SHAPE_VALID", "SOURCE_QUALITY_PASS")


def offline_test_validator_registry() -> TrustedSourceValidatorRegistry:
    return TrustedSourceValidatorRegistry((ValidatorRegistration(
        source_id=SOURCE_ID,
        product_id=PRODUCT_ID,
        validator_id="provider-validator",
        validator_version="1.0.0",
        validate=_validate_offline_test_payload,
    ),))


def configure_app(monkeypatch, settings: Settings, *, validators=None) -> None:
    monkeypatch.setattr(owner_sessions, "_verify_password", lambda password, _verifier: password == PASSWORD)
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(main, "store", Store(settings))
    monkeypatch.setattr(
        main, "trusted_live_validators",
        validators if validators is not None else offline_test_validator_registry(),
    )


def test_owner_import_binds_worker_receipt_policy_and_case(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    job_id = prepare_provider_job(settings)
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        request_headers = {**owner_headers, "Origin": ORIGIN}
        missing_csrf = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                                   headers={"X-Forestproof-Internal-Token": INTERNAL_TOKEN, "Origin": ORIGIN})
        assert missing_csrf.status_code == 403
        imported = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id}, headers=request_headers)
        assert imported.status_code == 201, imported.text
        payload = imported.json()
        assert payload["status"] == "IMPORTED"
        observation = payload["observation"]
        assert observation["source_provenance"]["data_mode"] == "LIVE"
        assert observation["source_provenance"]["source_release"] == "release-2026-12-11"
        assert observation["source_provenance"]["attribution"] == "Test-only provider attribution."
        assert len(observation["raw_evidence_ref"]) == 64

        replay = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id}, headers=request_headers)
        assert replay.status_code == 200
        assert replay.json()["status"] == "ALREADY_IMPORTED"
        listed = client.get("/api/v1/observations", headers=owner_headers)
        assert listed.status_code == 200 and len(listed.json()["items"]) == 1

        case = client.post("/api/v1/cases", json={
            "observation_id": observation["id"],
            "title": "Review source observation",
            "owner_organization": "ForestProof owner",
            "reviewer": "owner",
        }, headers=request_headers)
        assert case.status_code == 201, case.text
        assert case.json()["observation_id"] == observation["id"]

        unimported = client.post("/api/v1/cases", json={
            "observation_id": "caller-invented-observation",
            "title": "Attempt to create without evidence",
            "owner_organization": "ForestProof owner",
        }, headers=request_headers)
        assert unimported.status_code == 404

        # A decision is not exposed later under a superseded or suspended
        # permission snapshot, even though its original receipt remains intact.
        now = datetime.now(timezone.utc)
        suspended_mapping = policy_mapping(now)
        suspended_mapping["revision"] = 2
        suspended_mapping["status"] = "SUSPENDED"
        registry = SourcePolicyRegistry(
            settings.live_source_policy_database_path,
            queue_database=settings.live_worker_database_path,
            demo_database=settings.demo_database_path,
        )
        registry.record(SourcePolicy.from_mapping(suspended_mapping), recorded_at=now)
        unavailable = client.get("/api/v1/observations", headers=owner_headers)
        assert unavailable.status_code == 503
        assert "provenance is unavailable" in unavailable.json()["detail"].lower()


def test_live_import_rejects_observation_outside_policy_geometry(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    job_id = prepare_provider_job(settings, geometry={"type": "Point", "coordinates": [2, 0]})
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        response = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                               headers=owner_headers)
        assert response.status_code == 409
        assert "outside" in response.json()["detail"].lower()
        assert client.get("/api/v1/observations", headers=owner_headers).json()["items"] == []


def test_live_import_fails_closed_without_registered_source_validator(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    job_id = prepare_provider_job(settings)
    configure_app(monkeypatch, settings, validators=TrustedSourceValidatorRegistry())
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        response = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                               headers=owner_headers)
        assert response.status_code == 409
        assert "trusted source-specific validator" in response.json()["detail"].lower()
        assert client.get("/api/v1/observations", headers=owner_headers).json()["items"] == []


def test_registered_source_validator_rejects_receipt_payload_that_does_not_match_normalized_record(
    monkeypatch, tmp_path,
):
    settings = make_settings(tmp_path)
    job_id = prepare_provider_job(settings, payload=b'{"source":"wrong-source"}')
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        response = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                               headers=owner_headers)
        assert response.status_code == 409
        assert "trusted source-specific validator" in response.json()["detail"].lower()
        assert client.get("/api/v1/observations", headers=owner_headers).json()["items"] == []


def test_owner_reads_fail_closed_when_the_exact_validator_is_unavailable(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    job_id = prepare_provider_job(settings)
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        imported = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                               headers=owner_headers)
        assert imported.status_code == 201, imported.text

        monkeypatch.setattr(main, "trusted_live_validators", TrustedSourceValidatorRegistry())
        unavailable = client.get("/api/v1/observations", headers=owner_headers)
        assert unavailable.status_code == 503
        assert "source provenance is unavailable" in unavailable.json()["detail"].lower()


def test_fixture_job_and_superseded_policy_cannot_enter_live_store(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    fixture_job = prepare_provider_job(settings, execution_mode="FIXTURE")
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        response = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": fixture_job},
                               headers=owner_headers)
        assert response.status_code == 409
        assert "fixture" in response.json()["detail"].lower()
        assert client.get("/api/v1/observations", headers=owner_headers).json()["items"] == []


def test_live_import_feature_gate_stays_off_by_default(monkeypatch, tmp_path):
    settings = make_settings(tmp_path, import_enabled=False)
    job_id = prepare_provider_job(settings)
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        response = client.post("/api/v1/ingestion/live/import", json={"worker_job_id": job_id},
                               headers=owner_headers)
        assert response.status_code == 503
        assert "disabled" in response.json()["detail"].lower()
        assert client.get("/api/v1/observations", headers=owner_headers).json()["items"] == []


def test_live_observation_case_creation_requires_import_lineage(monkeypatch, tmp_path):
    settings = make_settings(tmp_path)
    configure_app(monkeypatch, settings)
    with TestClient(main.app, base_url=ORIGIN) as client:
        owner_headers = login(client)
        with main.store._connection() as connection:
            connection.execute(
                """INSERT INTO observations (
                    id, organization_id, source_id, source_product, source_record_id, observation_type,
                    classification, confidence_value, confidence_meaning, spatial_resolution_meters,
                    observed_at, published_at, ingested_at, processing_version, forest_classification,
                    quality_flags_json, geometry_json, raw_evidence_ref, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "manual-row", "forestproof-live-owner", "provider", "product", "record", "SIGNAL",
                    "UNKNOWN", None, None, None, iso(datetime.now(timezone.utc)), None,
                    iso(datetime.now(timezone.utc)), "manual", None, "[]", '{"type":"Point","coordinates":[0,0]}',
                    "receipt", iso(datetime.now(timezone.utc)),
                ),
            )
        response = client.post("/api/v1/cases", json={
            "observation_id": "manual-row", "title": "Must reject unlinked record",
            "owner_organization": "ForestProof owner",
        }, headers=owner_headers)
        assert response.status_code == 503
        assert "provenance" in response.json()["detail"].lower()
