from __future__ import annotations

import os
import sqlite3
import stat
import hmac
from datetime import datetime, timedelta, timezone

import pytest

import app.owner_sessions as owner_sessions
from app.owner_sessions import (
    CsrfRejected,
    InvalidCredentials,
    LoginRateLimited,
    OriginRejected,
    OwnerAuthConfigurationError,
    OwnerAuthService,
    _verify_password,
    hash_owner_password,
)


ORIGIN = "https://forestproof.example"
PASSWORD = "a-long-test-owner-password-42"
PEPPER = "test-only-pepper-0123456789-abcdef"
PASSWORD_VERIFIER = f"scrypt$32768$8$1${'00' * 16}${'00' * 32}"


@pytest.fixture(autouse=True)
def fast_password_checks(monkeypatch):
    # Keep session-flow tests fast. One dedicated test below exercises the
    # real production scrypt implementation and its wrong-password behavior.
    monkeypatch.setattr(
        owner_sessions,
        "_verify_password",
        lambda password, _verifier: isinstance(password, str) and hmac.compare_digest(password, PASSWORD),
    )


class Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, *, seconds=0, minutes=0, hours=0):
        self.value += timedelta(seconds=seconds, minutes=minutes, hours=hours)


def make_service(tmp_path, *, clock=None, database=None, case_database=None, demo_database=None):
    auth_db = database or tmp_path / "private" / "owner-auth.sqlite3"
    live_db = case_database or tmp_path / "live" / "cases.sqlite3"
    demo_db = demo_database or tmp_path / "demo" / "cases.sqlite3"
    service = OwnerAuthService(
        auth_db,
        case_database=live_db,
        demo_database=demo_db,
        subject="owner",
        password_verifier=PASSWORD_VERIFIER,
        pepper=PEPPER,
        trusted_origin=ORIGIN,
        clock=clock or Clock(),
    )
    service.prepare()
    return service, auth_db


def test_password_verifier_uses_scrypt_and_does_not_contain_plaintext():
    encoded = hash_owner_password(PASSWORD)

    assert encoded.startswith("scrypt$32768$8$1$")
    assert PASSWORD not in encoded
    assert _verify_password(PASSWORD, encoded)
    assert not _verify_password("a-different-long-password-99", encoded)
    with pytest.raises(ValueError, match="14 to 1024"):
        hash_owner_password("too-short")


def test_session_cookie_is_opaque_and_csrf_logout_revokes_it(tmp_path):
    service, database = make_service(tmp_path)

    session = service.login("owner", PASSWORD, origin=ORIGIN, client_address="127.0.0.1")

    assert session.subject == "owner"
    assert len(session.cookie_token) == 43
    assert session.cookie_token not in repr(session)
    assert session.csrf_token not in repr(session)
    assert service.authenticate(session.cookie_token).csrf_token == session.csrf_token
    with pytest.raises(OriginRejected):
        service.authenticate(session.cookie_token, method="POST", origin="https://attacker.example",
                             csrf_token=session.csrf_token)
    with pytest.raises(CsrfRejected):
        service.authenticate(session.cookie_token, method="POST", origin=ORIGIN, csrf_token="wrong")

    assert service.logout(session.cookie_token, origin=ORIGIN, csrf_token=session.csrf_token,
                          client_address="127.0.0.1")
    assert service.authenticate(session.cookie_token) is None
    with sqlite3.connect(database) as connection:
        subject, revoked, session_hash = connection.execute(
            "SELECT subject, revoked_at, session_hash FROM owner_sessions"
        ).fetchone()
        events = [row[0] for row in connection.execute("SELECT action FROM owner_auth_events ORDER BY id")]
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM owner_auth_events")
    assert (subject, revoked is not None) == ("owner", True)
    assert session.cookie_token not in session_hash
    database_bytes = database.read_bytes()
    assert PASSWORD.encode() not in database_bytes
    assert session.cookie_token.encode() not in database_bytes
    assert session.csrf_token.encode() not in database_bytes
    assert events == ["LOGIN_SUCCEEDED", "LOGOUT_SUCCEEDED"]
    if os.name == "posix":
        assert stat.S_IMODE(database.stat().st_mode) == 0o600
        assert stat.S_IMODE(database.parent.stat().st_mode) == 0o700


