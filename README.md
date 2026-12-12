# Evently ? Event Ticket Booking System

An original FastAPI/PostgreSQL API and React/TypeScript/Tailwind application for the Incubyte TDD assessment. **Phase 1 executable foundation is implemented; awaiting owner review before Phase 2.** Health endpoints and a minimal editorial shell run. All eleven business endpoints and product workflows remain for later feature-specific TDD phases. No payment processing or deployment is claimed.

Deadline: **13 December 2026, 22:00 IST**. The assessment/FAQ remain private. [Specification](PROJECT_SPEC.md), [approved policies](docs/assumptions.md), [API contract](docs/api-contract.md), [design](DESIGN.md), [architecture](docs/architecture.md), [ADRs](docs/adr/README.md) and [traceability](docs/requirements-traceability.md) define the contract. [Phase 0 report](docs/phase-0-report.md) is historical; [test report](docs/test-report.md) records current evidence.

## Run on Windows

Prerequisites: Git and running Docker Desktop using Linux containers with Docker Compose. No host Python, Node or PostgreSQL installation is required to run/build/test the application. Optional local browser checks use existing Node and Edge.

From the project root, **on a clean checkout without an existing `.env`**:

```powershell
Copy-Item .env.example .env
```

Replace both placeholder passwords in `.env` with different local URL-safe random values (hex is suitable). Do not overwrite an existing `.env`, commit it or use these development services as production configuration. This workspace already has generated local values. Both variables are required by Compose, even when targeting only one database.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
```

Open [frontend](http://localhost:5173), [API documentation](http://localhost:8000/docs), [liveness](http://localhost:8000/health/live) or [readiness](http://localhost:8000/health/ready). Only loopback HTTP ports are published; neither database publishes a host port. Vite proxies `/api` and `/health` to the backend. The shell has no event data or unimplemented controls.

PostgreSQL health precedes the explicit one-shot `migrate` service; migration success precedes backend startup; backend readiness precedes frontend startup. Readiness checks DB connectivity and the Alembic head. `0001_environment` establishes a version marker without domain tables. Source is copied into images: after edits rerun `docker compose up --build -d --wait`. Live reload mounts are not configured yet.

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

**Owner decisions:** the owner supplied requirements, stack, deadline, phase gates and Evently direction; approved A01?A18 with amendments; authorized local commits; and confirmed ChatGPT provenance. The owner has not yet reviewed the completed Phase 1 implementation. Generated code is not described as manual work.

**Impact and limits:** AI accelerated implementation and surfaced compatibility, test-target override and container-permission issues. Genuine executed failures precede settings, health/error and shell implementations, with separate RED/GREEN commits. PostgreSQL checks prove foundation isolation/lifecycle, not future booking correctness. The owner still needs to understand and review the code; AI output, coverage and passing tests do not establish hidden-test compliance.

**History:** [inventory](prompts/session-inventory.md) tracks originals/hashes/missing exports. Completed Phase 0 JSONL is preserved byte-for-byte in an ignored private archive; submission/privacy review remains. Earlier ChatGPT exports are missing. Capture this active Phase 1 session after its final response using [the exact-session procedure](prompts/README.md). An ignored private copy is absent from a repository/bundle and does not satisfy submission. Do not summarize/convert originals; record any permitted redactions. AI-assisted commits credit only contributing tools with two empty lines before trailers.

## Next gate

Review Phase 1 and its [actual evidence](docs/test-report.md), then authorize Phase 2 auth/RBAC TDD. Authentication, event CRUD/search, booking/cancellation, domain schema and full product pages remain unimplemented. Remote, push, publication, deployment and optional infrastructure remain outside this phase.
