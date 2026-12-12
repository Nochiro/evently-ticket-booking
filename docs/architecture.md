# Proposed architecture

Status: approved design; Phase 1 implements only runtime/configuration/session/migration/health and shell infrastructure. Domain modules/schema below remain planned. Scope/authority: [baseline](../PROJECT_SPEC.md), [assumptions](assumptions.md), [ADRs](adr/README.md). Only foundation runtime is implemented; domain schema and deployment remain unimplemented.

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

Use synchronous route handlers with synchronous Psycopg/SQLAlchemy. FastAPI runs ordinary handlers outside its async event loop; never put blocking DB calls into async handlers. Authentication reads use a short-lived session returning an immutable principal; the mutation service opens a fresh session/transaction to avoid SQLAlchemy autobegin conflicts. Recheck current user/role at request authentication. A later role change affects subsequent requests; immediate revocation of already authorized in-flight requests is not promised. Each session is closed, never shared between threads.

## Proposed schema

All columns listed are NOT NULL unless marked nullable. UUIDs are server-generated; timestamps are `timestamptz`, aware UTC. SQL and API bounds must agree. Constraint names are stable for error mapping/migrations.

| Table | Columns | Constraints and indexes |
|---|---|---|
| users | id UUID PK; name VARCHAR(100); email VARCHAR(254); password_hash TEXT; role VARCHAR(16); created_at timestamptz | Unique normalized email; nonblank name; email equals trimmed lowercase form; role in customer/admin |
| events | id UUID PK; event_code VARCHAR(40); name VARCHAR(160); venue VARCHAR(200); category VARCHAR(60); description TEXT nullable; event_datetime timestamptz; ticket_price NUMERIC(10,2); total_capacity INTEGER; available_seats INTEGER; created_at/updated_at timestamptz | Unique normalized code; nonblank strings; price >=0; capacity >=0; available between 0 and capacity; index (event_datetime,id) |
| bookings | id UUID PK; user_id UUID FK users; event_id UUID FK events; tickets INTEGER; unit_price_snapshot NUMERIC(10,2); total_price NUMERIC(20,2); booked_at timestamptz; status VARCHAR(16); cancelled_at timestamptz nullable | Both FKs ON DELETE RESTRICT; tickets >0; money >=0; total=snapshot*tickets using NUMERIC multiplication; status confirmed/cancelled; confirmed iff cancelled_at IS NULL; cancelled_at >= booked_at when present |

`users 1 -> many bookings`, `events 1 -> many bookings`. Index bookings `(user_id, booked_at DESC, id)` and `(event_id, status)` for ownership/history and event-booking checks. The event/status index also serves event FK lookups; unique code/email constraints supply their indexes. Do not add redundant indexes or full-text/trigram infrastructure preemptively. Category indexing is a measured follow-up: lowercase exact matching may need a functional index if query plans justify it.

`NUMERIC(20,2)` holds the maximum total: 99,999,999.99 * 2,147,483,647 = 214,748,364,678,525,163.53. Use Decimal for calculation and fixed two-place strings at HTTP boundaries. Never rely on NUMERIC's automatic rounding to validate excessive input precision. Strict API validation rejects it first.

No DB check uses `now()` to enforce future events: records legitimately become historical. Time rules belong to the transactional service. Row constraints cannot enforce the cross-table inventory equation; every writer follows ADR-002, and tests verify the equation directly. No deletion of users is exposed; migrations/admin maintenance must also preserve history.

## Transaction ownership

The service encloses read-lock-validate-write in one `Session.begin()` scope. Event locks precede booking locks. Responses are constructed from committed state after successful commit, with no unplanned lazy DB reads. Any exception rolls back and closes the session; route mapping never turns an uncommitted write into success. See [ADR-002](adr/002-postgresql-transactions.md) for race, time and failure semantics.

## Runtime and delivery plan

Phase 1 will introduce Compose services for PostgreSQL, explicit one-shot migrations, API and frontend, plus an isolated PostgreSQL test service/profile. Readiness waits for database connection and applied schema; migrations run once before the API, not separately in every worker. Development DB uses a named volume; test data uses a distinct ephemeral volume/database. Never share a test URL with real data.

The frontend dev server proxies `/api`; deployed static assets and API should use the same origin where practical. The API remains stateless except PostgreSQL. Keep DB private in production, bind local development ports to loopback, use environment configuration and non-root containers where supported. No image pulls, containers, migration scaffolding or workflows were created in Phase 0.

CI will run backend lint/tests against the same PostgreSQL major, frontend lint/types/tests/build, migration-from-empty verification and smoke checks. Pin toolchain, lock transitive dependencies and pin reviewed Actions revisions. Actual startup commands and screenshots belong in README only after verified. Architectural scaling limits and triggers are in [scaling strategy](scaling-strategy.md).

Phase 1: migration completion gates API startup; health probes verify both services. Tests have separate credentials, tmpfs/network and URL/server identity guards before cleanup. No domain tables exist. Non-root images copy source and rebuild after edits; live-reload mounts remain a later convenience. CI is authored but has no hosted run.
