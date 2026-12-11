from __future__ import annotations

import os
import sqlite3
from dataclasses import replace

from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from app import main
from app.config import Settings
import app.owner_sessions as owner_sessions
from app.owner_sessions import COOKIE_NAME
from app.store import Store


INTERNAL_TOKEN = "I" * 43
PASSWORD = "a-long-test-owner-password-42"
ORIGIN = "https://forestproof.example"
PASSWORD_VERIFIER = f"scrypt$32768$8$1${'00' * 16}${'00' * 32}"


def configure_live_auth(monkeypatch, tmp_path, *, enabled=True, case_store_enabled=False):
    monkeypatch.setattr(
        owner_sessions,
        "_verify_password",
        lambda password, _verifier: isinstance(password, str) and password == PASSWORD,
    )
    demo_database = tmp_path / "demo" / "forestproof.sqlite3"
    live_database = tmp_path / "live" / "forestproof.sqlite3"
    auth_database = tmp_path / "private" / "owner-auth.sqlite3"
    settings = Settings(
        mode="live",
        database_path=live_database,
        evidence_directory=tmp_path / "live" / "evidence",
        web_origin=ORIGIN,
        internal_api_token=INTERNAL_TOKEN,
        owner_subject="owner",
        demo_database_path=demo_database,
        owner_auth_enabled=enabled,
        owner_auth_database_path=auth_database,
        owner_password_verifier=PASSWORD_VERIFIER if enabled else None,
        owner_session_pepper="test-only-pepper-0123456789-abcdef" if enabled else None,
        live_enabled=False,
        live_case_store_enabled=case_store_enabled,
    )
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(main, "store", Store(settings))
    return settings


def test_live_owner_login_is_secure_separate_and_does_not_enable_live_cases(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path)
    internal = {"X-Forestproof-Internal-Token": INTERNAL_TOKEN}
    with TestClient(main.app, base_url=ORIGIN) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["mode"] == "LIVE"
        assert "unavailable" in health.json()["notice"].lower()

        assert client.post("/api/v1/owner/session/login", json={"username": "owner", "password": PASSWORD},
                           headers={**internal, "Origin": "https://wrong.example"}).status_code == 403
        assert client.post("/api/v1/owner/session/login", json={"username": "owner", "password": PASSWORD},
                           headers={"Origin": ORIGIN}).status_code == 401
        bad = client.post("/api/v1/owner/session/login", json={"username": "owner", "password": "a-different-long-password-99"},
                          headers={**internal, "Origin": ORIGIN})
        assert bad.status_code == 401 and PASSWORD not in bad.text
        assert bad.headers["cache-control"] == "no-store"

        response = client.post("/api/v1/owner/session/login", json={"username": "owner", "password": PASSWORD},
                               headers={**internal, "Origin": ORIGIN})
        assert response.status_code == 200
        assert response.json()["subject"] == "owner"
        assert PASSWORD not in response.text
        cookie = response.headers["set-cookie"].lower()
        assert COOKIE_NAME in cookie and "httponly" in cookie and "secure" in cookie
        assert "samesite=strict" in cookie and "path=/" in cookie

        session = client.get("/api/v1/owner/session", headers=internal)
        assert session.status_code == 200
        csrf = session.json()["csrf_token"]
        assert csrf == response.json()["csrf_token"]
        assert session.headers["cache-control"] == "no-store"

        # A valid owner session still cannot make DEMO projections or case
        # workflows available through the LIVE API before a LIVE store exists.
        for path in (
            "/api/v1/monitoring-areas",
            "/api/v1/sources",
            "/api/v1/observations",
            "/api/v1/cases",
            "/api/v1/outcome-graph",
            "/api/v1/legal-context",
            "/api/v1/operations",
        ):
            protected = client.get(path, headers=internal)
            assert protected.status_code == 503, (path, protected.status_code, protected.text)

        missing_csrf = client.post("/api/v1/ingestion/live/gfw", headers={**internal, "Origin": ORIGIN})
        assert missing_csrf.status_code == 403
        authenticated_but_disabled = client.post(
            "/api/v1/ingestion/live/gfw",
            headers={**internal, "Origin": ORIGIN, "X-CSRF-Token": csrf},
        )
        assert authenticated_but_disabled.status_code == 503
        assert "disabled" in authenticated_but_disabled.json()["detail"].lower()

        signed_out = client.post("/api/v1/owner/session/logout",
                                 headers={**internal, "Origin": ORIGIN, "X-CSRF-Token": csrf})
        assert signed_out.status_code == 200
        assert client.get("/api/v1/owner/session", headers=internal).status_code == 401

    assert not settings.database_path.exists()
    assert not settings.demo_database_path.exists()
    assert settings.owner_auth_database_path.exists()


