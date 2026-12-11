from __future__ import annotations

import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError

from .config import get_settings
from .demo_data import DEMO_AREA, DEMO_ORGANIZATION_ID, DEMO_SOURCES
from .models import ActionCreate, AssignmentCreate, CaseCreate, EvidenceCreate, FollowUpCreate, OwnerLoginPayload, StatusTransition
from .owner_access import InternalAccessNotConfigured, valid_internal_token, valid_owner_subject
from .owner_receipt_rehearsal import resolve_rehearsal_receipt
from .owner_sessions import (
    COOKIE_NAME,
    CsrfRejected,
    InvalidCredentials,
    LoginRateLimited,
    OriginRejected,
    OwnerAuthConfigurationError,
    OwnerAuthService,
)
from .live_import import LiveImportError, LiveImportRequest, LiveImportService
from .providers.copernicus_stac import CatalogUnavailable, CopernicusCatalog
from .providers.gfw import status as gfw_status
from .source_provenance import demo_source_provenance
from .store import Store
from services.worker.trusted_validators import configured_live_source_validators


settings = get_settings()
store = Store(settings)
copernicus_catalog = CopernicusCatalog()
LIVE_OWNER_ORGANIZATION_ID = "forestproof-live-owner"
# No production provider adapter has qualified yet. An empty registry keeps
# LIVE imports closed until a version-pinned validator is implemented in code.
trusted_live_validators = configured_live_source_validators()


def _owner_auth_service() -> OwnerAuthService:
    if settings.mode != "live" or not settings.owner_auth_enabled:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Production owner authentication is disabled")
    if (
        settings.owner_auth_database_path is None
        or not settings.owner_password_verifier
        or not settings.owner_session_pepper
        or not settings.owner_subject
        or not settings.internal_api_token
    ):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Production owner authentication is not configured")
    try:
        return OwnerAuthService(
            settings.owner_auth_database_path,
            case_database=settings.database_path,
            demo_database=settings.demo_database_path or settings.database_path,
            subject=settings.owner_subject,
            password_verifier=settings.owner_password_verifier,
            pepper=settings.owner_session_pepper,
            trusted_origin=settings.web_origin,
        )
    except OwnerAuthConfigurationError:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Production owner authentication configuration is invalid") from None


def _require_internal_service_token(request: Request) -> None:
    supplied = request.headers.getlist("x-forestproof-internal-token")
    try:
        valid = valid_internal_token(
            settings.internal_api_token,
            supplied[0] if len(supplied) == 1 else None,
        )
    except InternalAccessNotConfigured:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The internal API boundary is not configured") from None
    if not valid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner authentication required")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.mode == "live" and settings.owner_auth_enabled:
        _owner_auth_service().prepare()
    store.prepare()
    yield


app = FastAPI(
    title="ForestProof API",
    version="0.1.0",
    description=(
        "Evidence-first environmental case workflow. Observations are not legal conclusions; "
        "enforcement and authorisation decisions stay with authorised human reviewers."
    ),
    lifespan=lifespan,
)
allowed_origins = [settings.web_origin]
if settings.mode == "demo":
    # Both names are normal loopback origins during local testing; production
    # does not inherit this convenience allowlist.
    allowed_origins.extend(["http://localhost:3000", "http://127.0.0.1:3000"])
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(set(allowed_origins)),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Organization-ID"],
)


@app.middleware("http")
async def prevent_owner_session_caching(request: Request, call_next):
    response = await call_next(request)
    if settings.mode == "live" and request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
    elif request.url.path in {
        "/api/v1/owner/session/login",
        "/api/v1/owner/session",
        "/api/v1/owner/session/logout",
    }:
        response.headers["Cache-Control"] = "no-store"
    return response