def test_untrusted_origin_does_not_initialize_owner_auth_storage(tmp_path):
    database = tmp_path / "private" / "owner-auth.sqlite3"
    service = OwnerAuthService(
        database,
        case_database=tmp_path / "live" / "cases.sqlite3",
        demo_database=tmp_path / "demo" / "cases.sqlite3",
        subject="owner",
        password_verifier=PASSWORD_VERIFIER,
        pepper=PEPPER,
        trusted_origin=ORIGIN,
    )

    with pytest.raises(OriginRejected):
        service.login("owner", PASSWORD, origin="https://attacker.example", client_address="192.0.2.30")

    assert not database.exists()


def test_credentials_are_generic_and_login_is_rate_limited_by_hashed_client(tmp_path):
    clock = Clock()
    service, database = make_service(tmp_path, clock=clock)

    with pytest.raises(InvalidCredentials, match="Username or password"):
        service.login("other", PASSWORD, origin=ORIGIN, client_address="192.0.2.10")
    with pytest.raises(InvalidCredentials, match="Username or password"):
        service.login("owner", "a-different-long-password-99", origin=ORIGIN, client_address="192.0.2.10")
    with pytest.raises(InvalidCredentials):
        service.login("owner", "a-different-long-password-99", origin=ORIGIN, client_address="192.0.2.10")
    with pytest.raises(InvalidCredentials):
        service.login("owner", "a-different-long-password-99", origin=ORIGIN, client_address="192.0.2.10")
    with pytest.raises(LoginRateLimited) as blocked:
        service.login("owner", "a-different-long-password-99", origin=ORIGIN, client_address="192.0.2.10")
    assert blocked.value.retry_after_seconds == 30
    with pytest.raises(LoginRateLimited):
        service.login("owner", PASSWORD, origin=ORIGIN, client_address="192.0.2.10")

    clock.advance(seconds=31)
    session = service.login("owner", PASSWORD, origin=ORIGIN, client_address="192.0.2.10")
    assert service.authenticate(session.cookie_token) is not None
    with sqlite3.connect(database) as connection:
        client_hash = connection.execute("SELECT client_hash FROM owner_auth_events LIMIT 1").fetchone()[0]
    assert "192.0.2.10" not in client_hash


def test_sessions_expire_after_idle_window(tmp_path):
    clock = Clock()
    service, database = make_service(tmp_path, clock=clock)
    session = service.login("owner", PASSWORD, origin=ORIGIN, client_address="127.0.0.1")

    clock.advance(minutes=30)

    assert service.authenticate(session.cookie_token) is None
    with sqlite3.connect(database) as connection:
        revoked = connection.execute("SELECT revoked_at FROM owner_sessions").fetchone()[0]
    assert revoked is not None


@pytest.mark.parametrize("shared", ["case", "demo"])
def test_auth_database_cannot_share_case_or_demo_storage(tmp_path, shared):
    shared_path = tmp_path / f"{shared}.sqlite3"
    with pytest.raises(OwnerAuthConfigurationError, match="separate"):
        make_service(
            tmp_path,
            database=shared_path,
            case_database=shared_path if shared == "case" else tmp_path / "other-case.sqlite3",
            demo_database=shared_path if shared == "demo" else tmp_path / "other-demo.sqlite3",
        )


def test_live_and_demo_case_databases_must_not_alias(tmp_path):
    shared_path = tmp_path / "same.sqlite3"
    with pytest.raises(OwnerAuthConfigurationError, match="LIVE and DEMO"):
        make_service(
            tmp_path,
            case_database=shared_path,
            demo_database=shared_path,
        )


def test_insecure_origin_and_weak_pepper_fail_closed(tmp_path):
    verifier = PASSWORD_VERIFIER
    args = {
        "case_database": tmp_path / "live.sqlite3",
        "demo_database": tmp_path / "demo.sqlite3",
        "subject": "owner",
        "password_verifier": verifier,
        "pepper": PEPPER,
        "trusted_origin": "http://forestproof.example",
    }
    with pytest.raises(OwnerAuthConfigurationError, match="HTTPS"):
        OwnerAuthService(tmp_path / "auth.sqlite3", **args)
    args["trusted_origin"] = ORIGIN
    args["pepper"] = "short"
    with pytest.raises(OwnerAuthConfigurationError, match="32 bytes"):
        OwnerAuthService(tmp_path / "auth.sqlite3", **args)
