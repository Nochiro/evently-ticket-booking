# Phase 7 production checkpoint and Render runbook

13 December 2026. Approved baseline `549be5184e8d897532f91c0879058161a8fa6e06`.
Features frozen. The owner successfully deployed
`c06f638ef7cd1b21edcb3bf231d3645ab8043900` to
<https://evently-ticket-booking.onrender.com>. The original local checkpoint below
is historical; final submission preparation is now authorized. No further push,
deployment or production data mutation is authorized by that preparation request.

## Successful deployment and troubleshooting outcome

Owner-confirmed cause: `EVENTLY_INITIALIZE_DATABASE` failed the exact SQL database
name acknowledgement (`CONFIG_INITIALIZE_DATABASE`). The Render database resource
label and actual SQL database name need not match. Correct the acknowledgement
privately; do not weaken target validation or print connection URLs. The internal
URL still uses the `postgresql+psycopg://` driver and `PGSSLMODE=require`.
`EVENTLY_CORS_ORIGINS` remains an exact HTTPS-origin JSON array. No EmailStr or
Render-specific email-validator incompatibility was reproduced.

The diagnostic fix preserves strict validation and emits only allowlisted stage/
field codes. Genuine RED commits `e5a83ef` and `1bf7a3d` precede GREEN `c06f638`.
The focused diagnostic gate passed 172 tests; this overlaps the final full suite
and is not added to its count. No raw exception, secret or database URL is logged.

