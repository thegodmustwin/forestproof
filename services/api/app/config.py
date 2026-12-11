from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    mode: str
    database_path: Path
    evidence_directory: Path
    web_origin: str
    internal_api_token: str | None = field(default=None, repr=False)
    copernicus_catalog_enabled: bool = False
    demo_evidence_uploads_enabled: bool = False
    owner_subject: str | None = None
    owner_rehearsal_inbox_path: Path | None = None
    demo_database_path: Path | None = None
    owner_auth_enabled: bool = False
    owner_auth_database_path: Path | None = None
    owner_password_verifier: str | None = field(default=None, repr=False)
    owner_session_pepper: str | None = field(default=None, repr=False)
    live_enabled: bool = False
    live_case_store_enabled: bool = False
    live_import_enabled: bool = False
    live_worker_database_path: Path | None = None
    live_source_policy_database_path: Path | None = None
    demo_evidence_directory: Path | None = None


def get_settings() -> Settings:
    """Read runtime configuration; internal service tokens must not be logged."""
    parents = Path(__file__).resolve().parents
    # Container paths can be shallower than the repository checkout.
    root = parents[3] if len(parents) > 3 else parents[1]
    rehearsal_inbox = os.getenv("FORESTPROOF_OWNER_REHEARSAL_INBOX_PATH")
    mode = os.getenv("FORESTPROOF_MODE", "demo").lower()
    demo_database = Path(os.getenv("FORESTPROOF_SQLITE_PATH", root / "data" / "local" / "forestproof.db"))
    database = (
        Path(os.getenv("FORESTPROOF_LIVE_SQLITE_PATH", root / "data" / "live" / "forestproof-live.sqlite3"))
        if mode == "live" else demo_database
    )
    evidence_directory = (
        Path(os.getenv("FORESTPROOF_LIVE_EVIDENCE_PATH", root / "data" / "live" / "evidence"))
        if mode == "live" else Path(os.getenv("EVIDENCE_STORAGE_PATH", root / "data" / "local" / "evidence"))
    )
    demo_evidence_directory = Path(os.getenv("EVIDENCE_STORAGE_PATH", root / "data" / "local" / "evidence"))
    return Settings(
        mode=mode,
        database_path=database,
        evidence_directory=evidence_directory,
        web_origin=os.getenv("WEB_ORIGIN", "http://localhost:3000"),
        internal_api_token=os.getenv("FORESTPROOF_INTERNAL_API_TOKEN"),
        copernicus_catalog_enabled=os.getenv("FORESTPROOF_COPERNICUS_CATALOG_ENABLED", "false").lower() == "true",
        demo_evidence_uploads_enabled=os.getenv("FORESTPROOF_DEMO_EVIDENCE_UPLOADS_ENABLED", "false").lower() == "true",
        owner_subject=os.getenv("FORESTPROOF_OWNER_SUBJECT") or ("owner" if mode == "live" else None),
        owner_rehearsal_inbox_path=Path(rehearsal_inbox) if rehearsal_inbox else None,
        demo_database_path=demo_database,
        owner_auth_enabled=(mode == "live" and os.getenv("FORESTPROOF_OWNER_AUTH_ENABLED", "false").lower() == "true"),
        owner_auth_database_path=Path(os.getenv("FORESTPROOF_OWNER_AUTH_SQLITE_PATH", root / "data" / "private" / "owner-auth.sqlite3")),
        owner_password_verifier=os.getenv("FORESTPROOF_OWNER_PASSWORD_VERIFIER"),
        owner_session_pepper=os.getenv("FORESTPROOF_OWNER_SESSION_PEPPER"),
        live_enabled=(mode == "live" and os.getenv("FORESTPROOF_LIVE_ENABLED", "false").lower() == "true"),
        live_case_store_enabled=(mode == "live" and os.getenv("FORESTPROOF_LIVE_CASE_STORE_ENABLED", "false").lower() == "true"),
        live_import_enabled=(mode == "live" and os.getenv("FORESTPROOF_LIVE_IMPORT_ENABLED", "false").lower() == "true"),
        live_worker_database_path=Path(os.getenv("FORESTPROOF_LIVE_WORKER_SQLITE_PATH", root / "data" / "private" / "live-worker.sqlite3")),
        live_source_policy_database_path=Path(os.getenv("FORESTPROOF_LIVE_POLICY_SQLITE_PATH", root / "data" / "private" / "live-source-policy.sqlite3")),
        demo_evidence_directory=demo_evidence_directory,
    )
