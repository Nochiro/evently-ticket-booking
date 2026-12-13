# Evently — Event Ticket Booking System

An original FastAPI/PostgreSQL and React/TypeScript/Tailwind ticket-booking
application, with general admission and numbered reserved seating. No payment
processing is claimed.

**Live demo: <https://evently-ticket-booking.onrender.com>**

The owner confirmed successful Render deployment of
`c06f638ef7cd1b21edcb3bf231d3645ab8043900`. Open
[Create an account](https://evently-ticket-booking.onrender.com/register), enter
your name, email and an 8–128 character password, then sign in. Registration
creates customers only. No shared administrator credentials are published. Use
fictional assessment data; the free service can take about a minute to wake up.

## Features and architecture

- Customer registration/login, refresh-persistent sessions and explicit logout.
- Protected upcoming catalogue and search by name, venue, category, date and price.
- General-admission quantities, accessible reserved-seat maps and exact INR prices.
- Private booking history, price snapshots and owner-only cancellation before start.
- Administrator create/edit/delete events and add-seats forms, with server-side roles.
- Responsive layouts, keyboard/focus support and reduced motion.

The modular monolith separates HTTP validation, business services and focused
SQLAlchemy data access across auth/users, events and bookings. Services own
transactions. PostgreSQL row locks and constraints protect inventory: booking
and decrement, or cancellation and restoration, commit or roll back together.
Mutations lock the event first, then its booking when needed. Dates use aware UTC;
money uses Decimal/NUMERIC and decimal-string responses. Production serves
compiled React and the API from one Docker service behind Render HTTPS and
private PostgreSQL. See [architecture](docs/architecture.md),
[API contract](docs/api-contract.md), [decisions](docs/adr/README.md) and the
[production runbook](docs/phase-7-production.md).

All eleven mandatory methods/paths and `tickets` / `seats` payloads are preserved.
API login still returns a 30-minute Bearer JWT. The browser uses additive
`/api/auth/session` endpoints and a fixed-expiry HttpOnly cookie: Secure in
production, SameSite=Lax, exact Origin and session-bound CSRF checks. Tokens never
enter localStorage. Current roles/ownership come from PostgreSQL.
[ADR-008](docs/adr/008-browser-session-persistence.md) records the original
memory-only rationale, owner-discovered refresh limitation and revised trade-offs.
Seat selection is not a hold. After an uncertain network failure, check My
Bookings before deliberately retrying; unsafe requests are never replayed automatically.

## Application screenshots

These are actual local API-backed captures with fictional data, not mockups or
claims about current production inventory. Dates/counts may differ from the live demo.

![Evently upcoming events](screenshots/phase-5/explore-1440.png)

![Numbered seating and the final available seat](screenshots/phase-5b-polish/last-seat-selected-1440.png)

More captures: [mobile catalogue](screenshots/phase-5/explore-390.png),
[confirmation](screenshots/phase-5/confirmation-1440.png),
[My Bookings](screenshots/phase-5/bookings-1440.png),
[administrator desk](screenshots/phase-5/admin-1440.png),
[mobile event form](screenshots/phase-5/create-event-390.png),
[seat conflict](screenshots/phase-5b-polish/stale-customer-conflict-390.png),
[cancellation recovery](screenshots/phase-5b-polish/cancellation-restored-390.png).

<details>
<summary>Complete screenshot archive — all 43 tracked captures</summary>

Phase 1 shows the historical foundation shell, not the completed product. Phase 5
shows complete general-admission flows; Phase 5B and polish show approved reserved
seating and venue/capacity evidence. All captures use fictional local data.

### Customer and administrator flows

![phase-5: admin 1440](screenshots/phase-5/admin-1440.png)

![phase-5: admin 390](screenshots/phase-5/admin-390.png)

![phase-5: bookings 1440](screenshots/phase-5/bookings-1440.png)

![phase-5: bookings 390](screenshots/phase-5/bookings-390.png)

![phase-5: confirmation 1440](screenshots/phase-5/confirmation-1440.png)

![phase-5: confirmation 390](screenshots/phase-5/confirmation-390.png)

![phase-5: create event 1440](screenshots/phase-5/create-event-1440.png)

![phase-5: create event 390](screenshots/phase-5/create-event-390.png)

![phase-5: detail 1440](screenshots/phase-5/detail-1440.png)

![phase-5: detail 390](screenshots/phase-5/detail-390.png)

![phase-5: explore 390](screenshots/phase-5/explore-390.png)

![phase-5: explore 768](screenshots/phase-5/explore-768.png)

![phase-5: filters 1440](screenshots/phase-5/filters-1440.png)

![phase-5: filters 390](screenshots/phase-5/filters-390.png)

![phase-5: login 1440](screenshots/phase-5/login-1440.png)

![phase-5: login 390](screenshots/phase-5/login-390.png)

![phase-5: tickets 390](screenshots/phase-5/tickets-390.png)

### Reserved seating

![phase-5b: administrator layout 1440](screenshots/phase-5b/administrator-layout-1440.png)

![phase-5b: confirmed A3 1440](screenshots/phase-5b/confirmed-A3-1440.png)

![phase-5b: conflict A3 mobile 390](screenshots/phase-5b/conflict-A3-mobile-390.png)

![phase-5b: recovered A4 mobile 390](screenshots/phase-5b/recovered-A4-mobile-390.png)

![phase-5b: retained seats history 390](screenshots/phase-5b/retained-seats-history-390.png)

![phase-5b: selected desktop 1440](screenshots/phase-5b/selected-desktop-1440.png)

![phase-5b: selected mobile 390](screenshots/phase-5b/selected-mobile-390.png)

### Venues and final-seat scenarios

![phase-5b-polish: cancellation restored 1440](screenshots/phase-5b-polish/cancellation-restored-1440.png)

![phase-5b-polish: cancellation restored 390](screenshots/phase-5b-polish/cancellation-restored-390.png)

![phase-5b-polish: catalogue 1440](screenshots/phase-5b-polish/catalogue-1440.png)

![phase-5b-polish: final seat confirmed 1440](screenshots/phase-5b-polish/final-seat-confirmed-1440.png)

![phase-5b-polish: last seat selected 390](screenshots/phase-5b-polish/last-seat-selected-390.png)

![phase-5b-polish: sold out catalogue 390](screenshots/phase-5b-polish/sold-out-catalogue-390.png)

![phase-5b-polish: stale customer conflict 390](screenshots/phase-5b-polish/stale-customer-conflict-390.png)

![phase-5b-polish: venue cinema 1440](screenshots/phase-5b-polish/venue-cinema-1440.png)

![phase-5b-polish: venue jazz 1440](screenshots/phase-5b-polish/venue-jazz-1440.png)

![phase-5b-polish: venue listen 1440](screenshots/phase-5b-polish/venue-listen-1440.png)

![phase-5b-polish: venue orbit 1440](screenshots/phase-5b-polish/venue-orbit-1440.png)

### Historical foundation shell

![phase-1: shell 1024](screenshots/phase-1/shell-1024.png)

![phase-1: shell 1440](screenshots/phase-1/shell-1440.png)

![phase-1: shell 320](screenshots/phase-1/shell-320.png)

![phase-1: shell 360](screenshots/phase-1/shell-360.png)

![phase-1: shell 390](screenshots/phase-1/shell-390.png)

![phase-1: shell 768](screenshots/phase-1/shell-768.png)

</details>

## Local setup

Prerequisites: Git and running Docker Desktop with Linux containers and Compose.
Host Python, Node and PostgreSQL are unnecessary to run/build/test the application.
Use Windows PowerShell from the repository root:

```powershell
$env:COMPOSE_PROJECT_NAME = 'evently-reserved'
Copy-Item .env.example .env
```

Copy only on a fresh checkout without an existing `.env`. Replace both database
password placeholders with different URL-safe random values. Set `JWT_SECRET` to
independent random material of at least 32 bytes. Never commit `.env` or reuse
development/test secrets in production. All three variables are required by Compose.

```powershell
docker compose config --quiet
docker compose up --build -d --wait
```

Open [frontend](http://localhost:5173), [API docs](http://localhost:8000/docs),
[liveness](http://localhost:8000/health/live) and
[readiness](http://localhost:8000/health/ready). Vite proxies `/api` and `/health`;
neither database publishes a host port. Explicit migrations run before the backend,
through `0005_reserved_seating`. A fresh database is empty. Register a customer
through the UI; provision an administrator using the instructions below.

For the fictional seven-event demonstration:

```powershell
docker compose run --rm --no-deps backend python -m app.demo --confirm-demo
```

The local seed refuses production/unknown targets, preserves existing activity
and retained booking history, and never resets consumed inventory or rolls dates
forward. Stories starts with one available seat; the listening room starts sold out.
After source edits rebuild with `docker compose up --build -d --wait`.
Stop with `docker compose --profile test down`; this preserves the development
volume. Avoid `down -v` when retaining data.

## Tests

Run one complete gate at a time; tests recreate only the isolated PostgreSQL test schema:

```powershell
$env:COMPOSE_PROJECT_NAME = 'evently-reserved'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1
```

The script builds locked images, runs Ruff lint/format, real-PostgreSQL Pytest with
line/branch coverage, strict TypeScript, ESLint, Vitest and the production frontend
build, then starts services and checks direct/proxied health. Tests exercise real
commits, rollback, independent concurrent connections, roles, ownership, cookie
flags, CSRF, restoration, fixed expiration, logout and Bearer compatibility.
See the [test report](docs/test-report.md) for actual current results and retained
failed/invalidated runs. Locks: [Python](backend/uv.lock),
[frontend](frontend/package-lock.json), [browser](tools/browser/package-lock.json).

Optional browser regression requires existing Node >=22, Edge, Chrome for the
second session matrix, and the local stack:

```powershell
Push-Location tools/browser
npm.cmd ci
npm.cmd run prepare-demo
$env:EVENTLY_SCREENSHOT_DIRECTORY = '.verification/submission-browser-shots'
npm.cmd test
npm.cmd run test:reserved
npm.cmd run test:capacity
npm.cmd run test:session
$env:EVENTLY_BROWSER_CHANNEL = 'chrome'
npm.cmd run test:session
Remove-Item Env:EVENTLY_BROWSER_CHANNEL
Pop-Location
```

These checks target local services, retain cancelled history and keep random
credentials in ignored `.verification/`. Capacity checks require an unconsumed
flagship; normally cancel your own demo booking first. Do not cancel unrelated
bookings. `test:production` separately targets the isolated local HTTPS image
harness in the runbook, never Render. Do not run destructive test harnesses against production.

## Known limitations

No payments, email verification, password reset, refresh tokens, per-user/IP rate
limits or high availability. Sessions expire after 30 minutes; logout clears the
cookie but cannot revoke a copied JWT. Reserved layouts have a 2,000-seat resource
limit and no temporary holds. Free Render hosting has cold starts, ephemeral web
storage and a database expiring 30 days after creation; check dashboard expiry,
backup and spending controls. Correctness tests do not establish cloud capacity
or complete accessibility/security certification. The final live audit is read-only;
authenticated production booking/session flows are not claimed verified.
Removal of temporary bootstrap variables and redeployment remain unconfirmed.
The [submission audit](docs/submission-readiness.md) lists remaining delivery blockers.

## My AI Usage

Following Incubyte's prescribed AI co-authorship format, AI-assisted commits use [AI@users.noreply.github.com](mailto:AI@users.noreply.github.com) with the respective AI tool name. GitHub may visually associate this email with an account named ai. This attribution represents AI tool assistance, not collaboration with an external developer.

**Tools and contributions:** ChatGPT contributed the earlier planning baseline,
explicitly confirmed by the owner. Codex reviewed the assessment/FAQ and approved
plans; authored design/API/architecture documents, application code, migrations,
tests, Docker/CI configuration and verification/archival helpers; debugged failures;
executed checks; and inspected rendered screenshots. This includes auth/RBAC,
events/search, transactional bookings/cancellation, the React UI and original SVG
artwork, reserved seating, fictional demonstration data, refresh-persistent cookie
authentication, production packaging, safe startup diagnostics and final submission
audits/documentation. No subagents, previous project implementations or copied
third-party application code were used. Two owner-approved design repositories
informed guidance only; no external design skill was installed. An earlier
archival investigation used the built-in OpenAI Docs skill.

**Owner involvement:** The owner supplied requirements, stack, deadline and phase
gates; approved policies and design; manually tested the frontend and different
customer accounts; requested reserved seating and real last-seat demonstrations;
discovered refresh logout and approved secure persistence; approved integration;
and operated Render configuration/deployment. The owner confirmed
`CONFIG_INITIALIZE_DATABASE` as the resolved startup check. No owner manual
implementation contribution is claimed.

**Testing and reflection:** AI accelerated implementation and exposed boundary
validation, transaction write-order and deployment issues. Executed missing-behavior
failures precede separate GREEN commits; genuine TDD history is preserved, never
fabricated or squashed. Real PostgreSQL tests exercise constraints, commits,
rollback and concurrent inventory accounting. Failed/invalidated verification
runs remain documented. Tests and coverage have limits and do not prove hidden-test
compliance. The owner must review AI output, understand and explain the design,
and be prepared to discuss the decisions at interview.

**Original histories:** [The inventory](prompts/session-inventory.md) lists every
archived native Codex file, hash, shared thread and incomplete snapshot. Unredacted originals
remain unchanged in ignored `prompts/private-originals/`. Reviewed complete native
JSONL copies with only permitted redactions are now in `prompts/native/`, with
source/copy hashes and redaction categories. The owner identifies one ChatGPT
conversation via its share link; refresh and verify its final coverage. A post-final
capture of this continuing Codex thread remains required. After the final reply is saved, run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./prompts/archive-session.ps1 -Session submission
```

Follow the [original-format procedure](prompts/README.md): every assessment session,
without summarizing/converting it, with owner privacy review before delivery.
AI-assisted commits retain required coauthor trailers and genuine RED/GREEN history.

## Administrator setup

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