Final read-only Edge 159.0.4402.55 verification on 13 December 2026 passed public
login/registration rendering and login-page reload, with no page errors or TLS
exception. GET probes verified live/ready 200, login/register/bookings shells 200,
hashed asset 200 with immutable cache, HTML no-cache/CSP, protected events/session
401, unknown API 404 and OpenAPI 200. This used GET/HEAD only and no production
data mutation. It does not verify authenticated live sessions or booking flows.
Hosted CI for this deployed commit passed:
[run 49116445358](https://github.com/Nochiro/evently-ticket-booking/actions/runs/49116445358).

**Outstanding operational action:** removal of all six temporary
`EVENTLY_INITIALIZE_*` / `EVENTLY_ADMIN_*` variables and subsequent redeployment
are not verified. The owner confirmed successful initialization but not cleanup.
Remove these in Render and redeploy only under separate owner authorization;
confirm retained records and sign-in privately. No values are included here.
The actual free-database expiry date also needs dashboard confirmation.

## Architecture and startup

HTTPS at Render -> one Docker web service (compiled React + FastAPI) -> existing
private PostgreSQL 17 in Singapore. [ADR-009](adr/009-single-origin-production.md)
records the design. No Node, Vite development server, Nginx or test dependencies in
the runtime. UID 10001; one Uvicorn process binds `0.0.0.0:$PORT` (default 10000).
The root `.dockerignore` allows only build inputs; local Compose is unchanged.
CI additionally builds the production image when this checkpoint is later pushed.

`python -m app.startup` validates production settings and optional initialization,
serializes migration/setup with a PostgreSQL advisory lock, applies Alembic head,
then executes Uvicorn. No listening port opens on migration/setup failure. Schema
and records persist in managed PostgreSQL, not the ephemeral image filesystem.
Each migration has its existing transaction semantics; setup uses the existing
service transactions and can resume after a partial completed initialization.
Repeated startup never resets data. Liveness is `/health/live`; readiness checks
connectivity and the actual migration head at `/health/ready`.

Only known React routes receive the shell on direct GET/HEAD. API, health and
missing static routes retain errors. HTML revalidates; hashed Vite assets cache
immutably for one year. SPA CSP, nosniff, frame denial and no-referrer headers apply.
Swagger/ReDoc remain accessible. Proxy headers are ignored and slash redirects
disabled: Secure cookie policy and CSRF trust come from settings/exact Origin,
never user-supplied forwarded headers. Render handles public HTTP-to-HTTPS/TLS.
No new authentication/CSRF secrets, refresh tokens or browser token storage.

## Render dashboard: execute only after checkpoint approval

1. New -> **Web Service** -> **Git Provider** -> connected
   `Nochiro/evently-ticket-booking`. Select **main** after the approved commit is
   published. Do not create another database.
2. Name **evently-ticket-booking**, language **Docker**, region **Singapore**,
   instance **Free**. Keep paid options/disks disabled. Review workspace usage and
   spending controls; do not authorize a paid resource or quota overage.
3. Root Directory: **leave blank** (repository root). Dockerfile Path:
   **`./Dockerfile.production`**. Docker Build Context Directory: **`.`**.
   Leave Docker Command empty; use the image CMD. No build/pre-deploy command.
4. Advanced -> Health Check Path **`/health/ready`**. Auto-Deploy **Off**.
   Keep manual deployment through initial live verification.
5. Add the permanent environment variables below. Use the actual assigned public
   HTTPS origin shown by Render, which may differ from the requested service name.
   If it changes, update the origin allowlist before testing browser login.
   If Render reveals the assigned URL only after service creation, temporarily use
   `EVENTLY_CORS_ORIGINS=[]` (deny all browser login/mutation origins), then replace
   it with the actual HTTPS origin and redeploy before live browser checks. Do not
   guess a hostname or disable CSRF to get through first startup.
6. Add temporary initialization variables below for the first deployment. The
   database acknowledgement is the actual SQL database name, not necessarily the
   Render resource label `evently-db`. Read it privately from database Info/URL.
7. Creating the web service starts its first deployment. Perform that action only
   after approval, publication and configuration review. For an existing failed
   service, choose **Manual Deploy -> Deploy a specific commit** with the approved
   full hash (or Deploy latest commit only after verifying main's exact hash).
8. Inspect deployment Logs privately. Expect the generic migration/initialization
   completion and Uvicorn startup, followed by a healthy service. Never paste raw
   credentials, environment screenshots, connection strings or full logs into chat.
9. After successful initialization, delete **all temporary variables** and use
   Save/redeploy (Auto-Deploy remains Off). Verify the catalogue and administrator
   still exist. Do not leave the bootstrap password in Render configuration.

| Permanent variable | Exact configuration |
|---|---|
| `EVENTLY_ENVIRONMENT` | `production` |
| `EVENTLY_DATABASE_URL` | Existing database's **internal** URL; replace only the `postgresql://` prefix with `postgresql+psycopg://` privately, preserving the rest byte-for-byte |
| `EVENTLY_JWT_SECRET` | Newly generated independent random secret, at least 32 bytes; use Render's Generate value or a trusted local password manager; never development/test material |
| `EVENTLY_CORS_ORIGINS` | JSON array containing only the assigned HTTPS origin, e.g. `["https://<actual-assigned-host>.onrender.com"]`; replace placeholder; no slash/path/wildcard |
| `PGSSLMODE` | `require` (TLS to Render's internal PostgreSQL, without URL-query overrides) |

Render sets `PORT`; no override is needed. The image sets its compiled frontend
path. JWT issuer/audience retain their existing defaults. No `VITE_*` API host,
cookie domain, CSRF secret or proxy-trust wildcard is required.

Use the internal URL from **existing `evently-db` -> Info -> Connections**. Preserve
encoded credentials, hostname, port and SQL database name. If the supplied value
contains a query, do not strip security options or relax validation: use the
separately displayed internal connection details privately and the TLS environment
setting above; investigate before deploying. Never use the external URL or open
external inbound PostgreSQL access. Same-account, same-region private networking
is required. Internal TLS uses self-signed certificates; `require` encrypts without
hostname/CA verification, a documented Render limitation. Actual Render connectivity
and TLS are pending live verification; local test PostgreSQL uses its isolated network.

| Temporary first-deployment variable | Value / safeguard |
|---|---|
| `EVENTLY_INITIALIZE_DATABASE` | Exact SQL database name from the internal URL |
| `EVENTLY_INITIALIZE_DEMO` | `1` |
| `EVENTLY_INITIALIZE_ADMIN` | `1` |
| `EVENTLY_ADMIN_NAME` | Owner-chosen administrator display name |
| `EVENTLY_ADMIN_EMAIL` | Owner-controlled unique email, not a registered customer |
| `EVENTLY_ADMIN_PASSWORD` | New unique strong password (8–128 characters), entered directly in Render |

Flags accept only `1` or absence; target acknowledgement and admin inputs validate
before migrations. Existing customer identities are never promoted. Existing admin
passwords are never changed by repeat setup, so initialization is not a password
reset tool. Bootstrap variables are removed from the Uvicorn environment, but the
platform/container configuration and any init parent retain configured values
until the owner deletes them and redeploys. Never share privileged credentials
publicly; reviewers register their own customers. This phase adds no reset API.

The seven existing fictional definitions and layouts are reused, with actual
booking/seat records and initial available counts **1, 24, 36, 0, 35, 1, 320**
(Stories, Orbit, Cinema, Listening, Jazz, Workshop, Festival). New production dates
are 19:00 IST, 62–69 days after initial setup; subsequent runs never move dates,
rebook cancelled seed history, replenish consumed places or overwrite metadata.
The old local demo CLI still refuses production. Only this explicitly acknowledged
startup path may initialize production. Remove flags after the first successful run.

## Failure and safe recovery

Urgent follow-up after the owner's Render deployment attempt: the original
configuration-stage log cannot
identify the failing value. No actual Render configuration was read; root cause
remains unconfirmed. All checks still fail closed. New logs expose only an
allowlisted code, never raw exceptions, validation inputs, URLs or credentials.

| Safe diagnostic code | Private configuration check |
|---|---|
| `CONFIG_PORT` | Render's PORT must be an integer in 1–65535 |
| `CONFIG_ENVIRONMENT` | Exact lowercase `production` |
| `CONFIG_CORS_ORIGINS_JSON` | Use JSON `["https://evently-ticket-booking.onrender.com"]`, including double quotes; a plain URL or unquoted list fails |
| `CONFIG_CORS_ORIGINS` | JSON array of exact HTTPS origins; no trailing slash/path, userinfo, whitespace, wildcard or invalid port |
| `CONFIG_DATABASE_URL` / `_FORMAT` / `_DRIVER` / `_TARGET` | Required parseable URL, exact `postgresql+psycopg` driver, explicit host and SQL database name |
| `CONFIG_DATABASE_URL_QUERY` | URL-query overrides remain forbidden; use private internal connection details and `PGSSLMODE=require`, without weakening validation |
| `CONFIG_JWT_SECRET` | Required independent random signing material with existing strength/production-key rules |
| `CONFIG_JWT_ISSUER` / `CONFIG_JWT_AUDIENCE` | Defaults or nonblank explicit values |
| `CONFIG_INITIALIZE_DEMO` / `CONFIG_INITIALIZE_ADMIN` | Exact `1` or remove after successful initialization; no `true`, quotes or spaces |
| `CONFIG_INITIALIZE_DATABASE` | Exact SQL database name from URL/Render Info, which can differ from resource label `evently-db`; no quotes/spaces |
| `CONFIG_ADMIN_NAME` / `CONFIG_ADMIN_EMAIL` / `CONFIG_ADMIN_PASSWORD` | Existing RegisterRequest constraints; password 8–128 characters; email must be an address, not a Markdown or mailto link |
| `CONFIG_ADMIN_VALIDATION` | Unexpected administrator schema setup failure; values remain hidden |
| `CONFIG_DATABASE_SETUP` | Non-network engine/dialect/Alembic metadata construction; inspect packaging privately |
| `CONFIG_FRONTEND_DIRECTORY` / `CONFIG_SETTINGS` | Invalid field or unexpected settings setup; image supplies frontend path |
| `STARTUP_MIGRATIONS` / `STARTUP_ADMIN_INITIALIZATION` / `STARTUP_DEMO_INITIALIZATION` | Later database/initialization stage, with the same fail-before-serve behavior |

`Database.__init__` creates an engine/pool and reads Alembic scripts without
connecting. Connectivity, TLS, current SQL identity and migration execution begin
in the migrations stage, so `PGSSLMODE` cannot explain the original configuration
label. Valid `admin@example.com` passes unchanged through local production startup.
No Render-specific EmailStr or driver compatibility defect has been reproduced.
Pydantic env-list JSON and Render resource/SQL-name differences are concrete
configuration-only checks, not a confirmed diagnosis. Do not enable settings debug
logging, dump the environment, relax guards or print validation exceptions.
References: [Pydantic environment JSON parsing](https://docs.pydantic.dev/latest/concepts/pydantic_settings/),
[Render resource versus SQL database name](https://render.com/docs/blueprint-spec).

T101 evidence: `e5a83ef` genuine RED reproduced missing `CONFIG_PORT`;
`1bf7a3d` preserved a second RED for unexpected admin validation labelled as
database setup. Final focused command (diagnostics, settings, startup, session,
authentication/privacy, admin CLI, demo and health): **172 passed**, no failures/
skips, 88.89s, one existing Starlette/HTTPX warning; Ruff check/format pass. An
initial import-order lint failure and both RED logs remain preserved. No frontend
or inventory algorithms changed; the expensive full Phase 7 matrix was not repeated.
The production image builds with the existing lockfiles. Four real image runs
with networking disabled return exit 1 and the expected safe CORS-JSON, target-
acknowledgement, admin-password and missing-signing-key codes without values.
With valid configuration, the same image starts against isolated PostgreSQL;
all records and inventory remain unchanged. No Render database or secrets were
accessed, and this diagnostic patch has not been pushed or deployed.

Startup failures identify configuration, migrations, administrator initialization
or demonstration initialization without dumping exception/connection data.
For configuration/connectivity failures, privately verify variable names, JSON
origins, scheme, internal host, region, database availability and `PGSSLMODE`.
For a migration failure, retain the failed deploy and inspect the last successful
version/source migration in a controlled diagnostic environment; do not downgrade,
drop schemas, recreate tables, stamp over a failure or run the Pytest harness on
Render. Correct configuration or ship a reviewed forward migration, then manually
redeploy. A failed deployment can leave successfully committed migrations/setup
records; a code rollback does not undo them. This phase adds no schema migration.
If an email/code collision blocks setup, remove temporary flags to serve existing
data while privately resolving the identity; do not auto-promote or reset it.
Free service has no shell/pre-deploy hook: do not assume dashboard SQL/shell access
or purchase it. Stop and review if recovery would require unapproved data changes.

## Local evidence and reproducibility

Build: `docker build --file Dockerfile.production --tag evently-production:phase7 .`
**Exit 0**. Frontend build and production-only locked Python install succeed
(29 runtime packages). Runtime checks confirm UID 10001, no Node/Pytest, no
private/development paths and no initializer credentials in Uvicorn's environment.
Build context transferred 531.66 kB; credentials/archives/reference PDFs excluded.
The final builder explicitly checks `/opt/venv/bin/python`; the first build's
`uv pip check` had selected its global environment. Locked runtime dependencies
were already installed correctly and did not change; both build logs are retained.

Focused TDD: `5e188f9` RED root 404 instead of HTML 200; `ae380af` GREEN **30**
static/health/error checks, 7.11s. `4cd0442` RED acknowledged seed arguments and
startup workflow absent; `a63f10d` GREEN **29** startup/demo/admin PostgreSQL checks,
59.93s. Ruff passes. Genuine failures and all attempts remain in ignored
`.verification/phase7-*`; a lint attempt failed two long lines before correction.
An additional T97 edge case has its own genuine pair: `3f18a74` RED POST to an
unknown API path returned 405 instead of 404; `220a7a1` GREEN **52** serving/session/
health/error checks, 21.73s. Fallback now runs only after normal route and method
matching, preserving existing API 405 responses too.

The actual image runs through `tools/production/compose.verify.yaml`, a separate
local database/volume with generated ignored credentials, no DB host port, web
bound to loopback 18000. `tools/production/https-proxy.mjs` terminates test-only TLS
on loopback 18443 with an ignored local certificate. It is not a production proxy
or image dependency. With those running, `npm.cmd --prefix tools/browser run
test:production` passes **seven groups** in Edge 159.0.4402.55: real UI registration,
Secure/HttpOnly/host/Lax cookies and GET-only protected refresh; API/static/cache;
CSRF and Bearer/role isolation; actual catalogue/search/layouts; reserved final-seat
201 then stale-customer 409; GA exhaustion; owner cancellation; logout and browser
fixed expiry. All seven initial availabilities/dates are restored through normal
cancellation. No uncaught page exceptions. Server expiry remains covered by the
real PostgreSQL session tests, not inferred from the browser clock.

Two browser harness attempts were corrected without application changes: missing
`/api` on a helper read, then clock installation after the expiry timer existed.
All assertions remain; failed logs are preserved. An environment inspection first
checked Compose's init PID instead of Uvicorn; the corrected server-process check
passes. Platform configuration still requires owner removal as explained above.
The first Phase 7 archival check hit a missing file because the new allowlist
entry lacked its date-branch update; that output is preserved. The corrected
helper validates this exact continuing source and refuses capture while active
(expected exit 1). This is a provenance check, not application RED evidence.

The first complete verification attempt passed **556 backend tests**, 97% combined
coverage (1,177 statements, 27 missed; 238 branches, 20 partial), 212.37s, then
stopped at one frontend assertion: **68 passed / 1 failed**. React had rendered
the sign-in form before its bookmark redirect effect updated the URL. `95ef7aa`
waits for that effect and additionally asserts the exact destination, retaining
the original assertion and timeouts. Focused auth: **9 passed**; complete frontend
recovery: **69 passed / 9 files**, 24.41s, strict TS/ESLint/build all exit 0.
The original failed script log is retained, not relabelled successful. The later
API-boundary code correction justifies final backend verification separately;
results are recorded below. No frontend runtime code changed during this phase.

Final backend command: `docker compose -p evently-reserved --profile test run --rm
--no-deps -v "D:/Event Booking Project/backend:/app" backend-test sh -c "ruff check .
&& ruff format --check . && pytest --cov=app --cov-branch -o cache_dir=/tmp/pytest-cache"`.
**Exit 0: 557 passed**, no failures/skips, 329.41s; **97% combined coverage**,
1,180 statements / 27 missed, 238 branches / 20 partial. One retained Starlette/
HTTPX deprecation warning; no checks, assertions, timeouts or exclusions disabled.
Final frontend command (same local Compose profile and source mount):
`npm run typecheck && npm run lint && npm test && npm run build`, **exit 0**.
Together: **626 backend/frontend tests**. Initial script failure and all recovery
logs remain distinct; no second complete frontend run was needed after the
backend-only routing correction. No tests overlapped on the same database.

Final production build explicitly reports **29 packages compatible**, exit 0.
The final image-index ID is
`sha256:bcafa9c47af562fff8c0c928f4b80f95d233d14d417c3fb25dc04641971c1858`.
Its runtime manifest `sha256:11b1045abb2b425b310d941c89ec46a065c58189518b9d1b8dbceb23c4f22ff8`
and configuration `sha256:81a14e0473cd020da2fa1f1a65f1d5863fdee0961df93e9043938f8235eb1219`
are identical to the browser-verified image. Only build attestation/index metadata
differs; no runtime change. JS/CSS filenames and sizes remain unchanged from Phase 6.

The final-image browser command passes seven groups again, including POST API
404/405 assertions. Replacing the running web container with the rebuilt image
reran migration/seed/admin setup; before/after fingerprints of all five tables
match exactly. Final read-only accounting: **10 fictional users, seven events,
13 retained bookings**, schema `0005_reserved_seating`, and **zero** inventory,
duplicate active seat, active/status, reserved cardinality or capacity violations.
All initial available counts and dates remain intact after normal cancellation.
`tools/production/check-state.py --record`, image recreation, `--compare` and
`--check` produced this evidence; files are ignored under `.verification/`.

No destructive harness ever targets Render. The Phase 6 independent audit and
44-browser-group matrix were not repeated; their application scope is unchanged.
Final `docker compose -p evently-reserved up --build -d --wait` exits 0; API live
returns `ok`, direct/proxied readiness both return `ready`. Existing dev data and
local workflows are preserved. Production verification also remains loopback-only.

Changed files are limited to production packaging/CI (`Dockerfile.production`,
`.dockerignore`, workflow), HTTP/static configuration (`main.py`, `config.py`, new
`frontend.py`), startup/seed/migration connection timeout (`startup.py`, `demo.py`,
`migrations/env.py`), two new backend test files, one frontend test synchronization,
the local production/browser verification tools and their npm script, and the
required runbook/ADR/README/traceability/native-inventory updates. Lockfiles,
dependencies, migrations themselves and local `compose.yaml` are unchanged.

## Authenticated live acceptance checks (not executed by the final audit)

- Open assigned public HTTPS URL without a certificate exception; check readiness,
  HTML and direct `/events`/`/bookings` refresh. Unknown `/api/...` and missing asset
  paths must not return HTML success. Confirm browser API requests stay same-origin.
- Register a fictional customer, sign in, refresh and inspect `__Host-evently_session`
  Secure/HttpOnly/Path=/SameSite=Lax; no token in storage. Sign out and refresh;
  verify access is gone. Check fixed expiry with normal elapsed time separately.
- Inspect all seven events, search and varied maps. With two independent accounts,
  select the same final Stories seat; book once, verify sold out and stale conflict,
  then normally cancel as its owner to restore exactly one. Do not cancel another
  person's booking or reset consumed inventory. Skip a flagship already in use.
- Book the final GA Workshop ticket, verify exhaustion/disabled control and cancel
  normally. Keep retained cancellation history. No load/race stress on the free host.
- Confirm customer admin denial, owner admin login and role enforcement, CSRF
  rejection and original Bearer login using controlled private tooling; never log
  tokens. Remove bootstrap variables and redeploy; verify unchanged records and
  working login. Confirm database inbound access remains blocked.

## Limits and review gate

Official documentation checked 13 December 2026: [Docker settings](https://render.com/docs/docker),
[PORT/networking](https://render.com/docs/web-services), [health](https://render.com/docs/health-checks),
[manual deploys / paid-only pre-deploy](https://render.com/docs/deploys),
[internal PostgreSQL/TLS](https://render.com/docs/postgresql-creating-connecting),
[libpq environment](https://www.postgresql.org/docs/17/libpq-envars.html).

[Free plan](https://render.com/docs/free): idle spin-down after 15 minutes and
roughly one-minute cold starts; ephemeral web disk, single instance, no shell,
one-off jobs or managed database backups. The 1 GB free database expires 30 days
after creation, with a subsequent 14-day upgrade grace period before deletion.
Record the actual expiry shown in the dashboard; future event dates do not extend
database life. Shared workspace hours/bandwidth/build quotas apply; check spending
controls to avoid overages. [Free compute](https://render.com/docs/compute-plans)
is 0.1 CPU / 512 MB; local correctness checks do not establish cloud performance.

Uvicorn bounds concurrency to 32 and existing Argon hashing to two active hashes;
these are not per-account/IP rate limits. Global body caps, pagination, full abuse
controls, operational backups, complete penetration/accessibility certification
and high availability remain limitations. Use fictional assessment traffic only;
review stronger controls/hosting before real customer use. No distributed service
is justified by this assessment. Cookie logout still cannot revoke a copied JWT.

The preceding local evidence is historical. Deployment and read-only public HTTPS
verification are now confirmed above; authenticated live checks remain outstanding.
Complete the owner bootstrap cleanup and expiry checks. Preserve the continuing
native conversation after final save with `archive-session.ps1 -Session submission`.
Earlier ChatGPT originals and reviewed original-format delivery remain open.
See [final submission readiness](submission-readiness.md). No additional push,
deployment or production mutation was performed in final preparation.