def organization_id(
    request: Request,
    x_organization_id: Annotated[str | None, Header()] = None,
    x_forestproof_internal_token: Annotated[list[str] | None, Header()] = None,
    x_forestproof_owner_subject: Annotated[list[str] | None, Header()] = None,
    x_forestproof_require_owner_demo: Annotated[str | None, Header()] = None,
) -> str:
    """Constrain requests to the synthetic DEMO tenant or the one LIVE owner.

    A caller-supplied tenant header is never an authentication mechanism. Rather
    than pretending the header provides multi-tenant security, non-demo mode is
    fail-closed and demo mode only exposes the seeded demo organization.
    """
    if x_forestproof_require_owner_demo is not None and (
        x_forestproof_require_owner_demo != "1" or settings.mode != "owner_demo"
    ):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Owner demo API mode is not active")
    if settings.mode == "owner_demo":
        try:
            token = x_forestproof_internal_token[0] if x_forestproof_internal_token and len(x_forestproof_internal_token) == 1 else None
            subject = x_forestproof_owner_subject[0] if x_forestproof_owner_subject and len(x_forestproof_owner_subject) == 1 else None
            authorized = valid_internal_token(settings.internal_api_token, token)
            identified = valid_owner_subject(settings.owner_subject, subject)
        except InternalAccessNotConfigured:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="Owner demo access is not configured") from None
        if not authorized or not identified:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner authentication required")
    elif settings.mode == "live":
        service = _owner_auth_service()
        _require_internal_service_token(request)
        try:
            session = service.authenticate(
                request.cookies.get(COOKIE_NAME),
                method=request.method,
                origin=request.headers.get("origin"),
                csrf_token=request.headers.get("x-csrf-token"),
            )
        except OriginRejected:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Request origin is not trusted") from None
        except CsrfRejected:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="A valid CSRF token is required") from None
        if session is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner authentication required")
        request.state.owner_subject = session.subject
        if not settings.live_case_store_enabled:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="The LIVE owner case store is disabled")
        return LIVE_OWNER_ORGANIZATION_ID
    elif settings.mode != "demo":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured. Live or multi-organization operation is disabled.",
        )
    if x_organization_id and x_organization_id != DEMO_ORGANIZATION_ID:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the seeded demo organization is available in demo mode")
    return DEMO_ORGANIZATION_ID


Org = Annotated[str, Depends(organization_id)]


def recorded_actor(provided: str) -> str:
    """Use the subject required by the owner-demo authorization dependency."""
    if settings.mode in {"owner_demo", "live"}:
        # The authorization dependency has already validated the configured subject.
        assert settings.owner_subject is not None
        return settings.owner_subject
    return provided


@app.post("/api/v1/owner/session/login")
async def owner_login(request: Request, response: Response) -> dict[str, str]:
    """Create an owner session only in LIVE mode; never enable LIVE case storage."""
    service = _owner_auth_service()
    _require_internal_service_token(request)
    try:
        payload = OwnerLoginPayload.model_validate(await request.json())
    except (ValidationError, ValueError):
        # Framework validation payloads contain submitted input values. Keep
        # this route's error generic so a malformed password is never echoed.
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Owner login payload is invalid") from None
    try:
        session = service.login(
            payload.username,
            payload.password.get_secret_value(),
            origin=request.headers.get("origin"),
            client_address=request.client.host if request.client else None,
        )
    except OriginRejected:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Request origin is not trusted") from None
    except LoginRateLimited as error:
        response.headers["Retry-After"] = str(error.retry_after_seconds)
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                            detail="Login attempts are temporarily limited",
                            headers={"Retry-After": str(error.retry_after_seconds)}) from None
    except InvalidCredentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Username or password is incorrect") from None
    response.set_cookie(
        key=COOKIE_NAME,
        value=session.cookie_token,
        max_age=12 * 60 * 60,
        path="/",
        secure=True,
        httponly=True,
        samesite="strict",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"subject": session.subject, "csrf_token": session.csrf_token, "expires_at": session.expires_at}


@app.get("/api/v1/owner/session")
def owner_session(request: Request, response: Response) -> dict[str, str]:
    service = _owner_auth_service()
    _require_internal_service_token(request)
    session = service.authenticate(request.cookies.get(COOKIE_NAME))
    if session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner authentication required")
    response.headers["Cache-Control"] = "no-store"
    return {"subject": session.subject, "csrf_token": session.csrf_token, "expires_at": session.expires_at}