def test_live_case_store_is_owner_only_empty_and_separate_from_demo(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    internal = {"X-Forestproof-Internal-Token": INTERNAL_TOKEN}
    with TestClient(main.app, base_url=ORIGIN) as client:
        login = client.post(
            "/api/v1/owner/session/login",
            json={"username": "owner", "password": PASSWORD},
            headers={**internal, "Origin": ORIGIN},
        )
        assert login.status_code == 200
        csrf = login.json()["csrf_token"]

        health = client.get("/api/v1/health")
        assert health.json()["owner_case_store"] == "ENABLED"
        assert health.json()["source_acquisition"] == "DISABLED"
        assert health.json()["public_live_projection"] == "DISABLED"

        areas = client.get("/api/v1/monitoring-areas", headers=internal)
        sources = client.get("/api/v1/sources", headers=internal)
        observations = client.get("/api/v1/observations", headers=internal)
        cases = client.get("/api/v1/cases", headers=internal)
        assert areas.status_code == sources.status_code == observations.status_code == cases.status_code == 200
        assert areas.json() == []
        assert sources.json()["sources"] == []
        assert sources.json()["status"] == "NO_APPROVED_SOURCE"
        assert observations.json()["items"] == []
        assert observations.json()["mode"] == "LIVE"
        assert cases.json()["items"] == []
        assert all(response.headers["cache-control"] == "no-store" for response in (areas, sources, observations, cases))

        # A clearly marked test-only row demonstrates that a LIVE observation
        # cannot be promoted to a case until a dedicated verified receipt exists.
        with main.store._connection() as connection:
            connection.execute(
                """INSERT INTO observations (
                    id, organization_id, source_id, source_product, source_record_id,
                    observation_type, classification, confidence_value, confidence_meaning,
                    spatial_resolution_meters, observed_at, published_at, ingested_at,
                    processing_version, forest_classification, quality_flags_json,
                    geometry_json, raw_evidence_ref, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "test-observation", main.LIVE_OWNER_ORGANIZATION_ID, "fixture-source", "fixture-product",
                    "fixture-record", "TEST_ONLY", "UNVERIFIED_TEST_RECORD", None, None, None,
                    "2026-12-11T08:00:00Z", None, "2026-12-11T08:01:00Z", "fixture-v1", None,
                    '["TEST_ONLY"]', '{"type":"Point","coordinates":[0,0]}', "test-only-receipt", "2026-12-11T08:01:00Z",
                ),
            )
            connection.commit()

        for path in ("/api/v1/observations", "/api/v1/observations/test-observation"):
            blocked = client.get(path, headers=internal)
            assert blocked.status_code == 503, (path, blocked.status_code, blocked.text)
            assert "verified live source provenance is unavailable" in blocked.json()["detail"].lower()

        created = client.post(
            "/api/v1/cases",
            json={
                "observation_id": "test-observation",
                "title": "Test-only private case",
                "owner_organization": "caller-supplied organization",
                "reviewer": "pretend reviewer",
            },
            headers={**internal, "Origin": ORIGIN, "X-CSRF-Token": csrf, "X-Organization-ID": "attacker-tenant"},
        )
        # LIVE does not call the DEMO provenance validator or relabel the row.
        assert created.status_code == 503
        assert "verified live source provenance is unavailable" in created.json()["detail"].lower()
        assert created.headers["cache-control"] == "no-store"
        assert client.get("/api/v1/cases", headers=internal).json()["items"] == []

    assert settings.database_path.exists()
    assert settings.owner_auth_database_path.exists()
    assert not settings.demo_database_path.exists()
    if os.name == "posix":
        assert settings.database_path.parent.stat().st_mode & 0o777 == 0o700
        assert settings.evidence_directory.stat().st_mode & 0o777 == 0o700
        assert settings.database_path.stat().st_mode & 0o777 == 0o600


def test_live_case_store_migrates_v1_to_policy_import_lineage_v2(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    live_store = Store(settings)
    live_store.prepare()
    with sqlite3.connect(settings.database_path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        assert connection.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='live_import_ledger'"
        ).fetchone()[0] == 1
        connection.execute("DROP TRIGGER live_import_ledger_no_update")
        connection.execute("DROP TRIGGER live_import_ledger_no_delete")
        connection.execute("DROP TABLE live_import_ledger")
        connection.execute("PRAGMA user_version = 1")

    live_store.prepare()

    with sqlite3.connect(settings.database_path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 2
        names = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'live_import_ledger_%'"
        )}
        assert names == {"live_import_ledger_no_update", "live_import_ledger_no_delete"}


def test_live_case_store_flag_cannot_adopt_demo_or_unmarked_database(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    aliased = replace(settings, database_path=settings.demo_database_path)
    with pytest.raises(RuntimeError, match="separate from DEMO"):
        Store(aliased).prepare()
    assert not settings.demo_database_path.exists()

    demo_evidence = tmp_path / "demo-evidence"
    database_inside_demo_evidence = replace(
        settings,
        database_path=demo_evidence / "live.sqlite3",
        demo_evidence_directory=demo_evidence,
    )
    with pytest.raises(RuntimeError, match="separate from DEMO evidence"):
        Store(database_inside_demo_evidence).prepare()
    assert not demo_evidence.exists()

    unmarked = tmp_path / "unmarked.sqlite3"
    with sqlite3.connect(unmarked) as connection:
        connection.execute("CREATE TABLE unrelated(value TEXT)")
    if os.name == "posix":
        # Reach the identity check; LIVE intentionally rejects broad file modes first.
        unmarked.chmod(0o600)
    with pytest.raises(RuntimeError, match="unmarked database"):
        Store(replace(settings, database_path=unmarked)).prepare()


@pytest.mark.skipif(os.name != "posix", reason="POSIX hard-link protections are platform-specific")
def test_live_case_store_rejects_hard_link_aliases(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    settings.demo_database_path.parent.mkdir(parents=True)
    settings.demo_database_path.write_bytes(b"not opened or modified")
    settings.database_path.parent.mkdir(parents=True, mode=0o700)
    os.link(settings.demo_database_path, settings.database_path)

    with pytest.raises(RuntimeError, match="hard link"):
        Store(settings).prepare()


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission protections are platform-specific")
def test_live_case_store_does_not_change_shared_directory_permissions(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o755)
    settings = replace(settings, database_path=shared / "forestproof-live.sqlite3")

    with pytest.raises(RuntimeError, match="must already be private"):
        Store(settings).prepare()
    assert shared.stat().st_mode & 0o777 == 0o755
    assert not settings.database_path.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX permission protections are platform-specific")
def test_live_case_store_refuses_existing_database_with_broad_permissions(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, case_store_enabled=True)
    settings.database_path.parent.mkdir(parents=True, mode=0o700)
    settings.database_path.write_bytes(b"pre-existing operator file")
    settings.database_path.chmod(0o644)

    with pytest.raises(RuntimeError, match="must already be private"):
        Store(settings).prepare()
    assert settings.database_path.read_bytes() == b"pre-existing operator file"
    assert settings.database_path.stat().st_mode & 0o777 == 0o644


def test_live_case_store_is_not_created_without_owner_auth(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, enabled=False, case_store_enabled=True)
    Store(settings).prepare()
    assert not settings.database_path.exists()
    assert not settings.evidence_directory.exists()


def test_owner_auth_is_disabled_in_demo_mode(monkeypatch, tmp_path):
    settings = Settings("demo", tmp_path / "demo.sqlite3", tmp_path / "evidence", ORIGIN)
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(main, "store", Store(settings))

    with TestClient(main.app, base_url=ORIGIN) as client:
        response = client.post("/api/v1/owner/session/login", json={
            "username": "owner", "password": PASSWORD,
        }, headers={"Origin": ORIGIN, "X-Forestproof-Internal-Token": INTERNAL_TOKEN})

    assert response.status_code == 503
    assert "disabled" in response.json()["detail"].lower()


def test_live_owner_auth_disabled_fails_closed_without_creating_any_database(monkeypatch, tmp_path):
    settings = configure_live_auth(monkeypatch, tmp_path, enabled=False)
    with TestClient(main.app, base_url=ORIGIN) as client:
        response = client.post(
            "/api/v1/owner/session/login",
            json={"username": "owner", "password": PASSWORD},
            headers={"Origin": ORIGIN, "X-Forestproof-Internal-Token": INTERNAL_TOKEN},
        )

    assert response.status_code == 503
    assert not settings.database_path.exists()
    assert not settings.demo_database_path.exists()
    assert not settings.owner_auth_database_path.exists()


def test_live_owner_auth_requires_private_api_token_before_creating_storage(monkeypatch, tmp_path):
    settings = replace(configure_live_auth(monkeypatch, tmp_path), internal_api_token=None)
    monkeypatch.setattr(main, "settings", settings)

    with pytest.raises(HTTPException) as error:
        main._owner_auth_service()

    assert error.value.status_code == 503
    assert not settings.owner_auth_database_path.exists()


def test_owner_login_requires_validated_payload_and_does_not_echo_credentials(monkeypatch, tmp_path):
    configure_live_auth(monkeypatch, tmp_path)
    with TestClient(main.app, base_url=ORIGIN) as client:
        invalid = client.post("/api/v1/owner/session/login", json={
            "username": "owner", "password": "tiny",
        }, headers={"Origin": ORIGIN, "X-Forestproof-Internal-Token": INTERNAL_TOKEN})
        extra = client.post("/api/v1/owner/session/login", json={
            "username": "owner", "password": PASSWORD, "token": "should-not-be-accepted",
        }, headers={"Origin": ORIGIN, "X-Forestproof-Internal-Token": INTERNAL_TOKEN})

    assert invalid.status_code == 422 and "tiny" not in invalid.text
    assert extra.status_code == 422 and "should-not-be-accepted" not in extra.text
    assert invalid.headers["cache-control"] == "no-store"
    assert extra.headers["cache-control"] == "no-store"
