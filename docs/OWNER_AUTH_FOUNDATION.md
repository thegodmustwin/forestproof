# Owner authentication foundation

## Status

This is the owner-identity foundation and a same-origin sign-in integration candidate in the Operation Living Earth stack. The backend foundation is in draft PR #71; the web integration is in draft [PR #72](https://github.com/thegodmustwin/forestproof/pull/72) on top of #71. Both are unmerged and undeployed. The default application remains `demo`; no production credentials have been provisioned, and no LIVE case store, LIVE evidence store, recovery integration, or deployment is included. A valid owner login does not expose case data: the LIVE case routes still fail closed with HTTP 503.

The purpose of this slice is to establish a small, single-owner identity boundary before connecting any genuine case records. It is not multi-user identity, organizational tenancy, a feed credential, or a launch-ready security system.

## Request path

The intended hosted request path is:

```text
owner's browser
  → `/owner/sign-in` and same-origin `/api/owner/session/*` routes
  → server-side proxy (keeps the API service token out of browser code)
  → private API request with server-side service token
  → owner password verifier and session checks
  → (future) isolated LIVE case/evidence store
```

The API exposes these candidate routes:

- `POST /api/v1/owner/session/login` checks one configured username and password, then issues a browser cookie.
- `GET /api/v1/owner/session` returns the authenticated owner subject, a CSRF token, and the absolute expiry.
- `POST /api/v1/owner/session/logout` requires the session, exact HTTPS origin, and CSRF token, then revokes the session.

Every candidate login/session route also requires the existing private web-to-API service token. The token is not a human password and must never be sent to browser JavaScript. The #72 web proxy keeps it server-side and rejects browser-supplied copies. Browser code calls only a same-origin proxy; direct browser-to-API authentication is not the design.

The #72 candidate implements this web path. It accepts only bounded `{username,password}` JSON, checks the exact configured HTTPS origin for state-changing requests, forwards only the required owner cookie and CSRF header, validates the API's session payload and cookie attributes, and returns generic sanitized errors. The service token is read only on the server. The sign-in page also states that identity confirmation alone does not grant LIVE case access. The ordinary `/api/forestproof/*` proxy remains unavailable in LIVE mode.

## Credential and session handling

- A one-owner scrypt verifier is configured out of band. Passwords are not stored in the session database. Hashing uses scrypt `N=32768`, `r=8`, `p=1`, a random 16-byte salt, and a 32-byte derived value.
- The server issues a random, opaque session cookie. SQLite stores only an HMAC digest of the cookie, not the cookie value. A separate HMAC pepper is required and must remain server-side.
- The cookie is host-only, `Secure`, `HttpOnly`, `SameSite=Strict`, and scoped to `/`. Session lifetime is 12 hours absolute and 30 minutes idle.
- State-changing requests require an exact configured HTTPS `Origin` and an HMAC-derived CSRF token. Safe `GET`, `HEAD`, and `OPTIONS` requests do not require CSRF proof.
- Login failures use a generic message. Payload validation errors are sanitized so a too-short password or extra body field is not reflected into an API response. Owner-session responses use `Cache-Control: no-store`.
- Login throttling tracks an HMAC of the client address, not the address itself: five failed attempts in the current 15-minute window start a 30-second cooldown, with exponential increases up to 15 minutes. This API currently receives the direct ASGI peer address; a future proxy deployment must set a trustworthy network boundary and assess how client addresses are represented.
- Authentication audit events are append-only at the SQLite trigger layer. They store action/reason, the owner subject when applicable, a keyed client identifier, and a UTC time; they do not store passwords, cookies, CSRF tokens, or raw client addresses.
- On POSIX hosts, the dedicated auth directory is set to mode `0700` and the database file is created with mode `0600` before schema writes. The deployment host is Linux. Windows ACL protection is not configured by this code.

## DEMO and LIVE separation

The owner-auth database must be a distinct file from both the LIVE case database and the DEMO database. Startup rejects a LIVE/DEMO case-path alias when owner auth is configured. The current `Store` does not initialize storage in LIVE mode, and it never falls back to the DEMO SQLite file. Tests verify that a valid session cannot read the synthetic monitoring area, source list, observations, cases, legal context, outcome graph, or operations projection through LIVE routes.

These guards are intentionally incomplete for launch: there is no LIVE case/evidence repository, database migration, evidence-object storage, access review, export policy, encrypted backup integration, or independently controlled restore for this new store. Keep `FORESTPROOF_LIVE_ENABLED=false`; even if mistakenly set true, case routes still return unavailable because the LIVE store is not implemented.

## Configuration names

The candidate API reads these server-side environment variables:

- `FORESTPROOF_MODE=live`
- `FORESTPROOF_OWNER_AUTH_ENABLED=true`
- `FORESTPROOF_OWNER_AUTH_SQLITE_PATH` for the private auth database
- `FORESTPROOF_OWNER_PASSWORD_VERIFIER` for the scrypt verifier
- `FORESTPROOF_OWNER_SESSION_PEPPER` for keyed session/client hashes
- `FORESTPROOF_OWNER_SUBJECT` for the pseudonymous audit subject (defaults to `owner` only in LIVE mode)
- `FORESTPROOF_INTERNAL_API_TOKEN` for the private web-to-API boundary
- `WEB_ORIGIN` for the exact production HTTPS origin
- `FORESTPROOF_LIVE_SQLITE_PATH` and `FORESTPROOF_LIVE_EVIDENCE_PATH` for separate future LIVE storage paths
- `FORESTPROOF_LIVE_ENABLED`, which is false by default and does not activate a store in this candidate

No actual values belong in Git, screenshots, logs, chat, or a browser bundle. Neither candidate includes a credential enrollment or secret-generation utility. Do not enable the variables on a host until credential provisioning, the web proxy, LIVE storage, recovery, HTTPS deployment, and the complete request path have been reviewed together. A committed example file must contain placeholders/comments only.

## Verification and remaining work

The API suite verifies secure cookie attributes; generic login failures; password redaction; exact origin/CSRF behavior; logout revocation; idle expiry; rate limiting; append-only audit; hashed session/client identifiers; POSIX file modes; owner-auth path separation; and LIVE fail-closed behavior. One dedicated test uses real scrypt; flow tests use deterministic test-only password verification so the suite remains practical.

The web proxy and owner sign-in interface are implemented in #72. On commit `9ca135c`, all six jobs passed in [hosted workflow run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863), including Node 20/24 tests, typecheck, production build, browser smoke, API tests, and public geographic checks. The browser smoke exercised disabled and synthetic signed-in states at desktop, mobile, and 320 px widths; it did not use real credentials or enable a LIVE case store. Next, add safe owner-only secret provisioning; implement isolated LIVE case/evidence persistence and migrations; extend encrypted backup/restore to those stores; and verify production HTTPS, session revocation, and independent recovery. Only then can one genuine, source-cleared observation enter the owner workflow. Source qualification and permission are still separate launch gates.
