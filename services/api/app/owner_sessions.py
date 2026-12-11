"""Single-owner browser sessions for the explicitly enabled LIVE API.

This module is intentionally separate from DEMO gateway assertions and from
case storage. It is disabled unless the caller opts into LIVE owner auth and
provides a password verifier, a private SQLite path, and a random pepper.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator
from urllib.parse import urlsplit


COOKIE_NAME = "forestproof_owner_session"
PASSWORD_SCRYPT_N = 1 << 15
PASSWORD_SCRYPT_R = 8
PASSWORD_SCRYPT_P = 1
PASSWORD_SALT_BYTES = 16
PASSWORD_DERIVED_BYTES = 32
SESSION_TTL = timedelta(hours=12)
SESSION_IDLE_TTL = timedelta(minutes=30)
LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_LIMIT = 5
LOGIN_LOCK_BASE_SECONDS = 30
LOGIN_LOCK_MAX_SECONDS = 15 * 60
_SUBJECT = re.compile(r"[a-z][a-z0-9_-]{0,62}\Z")
_OPAQUE_TOKEN = re.compile(r"[A-Za-z0-9_-]{40,64}\Z")


class OwnerAuthError(ValueError):
    """Base class for expected owner-authentication failures."""


class OwnerAuthConfigurationError(OwnerAuthError):
    """Owner authentication is disabled or not safely configured."""


class InvalidCredentials(OwnerAuthError):
    """The single configured owner credential did not match."""


class LoginRateLimited(OwnerAuthError):
    """Login attempts from this client are temporarily limited."""

    def __init__(self, retry_after_seconds: int):
        super().__init__("Login attempts are temporarily limited.")
        self.retry_after_seconds = retry_after_seconds


class OriginRejected(OwnerAuthError):
    """A browser mutation did not come from the configured site origin."""


class CsrfRejected(OwnerAuthError):
    """A state-changing request omitted or failed its CSRF proof."""


@dataclass(frozen=True)
class OwnerSession:
    subject: str
    csrf_token: str = field(repr=False)
    expires_at: str
    cookie_token: str = field(default="", repr=False)


def hash_owner_password(password: str) -> str:
    """Create a scrypt verifier for private provisioning; never store plaintext."""
    if not isinstance(password, str) or not 14 <= len(password) <= 1024:
        raise ValueError("Owner password must contain 14 to 1024 characters.")
    if not password.strip():
        raise ValueError("Owner password cannot be blank.")
    salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_SCRYPT_N,
        r=PASSWORD_SCRYPT_R,
        p=PASSWORD_SCRYPT_P,
        dklen=PASSWORD_DERIVED_BYTES,
        maxmem=128 * 1024 * 1024,
    )
    return f"scrypt${PASSWORD_SCRYPT_N}${PASSWORD_SCRYPT_R}${PASSWORD_SCRYPT_P}${salt.hex()}${derived.hex()}"


def _parse_password_verifier(value: str) -> tuple[bytes, bytes]:
    parts = value.split("$") if isinstance(value, str) else []
    if len(parts) != 6 or parts[:4] != [
        "scrypt", str(PASSWORD_SCRYPT_N), str(PASSWORD_SCRYPT_R), str(PASSWORD_SCRYPT_P),
    ]:
        raise OwnerAuthConfigurationError("Owner password verifier has an unsupported format.")
    try:
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
    except ValueError as error:
        raise OwnerAuthConfigurationError("Owner password verifier is malformed.") from error
    if len(salt) != PASSWORD_SALT_BYTES or len(expected) != PASSWORD_DERIVED_BYTES:
        raise OwnerAuthConfigurationError("Owner password verifier is malformed.")
    return salt, expected


def _verify_password(password: str, verifier: str) -> bool:
    salt, expected = _parse_password_verifier(verifier)
    if not isinstance(password, str) or not password or len(password) > 1024:
        # Still do a fixed-cost derivation for malformed credentials to reduce
        # the useful timing difference between an unknown username and password.
        password = "invalid-owner-login"
        matches = False
    else:
        matches = True
    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=PASSWORD_SCRYPT_N,
        r=PASSWORD_SCRYPT_R,
        p=PASSWORD_SCRYPT_P,
        dklen=PASSWORD_DERIVED_BYTES,
        maxmem=128 * 1024 * 1024,
    )
    return matches and hmac.compare_digest(actual, expected)


def _timestamp(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Owner-auth clock must return a timezone-aware datetime.")
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _valid_https_origin(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return (
        parts.scheme == "https"
        and bool(parts.netloc)
        and not parts.username
        and not parts.password
        and not parts.path
        and not parts.query
        and not parts.fragment
        and value == f"https://{parts.netloc}"
    )


class OwnerAuthService:
    """Persistent single-owner sessions with CSRF, idle expiry and rate limits."""

    def __init__(
        self,
        database: str | Path,
        *,
        case_database: str | Path,
        demo_database: str | Path,
        subject: str,
        password_verifier: str,
        pepper: str,
        trusted_origin: str,
        clock=lambda: datetime.now(timezone.utc),
    ):
        self.database = Path(database)
        if self.database.is_symlink():
            raise OwnerAuthConfigurationError("Owner-auth database cannot be a symbolic link.")
        target = self.database.resolve(strict=False)
        case_target = Path(case_database).resolve(strict=False)
        demo_target = Path(demo_database).resolve(strict=False)
        if case_target == demo_target:
            raise OwnerAuthConfigurationError("LIVE and DEMO case storage must be separate.")
        if target in {case_target, demo_target}:
            raise OwnerAuthConfigurationError("Owner-auth storage must be separate from case and DEMO storage.")
        if not isinstance(subject, str) or not _SUBJECT.fullmatch(subject):
            raise OwnerAuthConfigurationError("Owner subject is missing or malformed.")
        if not isinstance(pepper, str) or len(pepper.encode("utf-8")) < 32:
            raise OwnerAuthConfigurationError("Owner session pepper must contain at least 32 bytes.")
        if not _valid_https_origin(trusted_origin):
            raise OwnerAuthConfigurationError("Owner authentication requires one exact HTTPS web origin.")
        _parse_password_verifier(password_verifier)
        self.subject = subject
        self.password_verifier = password_verifier
        self.pepper = pepper.encode("utf-8")
        self.trusted_origin = trusted_origin
        self.clock = clock

    def prepare(self) -> None:
        """Create private authentication tables and append-only audit guards."""
        self.database.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.database.parent.is_symlink():
            raise OwnerAuthConfigurationError("Owner-auth database directory cannot be a symbolic link.")
        if self.database.is_symlink():
            raise OwnerAuthConfigurationError("Owner-auth database cannot be a symbolic link.")
        if os.name == "posix":
            # Protect both the SQLite file and transient journal files. Create
            # the database with restrictive permissions before SQLite writes
            # its schema, avoiding a window with the process umask's defaults.
            os.chmod(self.database.parent, 0o700)
            flags = os.O_CREAT | os.O_RDWR
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            try:
                descriptor = os.open(self.database, flags, 0o600)
            except OSError as error:
                raise OwnerAuthConfigurationError("Owner-auth database cannot be created safely.") from error
            try:
                os.fchmod(descriptor, 0o600)
            finally:
                os.close(descriptor)
        connection = sqlite3.connect(self.database, timeout=5)
        try:
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS owner_sessions (
                    session_hash TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_owner_sessions_expiry
                    ON owner_sessions(expires_at, revoked_at);
                CREATE TABLE IF NOT EXISTS owner_login_limits (
                    client_hash TEXT PRIMARY KEY,
                    window_started_at TEXT NOT NULL,
                    failed_count INTEGER NOT NULL CHECK (failed_count >= 0),
                    blocked_until TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS owner_auth_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    reason_code TEXT NOT NULL,
                    subject TEXT,
                    client_hash TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS owner_auth_events_no_update
                    BEFORE UPDATE ON owner_auth_events
                    BEGIN SELECT RAISE(ABORT, 'owner auth events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS owner_auth_events_no_delete
                    BEFORE DELETE ON owner_auth_events
                    BEGIN SELECT RAISE(ABORT, 'owner auth events are append-only'); END;
                """
            )
            connection.commit()
        finally:
            connection.close()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        if not self.database.exists():
            self.prepare()
        connection = sqlite3.connect(self.database, timeout=5, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _digest(self, purpose: str, value: str) -> str:
        return hmac.new(self.pepper, purpose.encode() + b":" + value.encode(), hashlib.sha256).hexdigest()

    def _client_hash(self, client_address: str | None) -> str:
        address = client_address if isinstance(client_address, str) and len(client_address) <= 128 else "unknown"
        return self._digest("client", address or "unknown")

    def _check_origin(self, origin: str | None) -> None:
        if not isinstance(origin, str) or not hmac.compare_digest(origin, self.trusted_origin):
            raise OriginRejected("The request origin is not trusted.")

    def _record_event(
        self,
        connection: sqlite3.Connection,
        *,
        action: str,
        reason: str,
        subject: str | None,
        client_hash: str,
        occurred_at: str,
    ) -> None:
        connection.execute(
            "INSERT INTO owner_auth_events(action, reason_code, subject, client_hash, occurred_at) VALUES (?, ?, ?, ?, ?)",
            (action, reason, subject, client_hash, occurred_at),
        )

    def login(
        self,
        username: str,
        password: str,
        *,
        origin: str | None,
        client_address: str | None,
    ) -> OwnerSession:
        self._check_origin(origin)
        self.prepare()
        now_dt = self.clock()
        now = _timestamp(now_dt)
        client_hash = self._client_hash(client_address)

        # Do not spend the scrypt cost for clients already in a cool-down.
        with sqlite3.connect(self.database, timeout=5) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                "SELECT window_started_at, failed_count, blocked_until FROM owner_login_limits WHERE client_hash = ?",
                (client_hash,),
            ).fetchone()
        if row is not None and row["blocked_until"] and _parse_timestamp(row["blocked_until"]) > now_dt:
            self._raise_rate_limited(row["blocked_until"])

        username_matches = (
            isinstance(username, str)
            and bool(_SUBJECT.fullmatch(username))
            and hmac.compare_digest(username, self.subject)
        )
        password_matches = _verify_password(password, self.password_verifier)
        credential_matches = username_matches and password_matches
        session_token = secrets.token_urlsafe(32) if credential_matches else ""
        session_hash = self._digest("session", session_token) if credential_matches else ""
        csrf_token = self._digest("csrf", session_token) if credential_matches else ""
        expires_at = _timestamp(now_dt + SESSION_TTL)

        outcome = "success"
        retry_after = 0
        with self._transaction() as connection:
            current = connection.execute(
                "SELECT window_started_at, failed_count, blocked_until FROM owner_login_limits WHERE client_hash = ?",
                (client_hash,),
            ).fetchone()
            if current is not None and current["blocked_until"] and _parse_timestamp(current["blocked_until"]) > now_dt:
                self._record_event(connection, action="LOGIN_RATE_LIMITED", reason="COOLDOWN", subject=None,
                                   client_hash=client_hash, occurred_at=now)
                retry_after = max(1, int((_parse_timestamp(current["blocked_until"]) - now_dt).total_seconds()) + 1)
                outcome = "limited"
            elif not credential_matches:
                if current is not None and now_dt - _parse_timestamp(current["window_started_at"]) < LOGIN_WINDOW:
                    failed_count = int(current["failed_count"]) + 1
                    window_started_at = current["window_started_at"]
                else:
                    failed_count = 1
                    window_started_at = now
                delay = 0 if failed_count < LOGIN_LIMIT else min(
                    LOGIN_LOCK_BASE_SECONDS * (2 ** (failed_count - LOGIN_LIMIT)), LOGIN_LOCK_MAX_SECONDS,
                )
                blocked_until = _timestamp(now_dt + timedelta(seconds=delay)) if delay else None
                connection.execute(
                    """INSERT INTO owner_login_limits(client_hash, window_started_at, failed_count, blocked_until, updated_at)
                       VALUES (?, ?, ?, ?, ?)
                       ON CONFLICT(client_hash) DO UPDATE SET window_started_at = excluded.window_started_at,
                         failed_count = excluded.failed_count, blocked_until = excluded.blocked_until,
                         updated_at = excluded.updated_at""",
                    (client_hash, window_started_at, failed_count, blocked_until, now),
                )
                connection.execute("DELETE FROM owner_login_limits WHERE updated_at < ?", (_timestamp(now_dt - timedelta(days=1)),))
                self._record_event(connection, action="LOGIN_DENIED", reason="INVALID_CREDENTIALS", subject=None,
                                   client_hash=client_hash, occurred_at=now)
                outcome = "invalid"
                if blocked_until:
                    retry_after = delay
            else:
                connection.execute("DELETE FROM owner_login_limits WHERE client_hash = ?", (client_hash,))
                connection.execute(
                    "INSERT INTO owner_sessions(session_hash, subject, created_at, last_seen_at, expires_at) VALUES (?, ?, ?, ?, ?)",
                    (session_hash, self.subject, now, now, expires_at),
                )
                self._record_event(connection, action="LOGIN_SUCCEEDED", reason="OWNER_PASSWORD", subject=self.subject,
                                   client_hash=client_hash, occurred_at=now)

        if outcome == "limited":
            raise LoginRateLimited(retry_after)
        if outcome == "invalid":
            if retry_after:
                raise LoginRateLimited(retry_after)
            raise InvalidCredentials("Username or password is incorrect.")
        return OwnerSession(self.subject, csrf_token, expires_at, session_token)

    def authenticate(
        self,
        session_token: str | None,
        *,
        method: str = "GET",
        origin: str | None = None,
        csrf_token: str | None = None,
    ) -> OwnerSession | None:
        self.prepare()
        if not isinstance(session_token, str) or not _OPAQUE_TOKEN.fullmatch(session_token):
            return None
        if method.upper() not in {"GET", "HEAD", "OPTIONS"}:
            self._check_origin(origin)
            expected_csrf = self._digest("csrf", session_token)
            if not isinstance(csrf_token, str) or not hmac.compare_digest(expected_csrf, csrf_token):
                raise CsrfRejected("A valid CSRF token is required.")
        session_hash = self._digest("session", session_token)
        now_dt = self.clock()
        now = _timestamp(now_dt)
        with self._transaction() as connection:
            row = connection.execute(
                "SELECT subject, last_seen_at, expires_at, revoked_at FROM owner_sessions WHERE session_hash = ?",
                (session_hash,),
            ).fetchone()
            if row is None or row["revoked_at"] is not None:
                return None
            last_seen = _parse_timestamp(row["last_seen_at"])
            expires = _parse_timestamp(row["expires_at"])
            if expires <= now_dt or last_seen + SESSION_IDLE_TTL <= now_dt:
                connection.execute(
                    "UPDATE owner_sessions SET revoked_at = ? WHERE session_hash = ? AND revoked_at IS NULL",
                    (now, session_hash),
                )
                return None
            connection.execute("UPDATE owner_sessions SET last_seen_at = ? WHERE session_hash = ?", (now, session_hash))
            return OwnerSession(row["subject"], self._digest("csrf", session_token), row["expires_at"])

    def logout(self, session_token: str | None, *, origin: str | None, csrf_token: str | None,
               client_address: str | None) -> bool:
        self.prepare()
        if not isinstance(session_token, str) or not _OPAQUE_TOKEN.fullmatch(session_token):
            return False
        self._check_origin(origin)
        if not hmac.compare_digest(self._digest("csrf", session_token), csrf_token or ""):
            raise CsrfRejected("A valid CSRF token is required.")
        session_hash = self._digest("session", session_token)
        now_dt = self.clock()
        now = _timestamp(now_dt)
        client_hash = self._client_hash(client_address)
        with self._transaction() as connection:
            row = connection.execute(
                "SELECT subject, last_seen_at, expires_at, revoked_at FROM owner_sessions WHERE session_hash = ?",
                (session_hash,),
            ).fetchone()
            if row is None or row["revoked_at"] is not None:
                return False
            if (
                _parse_timestamp(row["expires_at"]) <= now_dt
                or _parse_timestamp(row["last_seen_at"]) + SESSION_IDLE_TTL <= now_dt
            ):
                connection.execute(
                    "UPDATE owner_sessions SET revoked_at = ? WHERE session_hash = ? AND revoked_at IS NULL",
                    (now, session_hash),
                )
                return False
            connection.execute(
                "UPDATE owner_sessions SET revoked_at = ? WHERE session_hash = ? AND revoked_at IS NULL",
                (now, session_hash),
            )
            self._record_event(connection, action="LOGOUT_SUCCEEDED", reason="OWNER_REQUEST", subject=row["subject"],
                               client_hash=client_hash, occurred_at=now)
        return True

    def _raise_rate_limited(self, blocked_until: str) -> None:
        remaining = max(1, int((_parse_timestamp(blocked_until) - self.clock()).total_seconds()) + 1)
        raise LoginRateLimited(remaining)
