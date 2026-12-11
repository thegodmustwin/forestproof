from __future__ import annotations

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


def configure_live_auth(monkeypatch, tmp_path, *, enabled=True):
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
