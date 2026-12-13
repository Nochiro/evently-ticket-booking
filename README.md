# Evently — Event Ticket Booking System

An original FastAPI/PostgreSQL API and React/TypeScript/Vite/Tailwind ticket-booking application. Phase 6 is approved at `549be51`. Phase 7 adds a locally verified single-origin production Docker image; cloud deployment awaits owner approval. All eleven mandatory endpoints and PostgreSQL inventory guarantees remain. No payment processing is claimed. Use the [production checkpoint and exact Render runbook](docs/phase-7-production.md) for deployment configuration, initialization, actual evidence and limitations.

Phase 7 local checkpoint: **557 backend + 69 frontend tests (626), 97% backend coverage and seven production HTTPS browser groups**. Image build, real migration/setup preservation and accounting checks pass; actual Render deployment remains unverified. The runbook distinguishes the retained initial gate failure from passing recovery.

## Reserved seating enhancement

### Last-seat and venue demonstration

Verified Phase 6 gate: **526 backend tests, 69 frontend tests, 97% combined backend coverage and 44 browser groups**. Full verification exits 0; the [Phase 6 report](docs/phase-6-report.md) includes failures, limits and archival/submission blockers.

Use the isolated `evently-reserved` project. Explicitly populate the fictional dataset after startup:

```powershell
$env:COMPOSE_PROJECT_NAME = 'evently-reserved'
docker compose up --build -d --wait
docker compose run --rm --no-deps backend python -m app.demo --confirm-demo
```

Register/sign in as a customer at <http://localhost:5173>. Open **Stories after sunset — Reserved seating** (`DEMO5B-STORIES`, the earliest new demo date). It starts with 39 booked seats out of 40. Choose the one remaining seat, book it, then open **View My Bookings → Cancel booking** to restore that seat. Open the same event in a separate browser/profile with another account before booking to try a stale-seat conflict. Selection is not a hold; only a server-confirmed booking consumes inventory. No payment occurs.

| Fictional event | Layout | Capacity | Initially booked | Available |
|---|---|---:|---:|---:|
| Stories after sunset | 5 × 8 reserved | 40 | 39 | 1 |
| An evening in orbit | 5 × 8 reserved | 40 | 16 | 24 |
| Cinema night | 8 × 12 reserved | 96 | 60 | 36 |
| The listening room | 4 × 6 reserved | 24 | 24 | 0 |
| Jazz after dark | 10 × 12 reserved | 120 | 85 | 35 |
| Creative workshop | General admission | 30 | 29 | 1 |
| Open air festival | General admission | 500 | 180 | 320 |

All occupancy is real PostgreSQL booking history with exact price snapshots and active seat associations. The seed uses existing event/booking services, deterministic scattered positions and a clearly fictional customer with an unknowable random password. It has no administrator credential. A database advisory lock serializes only seed commands; event row locks remain inventory authority. Each service transaction commits independently so interrupted setup can resume. Retained seed history prevents duplicate bookings even after cancellation. Repeating setup preserves metadata, customer activity and consumed inventory; it does not reset or roll dates forward. Initial event dates are 19:00 IST, 2–9 days after first setup. Existing Phase 5 events and customer records are retained. Conflicting identities/codes or renamed seed codes fail safely rather than creating replacement events; review existing data before rerunning. The local CLI refuses production and unknown targets. The separate Phase 7 production entrypoint supports explicitly acknowledged initial setup, 62?69-day future dates and removal of bootstrap variables; see the production runbook. Neither path resets existing activity. No reset command is needed.

For repeatable browser evidence after fictional account preparation, from the repository root run `npm.cmd --prefix tools/browser run test:capacity`. It requires existing Node ≥22/Edge, the local isolated project and ignored credentials from `prepare-demo` (see below). It uses two independent customer browsers, normal owner cancellation and direct PostgreSQL accounting assertions. It leaves initial availability restored, retains cancelled history, and refuses a flagship that is already consumed; finish that customer's normal cancellation first. It never cancels unrelated bookings. Genuine simultaneous requests are tested separately in `backend/tests/test_demo.py` with independent PostgreSQL connections and an acquisition barrier.

![Real last-seat map and counts](screenshots/phase-5b-polish/last-seat-selected-1440.png)

Evidence: [cinema layout](screenshots/phase-5b-polish/venue-cinema-1440.png), [partly occupied jazz room](screenshots/phase-5b-polish/venue-jazz-1440.png), [initially sold-out room](screenshots/phase-5b-polish/venue-listen-1440.png), [final-seat confirmation](screenshots/phase-5b-polish/final-seat-confirmed-1440.png), [stale-customer conflict](screenshots/phase-5b-polish/stale-customer-conflict-390.png), [sold-out catalogue](screenshots/phase-5b-polish/sold-out-catalogue-390.png), [cancellation recovery](screenshots/phase-5b-polish/cancellation-restored-390.png). All are actual browser captures, not mockups.