@app.post("/api/v1/owner/session/logout")
def owner_logout(request: Request, response: Response) -> dict[str, str]:
    service = _owner_auth_service()
    _require_internal_service_token(request)
    try:
        logged_out = service.logout(
            request.cookies.get(COOKIE_NAME),
            origin=request.headers.get("origin"),
            csrf_token=request.headers.get("x-csrf-token"),
            client_address=request.client.host if request.client else None,
        )
    except OriginRejected:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Request origin is not trusted") from None
    except CsrfRejected:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="A valid CSRF token is required") from None
    if not logged_out:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Owner authentication required")
    response.delete_cookie(key=COOKIE_NAME, path="/", secure=True, httponly=True, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return {"status": "signed_out"}


def ensure_case_access(case_id: str, organization: str) -> None:
    store.assert_case_access(case_id, organization)


def with_source_provenance(observation: dict[str, Any]) -> dict[str, Any]:
    """Expose fixture provenance in DEMO and receipt-verified provenance in LIVE."""
    if settings.mode == "live":
        try:
            provenance = LiveImportService(settings, store, validators=trusted_live_validators).source_provenance(observation)
        except LiveImportError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Verified LIVE source provenance is unavailable.",
            ) from None
        return {**observation, "source_provenance": provenance}
    try:
        provenance = demo_source_provenance(observation)
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Observation source provenance is unavailable") from None
    return {**observation, "source_provenance": provenance}


def with_observation_details(observation: dict[str, Any]) -> dict[str, Any]:
    detail = with_source_provenance(observation)
    inbox = settings.owner_rehearsal_inbox_path
    if settings.mode == "owner_demo" and inbox is not None:
        try:
            receipt = resolve_rehearsal_receipt(inbox, observation)
        except (OSError, ValueError, sqlite3.Error):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                                detail="Synthetic rehearsal receipt is unavailable") from None
        if receipt is not None:
            detail["rehearsal_receipt"] = receipt
    return detail


def as_iso(value: datetime | None) -> str | None:
    return value.isoformat().replace("+00:00", "Z") if value else None


@app.get("/api/v1/health")
def health() -> dict[str, Any]:
    live_case_store_ready = bool(settings.mode == "live" and settings.live_case_store_enabled and settings.owner_auth_enabled)
    notice = "Owner case storage is available; no source is approved and acquisition and public publication remain disabled." if live_case_store_ready else (
        "LIVE operations are unavailable until owner authentication and the isolated owner case store are enabled."
        if settings.mode == "live" else "Demo mode contains deterministic synthetic data only."
    )
    return {
        "status": "ok",
        "mode": settings.mode.upper(),
        "database": "sqlite-owner-case-store" if live_case_store_ready else ("disabled" if settings.mode == "live" else "sqlite-development-adapter"),
        "production_database_target": "PostgreSQL + PostGIS",
        "owner_case_store": "ENABLED" if live_case_store_ready else "DISABLED",
        "source_acquisition": "DISABLED",
        "public_live_projection": "DISABLED",
        "notice": notice,
    }


@app.get("/api/v1/monitoring-areas")
def monitoring_areas(_: Org) -> list[dict[str, Any]]:
    if settings.mode == "live":
        return []
    return [DEMO_AREA]


@app.get("/api/v1/sources")
def sources(_: Org) -> dict[str, Any]:
    if settings.mode == "live":
        return {
            "sources": [],
            "provider_health": [],
            "status": "NO_APPROVED_SOURCE",
            "notice": "No live source policy is approved or active. No provider request was made.",
        }
    live = gfw_status()
    return {
        "sources": DEMO_SOURCES,
        "provider_health": [
            {
                "provider": live.provider,
                "operational_status": live.operational_status,
                "configured": live.configured,
                "tile_template": live.tile_template,
                "notice": live.notice,
            }
        ],
    }


