# Owner authentication foundation

## Status

This is the owner-identity foundation and a same-origin sign-in integration candidate in the Operation Living Earth stack. The backend foundation is in draft PR #71; the web integration is in draft [PR #72](https://github.com/thegodmustwin/forestproof/pull/72); draft [PR #73](https://github.com/thegodmustwin/forestproof/pull/73) adds the first empty LIVE case store; and draft [PR #74](https://github.com/thegodmustwin/forestproof/pull/74) adds encrypted recovery tooling on top. All are unmerged and undeployed. The default application remains `demo`; production credentials have not been provisioned. When the separate case-store flag and owner authentication are explicitly enabled together, the API can create an isolated, empty single-owner SQLite workspace. This does not enable a source or expose synthetic records.

The purpose is to establish a small, single-owner identity and storage boundary before connecting any genuine case records. It is not multi-user identity, organizational tenancy, a feed credential, or a launch-ready security system. The store cannot yet import observations or retain evidence uploads. Draft #74 provides a separate manual encrypted recovery tool, not backup automation or independent recovery evidence; therefore an enabled store is empty and not safe for production use.

## Request path

The intended hosted request path is:

```text
owner's browser
  → `/owner/sign-in` and same-origin `/api/owner/session/*` routes
  → server-side proxy (keeps the API service token out of browser code)
  → private API request with server-side service token
  → owner password verifier and session checks
  → (candidate) isolated LIVE owner case store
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

### Local, one-time secret provisioning

`services/api/app/provision_owner.py` creates private deployment secret files without exposing the generated values:

```bash
cd /path/to/forestproof/services/api
python -m app.provision_owner --directory /absolute/private/path
```

Use this only in an interactive Linux terminal on the host that will keep the files. The command asks for a new owner password twice with terminal echo disabled. Passwords must be at least 14 characters. It writes two new, non-overwriting files in a directory owned by the current Linux account and restricted to mode `0700`: `api-secrets.env` and `web-secrets.env`, each mode `0600`. The API file contains the scrypt verifier, a random session pepper, and a random web-to-API token; the web file contains only that same web-to-API token. It prints paths and success status, never secret values. It refuses Windows, noninteractive input, symbolic-link paths, insecure existing directories, and existing output files.

This creates credentials only. It deliberately does not set `FORESTPROOF_MODE`, `FORESTPROOF_OWNER_AUTH_ENABLED`, `FORESTPROOF_LIVE_ENABLED`, or `FORESTPROOF_LIVE_CASE_STORE_ENABLED`; it does not create a case database, activate a source, configure an import, or make the site public. The deployer's process manager still needs to load the API and web files into the correct server-side processes after the runtime architecture, file ownership, TLS, storage paths, and recovery procedure are reviewed. Keep both files out of Git and ordinary backups; incorporate them into the approved encrypted secret-recovery plan before enabling owner access.

## DEMO and LIVE separation

The owner-auth database must be a distinct file from both the LIVE case database and the DEMO database. The #73 `Store` initializes LIVE storage only when `FORESTPROOF_MODE=live`, owner authentication is configured, and the separate `FORESTPROOF_LIVE_CASE_STORE_ENABLED=true` flag is set. That flag defaults off and is independent of `FORESTPROOF_LIVE_ENABLED`; it does not authorize provider retrieval, publication, or external requests. The dedicated SQLite file carries a ForestProof application ID and schema version, rejects unmarked existing databases and path aliases to DEMO/auth storage, applies private POSIX directory/file modes, and never seeds DEMO records. LIVE routes return empty source/area/legal projections, not synthetic fixture data. Candidate tests exercise the authenticated empty-store API, no-store behavior, and the block on case creation without a dedicated verified LIVE receipt.

These guards are intentionally incomplete for launch: there is no observation import, source-policy/receipt bridge, LIVE evidence upload, reviewable migration tool, access review, export policy, or independently controlled restore. Draft #74 adds a manual Linux recovery bundle covering the case store, owner-auth store, queue/receipt ledger, policy history, private evidence, provisioned API/web secret files, and secret-free runtime snapshot. It does not run on a host, transfer a bundle, activate a service, or prove independent recovery. An enabled store is empty. Do not enable it on a host until credential provisioning, policy-bound import, the recovery procedure, HTTPS deployment, and the complete request path have been reviewed together.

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
- `FORESTPROOF_LIVE_ENABLED`, which remains false by default and does not activate a provider
- `FORESTPROOF_LIVE_CASE_STORE_ENABLED`, a separate false-by-default gate for the empty owner-only case store; it does not enable import, evidence upload, backups, or public publication

No actual values belong in Git, screenshots, logs, chat, or a browser bundle. The provisioning helper creates private secret files but does not enroll or activate them. Do not load the files in a host process until the web proxy, LIVE storage, recovery, HTTPS deployment, and complete request path have been reviewed together. A committed example file must contain placeholders/comments only.

## Verification and remaining work

The #71 API suite verifies secure cookie attributes; generic login failures; password redaction; exact origin/CSRF behavior; logout revocation; idle expiry; rate limiting; append-only audit; hashed session/client identifiers; POSIX file modes; owner-auth path separation; and LIVE fail-closed behavior. One dedicated test uses real scrypt; flow tests use deterministic test-only password verification so the suite remains practical. The #73 candidate adds checks for isolated LIVE initialization, empty/no-DEMO projections, owner-only API behavior, private no-store responses, path-alias and hard-link rejection, and refusal to adopt an unmarked or incorrectly permissioned database. Python 3.12 compileall, `git diff --check`, and the corrected focused fixture test passed locally. The full Windows API suite passed before the POSIX-only fixture adjustment; a repeat was stopped at 40% due to laptop slowness. Initial hosted run [48775437037](https://github.com/thegodmustwin/forestproof/actions/runs/48775437037) found a default permission issue in the POSIX fixture; corrected run [48777832593](https://github.com/thegodmustwin/forestproof/actions/runs/48777832593) passed all six jobs, including the full Linux API suite and POSIX checks.

The web proxy and owner sign-in interface are implemented in #72. On commit `9ca135c`, all six jobs passed in [hosted workflow run 48763599863](https://github.com/thegodmustwin/forestproof/actions/runs/48763599863), including Node 20/24 tests, typecheck, production build, browser smoke, API tests, and public geographic checks. The browser smoke used synthetic states, not real credentials. The #73 store candidate still has no observation import, evidence upload, deployment, or real source policy. Its provisioning helper writes split private API/web secret files but does not configure or enable them. Windows-focused tests passed for noninteractive refusal, password mismatch and redaction; hosted run [48781259464](https://github.com/thegodmustwin/forestproof/actions/runs/48781259464) passed all six jobs, including the Linux-only permission, symlink, non-overwrite, partial-write and Unicode-password cases. Draft #74 supplies the manual encrypted recovery tool; on Windows, its focused suite ran 15 tests, seven passed and eight Linux-only restore cases skipped. Initial hosted run [48790765552](https://github.com/thegodmustwin/forestproof/actions/runs/48790765552) exposed an incomplete queue fixture; six recovery tests errored before bundle creation while the other six jobs passed. The fixture now matches the application schema; corrected Linux CI is pending the next push. Next: implement policy-bound manual import and prove an off-host restore with a configured service. Source qualification and permission remain separate launch gates.