The integrated reserved-seating enhancement preserves general admission and adds optional numbered rows/columns, accessible selection, seat-labelled receipts/history and real PostgreSQL protection against duplicate reservations. Existing `{"tickets": 2}` clients still work: reserved events assign the first available positions in order, without an adjacency promise. Browser selection is not a hold. Layout mode/column width stay fixed; Add seats appends positions. Reserved layouts have a documented 2,000-seat resource limit; general-admission limits are unchanged. [ADR-007](docs/adr/007-reserved-seating.md) and the [additive API contract](docs/api-contract.md) explain the trade-offs.

![Actual numbered-seat booking](screenshots/phase-5b/selected-desktop-1440.png)

Actual evidence: [second customer's conflict](screenshots/phase-5b/conflict-A3-mobile-390.png), [successful alternative A4](screenshots/phase-5b/recovered-A4-mobile-390.png), [administrator layout](screenshots/phase-5b/administrator-layout-1440.png). A3 was booked once, the second customer chose A4, and cancellation restored only its owner's seats. No synthetic conflict response was used.

For this integrated workspace, set the separate Compose project **before** the run/verify commands below. It has its own development volume/network and test storage, separate from the earlier Phase 5 fallback volume.

```powershell
$env:COMPOSE_PROJECT_NAME = 'evently-reserved'
docker compose up --build -d --wait
```

For the reproducible two-customer demonstration, use existing Node >=22 and Edge, then run `npm.cmd ci`, `npm.cmd run prepare-demo` and `npm.cmd run test:reserved` from `tools/browser`. It provisions only fictional local accounts through the existing CLI/API, opens two independent authenticated browser processes, demonstrates a real seat conflict/recovery and retains cancelled history. Random credentials remain in ignored `.verification/` files. `npm.cmd test` still runs the 19 general-admission browser groups. For regression captures, set `EVENTLY_SCREENSHOT_DIRECTORY` to `.verification/phase5b-regression-shots` to retain the approved screenshots unchanged.

The historical Phase 5 fallback is commit `662912d`; main has advanced and must not be used to inspect the old schema against its preserved volume. From a clean working tree, the original fallback can be inspected with a detached checkout and its separate project:

```powershell
docker compose -p evently-reserved stop
git switch --detach 662912d
Remove-Item Env:COMPOSE_PROJECT_NAME -ErrorAction SilentlyContinue
docker compose -p evently up --build -d --wait
```

Return to current main with `git switch main` and set `COMPOSE_PROJECT_NAME=evently-reserved` before starting its stack. Keep the two projects/volumes separate. The approved Phase 6 baseline is published; Phase 7 remains local until approval. Earlier native originals are privately preserved. Capture this continuing thread after the Phase 7 final save using [prompts/README](prompts/README.md). Earlier ChatGPT exports and private submission review/delivery remain pending.

![Evently's live event programme](screenshots/phase-5/explore-1440.png)

Actual browser captures: [mobile programme](screenshots/phase-5/explore-390.png), [tablet](screenshots/phase-5/explore-768.png), [ticket confirmation](screenshots/phase-5/confirmation-1440.png), [My Bookings](screenshots/phase-5/bookings-1440.png), [administrator desk](screenshots/phase-5/admin-1440.png) and [mobile event form](screenshots/phase-5/create-event-390.png). All content is fictional demonstration data persisted through the real API. Original geometric SVG posters and system fonts require no remote assets; provenance is in [DESIGN.md](DESIGN.md).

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

Open [frontend](http://localhost:5173), [API documentation](http://localhost:8000/docs), [liveness](http://localhost:8000/health/live) or [readiness](http://localhost:8000/health/ready). Only loopback HTTP ports are published; neither database publishes a host port. Vite proxies `/api` and `/health` to the backend. Register a customer, or provision an administrator below to create your own programme. A fresh database starts empty.

PostgreSQL health precedes the explicit one-shot `migrate` service; migration success precedes backend startup; backend readiness precedes frontend startup. Readiness checks DB connectivity and the Alembic head. `0001_environment` establishes the version marker; `0002_users` adds constrained user identities; `0003_events` adds exact prices, normalized unique codes and bounded inventory; `0004_bookings` retains ownership, monetary snapshots and status with restrictive foreign keys. Source is copied into images: after edits rerun `docker compose up --build -d --wait`. Live reload mounts are not configured yet.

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

Rendered product checks on this Windows host with existing Edge and Node >=22, after starting the stack:

```powershell
Push-Location tools/browser
npm.cmd ci
npm.cmd run prepare-demo
npm.cmd test
Pop-Location
```

The separate Playwright lock adds no product dependency and installs no browser/global tool. `prepare-demo` explicitly creates fictional development-only accounts (random local passwords) and six events using the admin CLI/API; it never resets existing data. Credentials/fixture IDs remain ignored under `.verification/`. Tests exercise real customer/admin journeys, last-seat conflicts, a response lost after an actual booking commit, safe recovery, six widths, keyboard/focus, contrast and reduced motion. Boundary checks add/remove only their own unbooked event. Successful bookings are cancelled and retained in history; add-seats deliberately increases demo capacity. Run only against this local demonstration stack. Screenshots are refreshed from real data; no credentials enter output. The former `smoke.mjs` is retained as historical Phase 1 evidence and is no longer the product test command.

The current workspace contains these fictional accounts/events and retained cancelled verification bookings. To use their generated credentials locally, inspect the ignored credential file privately; never publish it. They are demonstration identities, not production provisioning. If the persisted demo dates have passed, create future events through the administrator UI before rerunning date-sensitive browser checks.

Locks: [Python](backend/uv.lock), [frontend](frontend/package-lock.json), [browser checks](tools/browser/package-lock.json). Verified versions remain in [dependencies](docs/dependencies.md). Hosted CI evidence for integration `0cef0a2` is recorded in the Phase 6 report. Phase 6 is approved and published; Phase 7 is locally verified and awaits publication/hosted CI after approval. No product dependencies were added or cloud deployment performed.

## My AI Usage

**Contributions:** ChatGPT contributed the earlier planning baseline, explicitly confirmed by the owner. Codex reviewed the complete assessment/FAQ and baseline, researched publisher documentation/metadata, authored planning/design/API/test documents, and implemented/debugged Phase 1 containers, configuration, migrations, tests, health/errors, shell and verification scripts. Codex executed checks and inspected rendered screenshots. No subagents, third-party design skills, previous projects or external application implementations were used. Phase 0 archival investigation used the built-in OpenAI Docs skill; Phase 1 inspected only the two identified native session files.

**Phase 2 contribution:** Codex authored and verified authentication, PostgreSQL user migration, JWT/RBAC dependencies, admin CLI, security/failure tests and the shared-validation refactor. Native originals are preserved privately; the active Phase 2 archive needs post-final capture. No subagents or external implementation code were used.

**Phase 3 contribution:** Codex implemented event persistence/API/search, exact Decimal JSON parsing, database-clock/locking behavior, PostgreSQL race/failure/boundary tests and a refactor of shared HTTP/ORM/transaction boundaries. No dependencies, subagents, external application implementations or complete frontend pages were added. Native history continues in the same original thread; capture the entire thread after this phase's final reply using `archive-session.ps1 -Session phase3`.

**Phase 4 contribution:** Codex implemented booking persistence/API, strict quantities, private history, monetary snapshots, owner cancellation, administrator history/schedule guards and PostgreSQL concurrency/failure tests. The refactor separates shared event locking and owner lookup persistence. No dependencies, subagents or full product pages were added. Capture the entire original thread after the Phase 4 final reply with `archive-session.ps1 -Session phase4`; earlier snapshots/exports remain as recorded in the inventory.

**Phase 5 contribution:** Codex authored the product pages, typed API boundary, memory-only authentication, URL-backed filters, exact-money presentation, accessible dialogs, original SVG artwork and responsive layouts. Codex preserved genuine frontend RED/GREEN commits, refactored route dispatch, exercised real PostgreSQL-backed customer/admin browser journeys and inspected screenshots. The two owner-approved design repositories were consulted as guidance only; no application code or external skill was installed/copied. No subagents or new dependencies were used.

**Phase 5B contribution:** The owner requested optional reserved seating as a product enhancement. Codex authored constrained seat persistence/migration, selection/auto-assignment on the existing transaction engine, cancellation/history extensions, keyboard-accessible map/admin controls and independent PostgreSQL/browser evidence. The refactor separates retained-seat persistence from response mapping and batch-loads history. Original native history continues unchanged; no subagents, copied application code, external design installations or dependencies were added. Phase 5 main and its development volume remain the fallback; the owner subsequently approved its integration in Phase 6.

**Final polish contribution:** The owner personally reviewed the original frontend, identified the missing visual assigned-seat flow, and personally tested reserved seating using different customer accounts. The owner requested varied venues and meaningful occupancy distributions, proposed the last-seat demonstration and prioritized genuine database behavior over decorative simulation. Codex implemented and verified the seed, capacity presentation, original additional SVG prints and browser demonstrations. No manual implementation contribution is claimed for the owner.

**Phase 6 contribution:** The owner discovered refresh logout during manual testing, recognized the memory-only design trade-off and approved secure persistence. Codex implemented fixed-expiry HttpOnly JWT cookies, Origin/session-bound CSRF, startup restoration, explicit logout and Bearer compatibility through genuine RED/GREEN commits. Codex independently reviewed requirements, transaction/security boundaries and maintainability, fixed a reproduced invalid registration-name error, verified PostgreSQL/frontend/Edge/Chrome behavior and improved original-format archival. No manual implementation contribution, subagent or added product dependency is claimed.

**Phase 7 contribution:** Codex authored the production multi-stage image, safe SPA/static serving, migrate-before-serve startup, explicit database-acknowledged production setup, tests and Render runbook. The owner created the existing free Render database and will enter secrets and perform dashboard deployment. Local isolated HTTPS verification is distinct from an actual cloud deployment. No subagents, application dependencies or unrelated product features were added.

**Owner decisions:** the owner supplied requirements, stack, deadline, phase gates and Evently direction; approved policies and the frontend; requested genuine reserved seating, cross-account/venue/last-seat verification and pragmatic infrastructure; approved Phase 6 integration and the authentication improvement; and confirmed ChatGPT planning provenance. Codex authored the implementation. Phase 7 publication and deployment require owner checkpoint approval.

**Impact and limits:** AI accelerated implementation and surfaced compatibility, transaction write-order and boundary-validation issues. Executed missing-behavior failures precede implementation, with separate RED/GREEN commits. PostgreSQL tests exercise actual constraints, commits, rollback and concurrent inventory accounting. These are correctness tests, not production capacity measurements. The owner still needs to understand and review the code; AI output, coverage and passing tests do not establish hidden-test compliance.

**History:** [inventory](prompts/session-inventory.md) records original formats, checksums and outstanding exports. Phase 0/1 and the entire continuing Phase 2-5B polish native thread are preserved privately and hash-verified. The Phase 6 original is privately preserved; Phase 7 continues that same thread and requires a new capture after final reply/save: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./prompts/archive-session.ps1 -Session phase7`. Earlier ChatGPT originals, private review and submission-ready original-format delivery remain outstanding. Ignored private copies do not enter Git/bundles. Do not summarize, convert or publish unreviewed histories. The earlier owner-approved trailer-correction backup remains local; current audit status is in the Phase 6 report.

## Next gate

Review the [Phase 7 production checkpoint](docs/phase-7-production.md). The [private GitHub repository](https://github.com/Nochiro/evently-ticket-booking) contains the approved Phase 6 baseline `549be51`; Phase 7 stays local. Owner dashboard actions, publication and actual HTTPS verification follow only after approval. No Phase 8 packaging is authorized.

Event APIs require Bearer or protected browser-cookie authentication; the four administrator mutations require the current database admin role. Catalogue/search are upcoming-only; admin `GET /api/events?scope=all` includes historical events. Prices accept exact JSON numbers or decimal strings and return two-place INR strings. PUT changes only supplied metadata; seat changes use `POST /api/events/{id}/add-seats` with `{"seats": 1}`. See the [API contract](docs/api-contract.md) for field/filter rules.

Book as the authenticated principal with `POST /api/events/{id}/book` and `{"tickets": 2}`. `GET /api/bookings/me` accepts no query selectors and returns that principal's confirmed/cancelled history, with monetary snapshots and current event metadata. Only the original owner can `POST /api/bookings/{id}/cancel`, strictly before start; repeat cancellation conflicts. Any booking history blocks event deletion; confirmed bookings block changed schedules. Every inventory mutation locks the event first; cancellation then locks its booking. Success follows commit. Known rolled-back temporary failures return 503; uncertain commits return sanitized 500 and are never replayed automatically. Check My Bookings before a deliberate retry; no payment has occurred.

## Authentication and administrator setup

API clients retain JSON `POST /api/auth/register` (`name`, `email`, `password`) and `POST /api/auth/login` (`email`, `password`). Login returns the original 30-minute Bearer response for explicit `Authorization: Bearer <token>` requests. The SPA instead uses additive POST/GET/DELETE `/api/auth/session` endpoints and a fixed-expiry HttpOnly cookie, surviving refreshes without storing tokens in localStorage. Cookie mutations require trusted Origin and session-bound CSRF. Logout deletes the browser cookie; expiration requires sign-in. Passwords preserve their characters and use the approved 8-128 registration limit. Unknown fields/role injection fail. See [ADR-008](docs/adr/008-browser-session-persistence.md) for trade-offs and local HTTP/production HTTPS configuration.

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
