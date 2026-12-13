# Architecture

Status: implemented modular monolith through the owner-approved reserved-seating integration and local Phase 6 authentication improvement. Scope/authority: [baseline](../PROJECT_SPEC.md), [assumptions](assumptions.md), [ADRs](adr/README.md). The [Phase 6 report](phase-6-report.md) records actual verification and review/submission blockers. The owner deployed `c06f638` on Render with compiled React and FastAPI in one Docker service connected to private PostgreSQL; see [the production runbook](phase-7-production.md) and [submission readiness](submission-readiness.md).

```mermaid
flowchart LR
  UI[React and TypeScript SPA] --> HTTP[FastAPI routes and typed schemas]
  HTTP --> Auth[Auth and users]
  HTTP --> Events[Events]
  HTTP --> Bookings[Bookings]
  Auth --> DB[(PostgreSQL)]
  Events --> DB
  Bookings --> DB
  CI[GitHub Actions] --> Checks[Lint, types, tests and build]
```

## Boundaries and request flow

One deployable API and one database form a modular monolith. Auth/users owns identities, password verification and authorization dependencies; events owns catalogue/search and administration; bookings owns reservation and cancellation orchestration. Booking transactions may access event rows through focused persistence functions; do not create a service-to-service HTTP call or let both services commit.

Routes parse Pydantic schemas, obtain the principal and call a use-case service. Services own transactions and invariants, use a replaceable clock for deterministic tests and return explicit response data. SQLAlchemy queries live beside the owning module unless shared persistence is demonstrably useful. Avoid generic CRUD repositories or a separate domain framework. API DTOs whitelist fields; ORM relationships are never serialized implicitly.

Use synchronous route handlers with synchronous Psycopg/SQLAlchemy. FastAPI runs ordinary handlers outside its async event loop; never put blocking DB calls into async handlers. Authentication reads use a short-lived session returning an explicit principal DTO; the mutation service opens a fresh session/transaction to avoid SQLAlchemy autobegin conflicts. Recheck current user/role at request authentication. A later role change affects subsequent requests; immediate revocation of already authorized in-flight requests is not promised. Each session is closed, never shared between threads.

Browser transport follows ADR-008: fixed-expiry HttpOnly JWT cookie, read-only startup restoration and session-bound CSRF/Origin checks. Explicit Bearer clients retain the mandatory login contract. No refresh-token or server-session infrastructure is needed.

## Schema

All columns listed are NOT NULL unless marked nullable. UUIDs are server-generated; timestamps are `timestamptz`, aware UTC. SQL and API bounds must agree. Constraint names are stable for error mapping/migrations.

| Table | Columns | Constraints and indexes |
|---|---|---|
| users | id UUID PK; name VARCHAR(100); email VARCHAR(254); password_hash VARCHAR(512); role VARCHAR(8); created_at timestamptz | Unique normalized email; email equals trimmed lowercase form; role in customer/admin; nonblank/database-safe name enforced at API boundary |
| events | id UUID PK; event_code VARCHAR(40); name VARCHAR(160); venue VARCHAR(200); category VARCHAR(60); description VARCHAR(5000) nullable; event_datetime timestamptz; ticket_price NUMERIC(10,2); total_capacity/available_seats INTEGER; seating_mode VARCHAR(17); seat_columns INTEGER nullable; created_at/updated_at timestamptz | Unique normalized code; nonblank strings; bounded price/capacity/inventory; index (event_datetime); reserved mode requires 1–40 columns and capacity <=2000 |
| bookings | id UUID PK; user_id/event_id UUID FKs; tickets INTEGER; unit_price_snapshot NUMERIC(10,2); total_price NUMERIC(20,2); booked_at timestamptz; status VARCHAR(9); cancelled_at timestamptz nullable | Both FKs RESTRICT; tickets >0; bounded exact total=snapshot*tickets; confirmed/cancelled status with consistent cancellation timestamp; unique (id,event_id) |
| event_seats | id/event_id UUID; position/row_number/seat_number INTEGER; label VARCHAR(12) | Event FK RESTRICT; unique event/position and event/label; positive positions; unique (id,event_id) for composite FK |
| booking_seats | booking_id/seat_id/event_id UUID; label VARCHAR(12); position INTEGER; active BOOLEAN | Composite booking/event and seat/event FKs RESTRICT; PK (booking_id,seat_id); unique active seat_id through PostgreSQL partial index |

`users 1 -> many bookings`, `events 1 -> many bookings`. Actual booking indexes are `(user_id, booked_at)` and `(event_id, status)`; query ordering adds the stable UUID tie-breaker. The event/status index also serves event FK lookups; unique code/email constraints supply their indexes. Retained seat identities are batch-loaded for history. Do not add redundant indexes or full-text/trigram infrastructure preemptively. Category indexing is a measured follow-up if query plans justify it. Models and migrations are authoritative for exact constraints.

`NUMERIC(20,2)` holds the maximum total: 99,999,999.99 * 2,147,483,647 = 214,748,364,678,525,163.53. Use Decimal for calculation and fixed two-place strings at HTTP boundaries. Never rely on NUMERIC's automatic rounding to validate excessive input precision. Strict API validation rejects it first.

No DB check uses `now()` to enforce future events: records legitimately become historical. Time rules belong to the transactional service. Row constraints cannot enforce the cross-table inventory equation; every writer follows ADR-002, and tests verify the equation directly. No deletion of users is exposed; migrations/admin maintenance must also preserve history.

## Transaction ownership

The service encloses read-lock-validate-write in one `Session.begin()` scope. Event locks precede booking locks. Explicit response DTOs are constructed after flush, and returned only after successful commit, with no unplanned lazy DB reads. Failed use-case writes roll back; a lost commit acknowledgement remains ambiguous. Route mapping never turns an uncommitted write into success. See [ADR-002](adr/002-postgresql-transactions.md) for race, time and failure semantics.

## Runtime and delivery

Compose runs PostgreSQL, explicit one-shot migrations, API and frontend, plus an isolated PostgreSQL test profile. Readiness waits for database connection and applied schema; migrations precede the API, not every worker. Development DB uses a named persistent volume; tests use a distinct tmpfs/database/network and exact target guards. Never share a test URL with real data.

The frontend dev server proxies `/api`; production should serve built static assets and API on one HTTPS origin for the cookie design. The API remains stateless except PostgreSQL. Keep DB private in production, bind local development ports to loopback, use environment configuration and non-root images. The provided frontend runtime remains development-only; production TLS/static serving and operational readiness are review gates.

CI runs backend lint/tests on PostgreSQL 17, frontend lint/types/tests/build, migration-from-empty verification and smoke health checks. Toolchains, transitive dependencies and Actions revisions are pinned. Hosted CI passed for approved integration `0cef0a2`; local Phase 6 audit changes await publication approval. Actual startup commands/screenshots are in README. Architectural scaling limits and triggers are in [scaling strategy](scaling-strategy.md).

Non-root images copy source and rebuild after edits. Browser regression scripts operate on fictional local data through the real API; PostgreSQL test schema cleanup remains isolated from development data. No distributed inventory lock, Redis or extra service layer has been introduced.
