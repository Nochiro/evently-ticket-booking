# Evently ? Event Ticket Booking System

An original FastAPI/PostgreSQL API and React/TypeScript/Tailwind application for the Incubyte TDD assessment. **Phase 3 event management and search are implemented; awaiting owner review.** Authentication, secure admin provisioning, event creation/catalogue/search/detail/update/delete/add-seats, health endpoints and the minimal editorial shell run. Booking/cancellation and product pages remain for later phases. Booking-history deletion/rescheduling guards and booking/admin races are deferred to Phase 4. No payment processing or deployment is claimed.

Deadline: **13 December 2026, 22:00 IST**. The assessment/FAQ remain private. [Specification](PROJECT_SPEC.md), [approved policies](docs/assumptions.md), [API contract](docs/api-contract.md), [design](DESIGN.md), [architecture](docs/architecture.md), [ADRs](docs/adr/README.md) and [traceability](docs/requirements-traceability.md) define the contract. [Phase 0 report](docs/phase-0-report.md) is historical; [test report](docs/test-report.md) records current evidence.

## Run on Windows

Prerequisites: Git and running Docker Desktop using Linux containers with Docker Compose. No host Python, Node or PostgreSQL installation is required to run/build/test the application. Optional local browser checks use existing Node and Edge.

From the project root, **on a clean checkout without an existing `.env`**:

```powershell
Copy-Item .env.example .env
```

Replace both placeholder database passwords with different local URL-safe random values (hex is suitable). Replace `JWT_SECRET` with independently generated random material of at least 32 bytes; 48 random bytes encoded as hex/base64 is suitable. Never use a memorable phrase. Do not overwrite an existing `.env`, commit it or use these development services as production configuration. This workspace already has generated local values. All three variables are required by Compose, even when targeting only one database.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
```

Open [frontend](http://localhost:5173), [API documentation](http://localhost:8000/docs), [liveness](http://localhost:8000/health/live) or [readiness](http://localhost:8000/health/ready). Only loopback HTTP ports are published; neither database publishes a host port. Vite proxies `/api` and `/health` to the backend. The shell has no event data or unimplemented controls.

PostgreSQL health precedes the explicit one-shot `migrate` service; migration success precedes backend startup; backend readiness precedes frontend startup. Readiness checks DB connectivity and the Alembic head. `0001_environment` establishes the version marker; `0002_users` adds constrained user identities; `0003_events` adds exact prices, normalized unique codes and bounded inventory. Source is copied into images: after edits rerun `docker compose up --build -d --wait`. Live reload mounts are not configured yet.

```powershell
docker compose logs --tail 50 backend frontend
docker compose run --rm migrate
docker compose --profile test down
```

Shutdown preserves the named development volume. Do not use `down -v`, global pruning or cleanup of unrelated projects. Test storage is disposable tmpfs and loses data when stopped. Services remain running after verification for owner review.

## Verify

The fail-fast Windows script builds locked images, runs backend/frontend checks, starts services and checks actual HTTP health:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1
```

The execution-policy override applies only to that process; no machine policy changes. Individual checks:

```powershell
docker compose --profile test run --rm backend-test pytest --cov=app --cov-branch
docker compose --profile test run --rm backend-test ruff check .
docker compose --profile test run --rm backend-test ruff format --check .
docker compose --profile test run --rm frontend-test npm run typecheck
docker compose --profile test run --rm frontend-test npm run lint
docker compose --profile test run --rm frontend-test npm test
docker compose --profile test run --rm frontend-test npm run build
```

Tests require `test-db/evently_test`, user `evently_test`, explicit test mode, separate credentials/network and tmpfs storage. Configuration rejects URL query overrides. Before cleanup the fixture verifies configured target and PostgreSQL's actual database/user. Each DB test starts/ends with a fresh public schema. Independent physical connections and committed fixtures are supported; no shared outer transaction or SQLite substitute. Development data never enters this harness.

Optional rendered shell checks on this Windows host with existing Edge and Node >=22:

```powershell
Push-Location tools/browser
npm.cmd ci
npm.cmd test
Pop-Location
```

The separate Playwright lock adds no product dependency and installs no browser/global tool. It checks six widths, keyboard skip focus, rendered text contrast, reduced motion, browser errors and the real readiness proxy. [Desktop screenshot](screenshots/phase-1/shell-1440.png), [mobile screenshot](screenshots/phase-1/shell-390.png). Screenshots include keyboard focus on the main landmark. Full product/accessibility acceptance remains Phase 5.

Locks: [Python](backend/uv.lock), [frontend](frontend/package-lock.json), [browser checks](tools/browser/package-lock.json). Exact verified versions/digests: [dependencies](docs/dependencies.md). The read-only CI workflow runs container checks and HTTP startup; no hosted run or deployment has occurred.

## My AI Usage