@app.get("/api/v1/context/copernicus-scenes")
def copernicus_scenes(response: Response, _: Org) -> dict[str, Any]:
    """Opt-in, owner-demo-only scene context; not live forest alerts."""
    response.headers["Cache-Control"] = "no-store"
    if settings.mode != "owner_demo" or not settings.copernicus_catalog_enabled:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Satellite scene lookup is not enabled")
    try:
        return copernicus_catalog.latest()
    except CatalogUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Satellite scene lookup is temporarily unavailable") from None


@app.get("/api/v1/observations")
def observations(organization: Org, source_id: str | None = None) -> dict[str, Any]:
    return {
        "items": [with_source_provenance(item) for item in store.list_observations(organization, source_id)],
        "mode": settings.mode.upper(),
        "disclaimer": "An observation is not an incident finding, permit determination, or allegation of wrongdoing.",
    }


@app.get("/api/v1/observations/{observation_id}")
def observation(observation_id: str, organization: Org) -> dict[str, Any]:
    return with_observation_details(store.get_observation(organization, observation_id))


@app.post("/api/v1/ingestion/demo", status_code=status.HTTP_201_CREATED)
def ingest_demo(_: Org) -> dict[str, Any]:
    if settings.mode not in {"demo", "owner_demo"}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Demo ingestion is disabled outside DEMO mode")
    return {"inserted": store.seed_demo_observations(), "mode": "DEMO", "notice": "Fixtures are idempotent synthetic observations."}


@app.post("/api/v1/ingestion/live/gfw", status_code=status.HTTP_409_CONFLICT)
def ingest_live_gfw(_: Org) -> dict[str, Any]:
    live = gfw_status()
    return {
        "status": "NOT_STARTED",
        "provider": live.provider,
        "reason": live.notice,
        "required_before_activation": [
            "Approved server-side credential", "Documented licensed area of interest", "Dataset/version selection",
            "Retention and attribution policy", "Integration test with preserved original metadata",
        ],
    }


@app.post("/api/v1/ingestion/live/import")
def import_live_worker_job(payload: LiveImportRequest, response: Response, organization: Org) -> dict[str, Any]:
    """Import one completed provider job; all source evidence is server-resolved."""
    if settings.mode != "live" or organization != LIVE_OWNER_ORGANIZATION_ID:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Policy-bound LIVE import is unavailable")
    try:
        observation, inserted = LiveImportService(settings, store, validators=trusted_live_validators).import_job(
            payload.worker_job_id,
            actor=recorded_actor("owner"),
        )
        response.status_code = status.HTTP_201_CREATED if inserted else status.HTTP_200_OK
        return {
            "status": "IMPORTED" if inserted else "ALREADY_IMPORTED",
            "observation": with_source_provenance(observation),
        }
    except LiveImportError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None


@app.post("/api/v1/cases", status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, organization: Org) -> dict[str, Any]:
    if settings.mode == "live":
        # An observation must resolve through the import ledger, worker result,
        # immutable receipt and exact reviewed source policy before it can become a case.
        with_observation_details(store.get_observation(organization, payload.observation_id))
    if settings.mode == "owner_demo" and settings.owner_rehearsal_inbox_path is not None:
        with_observation_details(store.get_observation(organization, payload.observation_id))
    return store.create_case(organization, payload.observation_id, payload.title, payload.owner_organization,
                             payload.reviewer, actor=settings.owner_subject if settings.mode in {"owner_demo", "live"} else None)


@app.get("/api/v1/cases")
def cases(organization: Org) -> dict[str, Any]:
    return {"items": store.list_cases(organization)}