**Contributions:** ChatGPT contributed the earlier planning baseline, explicitly confirmed by the owner. Codex reviewed the complete assessment/FAQ and baseline, researched publisher documentation/metadata, authored planning/design/API/test documents, and implemented/debugged Phase 1 containers, configuration, migrations, tests, health/errors, shell and verification scripts. Codex executed checks and inspected rendered screenshots. No subagents, third-party design skills, previous projects or external application implementations were used. Phase 0 archival investigation used the built-in OpenAI Docs skill; Phase 1 inspected only the two identified native session files.

**Phase 2 contribution:** Codex authored and verified authentication, PostgreSQL user migration, JWT/RBAC dependencies, admin CLI, security/failure tests and the shared-validation refactor. Native originals are preserved privately; the active Phase 2 archive needs post-final capture. No subagents or external implementation code were used.

**Phase 3 contribution:** Codex implemented event persistence/API/search, exact Decimal JSON parsing, database-clock/locking behavior, PostgreSQL race/failure/boundary tests and a refactor of shared HTTP/ORM/transaction boundaries. No dependencies, subagents, external application implementations or complete frontend pages were added. Native history continues in the same original thread; capture the entire thread after this phase's final reply using `archive-session.ps1 -Session phase3`.

**Owner decisions:** the owner supplied requirements, stack, deadline, phase gates and Evently direction; approved A01?A18 with amendments; approved Phases 1/2 and authorized Phase 3/local commits; and confirmed ChatGPT provenance. Generated code is not described as manual work. Phase 3 awaits owner review; its commits have not been pushed.

**Impact and limits:** AI accelerated implementation and surfaced compatibility, test-target override and container-permission issues. Genuine executed failures precede settings, health/error and shell implementations, with separate RED/GREEN commits. PostgreSQL checks prove foundation isolation/lifecycle, not future booking correctness. The owner still needs to understand and review the code; AI output, coverage and passing tests do not establish hidden-test compliance.

**History:** [inventory](prompts/session-inventory.md) tracks originals/hashes/missing exports. Completed Phase 0/1 native JSONL is privately preserved; submission/privacy review remains. Earlier ChatGPT exports are missing. Capture this shared Phase 2/3 thread after the Phase 3 final response using [the exact-session procedure](prompts/README.md). Its pre-gate snapshot is incomplete and source equality was not verified while the live file was locked. Ignored private copies are absent from a repository/bundle and do not satisfy submission. Do not summarize/convert originals; record permitted redactions. All Phase 2/3 commits credit Codex. The owner approved correction of ten Phase 2 trailer separators; all original trees/order/metadata remain intact, with original history retained on `phase-2-before-trailer-correction`. Phase 3 never rewrites that published history. The [test report](docs/test-report.md) maps original to corrected Phase 2 hashes and records Phase 3's new commits.

## Next gate

Review Phase 3 and its [actual evidence](docs/test-report.md) before Phase 4 booking/cancellation. Full product pages remain unimplemented. The existing private GitHub origin retains the approved Phase 2 commit; Phase 3 push requires owner approval. No published history was rewritten. Deployment and optional infrastructure remain outside this phase.

Event APIs require bearer authentication; all four mutations require the current database admin role. Catalogue/search are upcoming-only; admin `GET /api/events?scope=all` includes historical events. Prices accept exact JSON numbers or decimal strings and return two-place INR strings. PUT changes only supplied metadata; seat changes use `POST /api/events/{id}/add-seats` with `{"seats": 1}`. See the [API contract](docs/api-contract.md) for field/filter rules and explicitly deferred booking-dependent behavior.

## Authentication and administrator setup

Use JSON `POST /api/auth/register` (`name`, `email`, `password`), then `POST /api/auth/login` (`email`, `password`). Registration returns a customer without a token; login returns a 30-minute bearer token. Send `Authorization: Bearer <token>` to `GET /api/auth/me`. Passwords preserve all characters and must be 8–128 characters for registration; login accepts nonempty passwords up to 128. Unknown request fields, including `role`, fail. The frontend remains the foundation shell; authentication pages are Phase 5.

After starting the stack, provision an administrator explicitly in PowerShell. The password is read without display and passed through the process environment, never a command argument or seed file:

```powershell
$env:EVENTLY_ADMIN_NAME = 'Administrator'
$env:EVENTLY_ADMIN_EMAIL = 'admin@example.com'
$adminPassword = Read-Host 'Initial admin password (8–128 characters)' -AsSecureString
try {
    $env:EVENTLY_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new('', $adminPassword).Password
    docker compose run --rm --no-deps --env EVENTLY_ADMIN_NAME --env EVENTLY_ADMIN_EMAIL --env EVENTLY_ADMIN_PASSWORD backend python -m app.auth.admin
} finally {
    Remove-Item Env:EVENTLY_ADMIN_PASSWORD -ErrorAction SilentlyContinue
    $adminPassword.Dispose()
}
```

Repeat provisioning preserves the existing admin password. An existing customer email fails and is never promoted. The CLI reports only generic success/failure (exit 0/1). Public registration cannot create admins. Current roles come from PostgreSQL on each protected request. Logout/reload behavior, rate-limit gaps and signing-key requirements are described in [security](docs/security.md). CI/test signing keys are public fixtures and rejected in production.