@app.get("/api/v1/cases/{case_id}")
def case(case_id: str, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    result = store.get_case(case_id)
    result["observation"] = with_observation_details(result["observation"])
    return result


@app.post("/api/v1/cases/{case_id}/transitions")
def transition_case(case_id: str, payload: StatusTransition, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    return store.transition_case(case_id, payload.to_status, recorded_actor(payload.actor), payload.note)


@app.post("/api/v1/cases/{case_id}/assignments", status_code=status.HTTP_201_CREATED)
def assign_case(case_id: str, payload: AssignmentCreate, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    if settings.mode == "live":
        if payload.assignee != settings.owner_subject:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail="The initial LIVE workspace supports assignment only to its configured owner")
        return store.assign_case(case_id, settings.owner_subject or "owner", "OWNER_REVIEWER", settings.owner_subject or "owner")
    return store.assign_case(case_id, payload.assignee, payload.role, recorded_actor(payload.actor))


@app.post("/api/v1/cases/{case_id}/actions", status_code=status.HTTP_201_CREATED)
def record_action(case_id: str, payload: ActionCreate, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    return store.record_action(case_id, payload.action_type, payload.summary, recorded_actor(payload.actor), as_iso(payload.occurred_at))


@app.post("/api/v1/cases/{case_id}/follow-ups", status_code=status.HTTP_201_CREATED)
def record_follow_up(case_id: str, payload: FollowUpCreate, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    return store.record_follow_up(case_id, payload.assessment, payload.summary, recorded_actor(payload.actor), as_iso(payload.observed_at))


@app.post("/api/v1/cases/{case_id}/evidence", status_code=status.HTTP_201_CREATED)
def attach_evidence(case_id: str, payload: EvidenceCreate, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    if settings.mode != "demo" or not settings.demo_evidence_uploads_enabled:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Evidence uploads are disabled")
    return store.attach_evidence(case_id, payload.file_name, payload.media_type, payload.content_base64,
                                 payload.source_description, payload.actor, as_iso(payload.observed_at))


@app.get("/api/v1/cases/{case_id}/dossier")
def dossier(case_id: str, organization: Org) -> dict[str, Any]:
    ensure_case_access(case_id, organization)
    result = store.dossier(case_id)
    result["case"]["observation"] = with_observation_details(result["case"]["observation"])
    return result


@app.get("/api/v1/outcome-graph")
def outcome_graph(organization: Org) -> dict[str, Any]:
    return store.outcome_graph(organization)


@app.get("/api/v1/legal-context")
def legal_context(_: Org) -> dict[str, Any]:
    if settings.mode == "live":
        return {
            "items": [],
            "status": "NO_VERIFIED_LEGAL_SOURCE_CONFIGURED",
            "rule": "A satellite observation or missing permit record is not a legal finding.",
        }
    return {
        "items": [
            {
                "id": "legal-demo-review-gate",
                "status": "NO_VERIFIED_LEGAL_SOURCE_CONFIGURED",
                "title": "Human legal-review gate",
                "notice": "No court order, permit, restriction, or legal conclusion is loaded in the P0 demo. Add only source-linked, versioned documents reviewed by an authorised human.",
            }
        ],
        "rule": "A press report or unverified upload must not be surfaced as controlling law.",
    }


@app.get("/api/v1/operations")
def operations(organization: Org) -> dict[str, Any]:
    case_items = store.list_cases(organization)
    if settings.mode == "live":
        return {
            "case_counts": {state: sum(item["status"] == state for item in case_items) for state in [
                "NEW", "UNDER_REVIEW", "FIELD_VERIFICATION", "ACTION_RECORDED", "FOLLOW_UP", "CLOSED", "REOPENED"
            ]},
            "open_case_count": sum(item["status"] != "CLOSED" for item in case_items),
            "source_acquisition": "DISABLED",
            "approved_source_count": 0,
            "notice": "Counts describe owner workflow records only. No live source, public projection, or environmental outcome is active.",
        }
    return {
        "case_counts": {state: sum(item["status"] == state for item in case_items) for state in [
            "NEW", "UNDER_REVIEW", "FIELD_VERIFICATION", "ACTION_RECORDED", "FOLLOW_UP", "CLOSED", "REOPENED"
        ]},
        "open_case_count": sum(item["status"] != "CLOSED" for item in case_items),
        "provider_health": [gfw_status().__dict__],
        "notice": "Operational metrics describe workflow records, not evidence of environmental impact.",
    }
