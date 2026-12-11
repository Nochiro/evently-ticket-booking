# Event Ticket Booking System — Master Project Specification

**Version:** 1.2 | **Date:** 2026-12-11 | **Status:** Approved baseline; Phase 1 amendments in docs/assumptions.md
**Assessment:** Incubyte TDD Kata | **Deadline:** 13 December 2026, 22:00 IST (FAQ)
**Audience:** Project owner, Codex and reviewers. This is a build contract, not evidence that anything has been implemented.

## 1. Mission and authority
Build an original, complete, responsive ticket booking SPA with a reliable REST API and PostgreSQL. Demonstrate software craftsmanship, genuine test-first development, security, transactional correctness, product thinking, reproducibility and explainable decisions. Prefer a small correct system to a large fragile one. No feature or technology exists merely to impress reviewers.

Authority: (1) original assessment PDF, (2) Incubyte pre-placement FAQ, (3) this specification and approved ADRs. Escalate conflicts; never silently change official requirements. P0 is our delivery baseline (includes additional engineering commitments); P1 is ordered enhancement work; P2 is conditional scaling work. The inferred edge cases below are proposed tests, not leaked or official hidden tests. Owner approval is required for changes to business semantics, scope or major dependencies.

## 2. Official requirements traceability
Source: `DOC-20261210-WA0052(1).pdf`, pp. 1–4. FAQ: `Incubyte pre-placement talk FAQ.pdf`, pp. 1–2. Preserve source documents locally; do not publish assessment material without permission.

| ID | Official requirement | Acceptance evidence |
|---|---|---|
| R01 | Approved REST backend and persistent database | FastAPI + real PostgreSQL, restart persistence test |
| R02 | Register, login, token authentication | Auth API tests and UI flows |
| R03 | Protected upcoming event list and search | Auth and filter tests |
| R04 | Admin create/update/delete and add seats | Role tests and admin UI |
| R05 | Event unique ID, unique event code, name, venue, category, date/time, ticket price, seats available | Schema, constraints, validation tests |
| R06 | Positive whole-number booking quantity, no overbooking, no past events | Transaction and boundary tests |
| R07 | Booking stores user, event, tickets, total price at booking, booking timestamp, confirmed/cancelled status | Persistence and price-change tests |
| R08 | Owner-only cancellation before start, restore seats once | Ownership, time and repeat-cancel tests |
| R09 | React, Tailwind, HTML5, CSS3 SPA; auth, discovery, booking, My Bookings, admin flows | Browser walkthrough and UI tests |
| R10 | Disable booking for sold-out/started events; cancellation only when eligible | UI and server tests |
| R11 | Genuine Red-Green-Refactor Git history; meaningful high coverage; clean SOLID code | Commits and actual test report |
| R12 | Fresh repository, descriptive commits, no copied code | Git history review |
| R13 | AI co-authorship, detailed My AI Usage, every original AI session | Commit audit and prompts/ audit |
| R14 | README setup instructions, screenshots, test report, public GitHub or Git bundle | Submission checklist |
| R15 | Optional live deployment | Verified deployed URL if implemented |

FAQ explicitly values implementation quality, clean organization, SOLID, CI/CD and deployment; craft round focuses on reasoning and requirement questions. These are not a published scoring rubric.

## 3. Architecture and stack (P0)
- Python/FastAPI, Pydantic, SQLAlchemy 2-style ORM, PostgreSQL, Alembic, JWT, Argon2id password hashing. Prefer synchronous SQLAlchemy sessions and ordinary synchronous route handlers for straightforward transaction reasoning; do not block an async event loop with synchronous I/O. Confirm supported versions, pin dependencies and commit lockfiles.
- React + TypeScript (strict) + Vite + Tailwind, semantic HTML5/CSS3. React Router or equivalent small routing solution; typed API client. Avoid global state libraries unless necessary.
- Pytest, HTTPX/FastAPI test client, real PostgreSQL integration tests; Vitest + React Testing Library. Ruff, ESLint, TypeScript checking, production frontend build.
- Docker Compose, GitHub Actions CI. One command to start frontend/backend/database; named persistent DB volume; database readiness and explicit migrations before app starts. No SQLite test substitute for concurrency or PostgreSQL-specific behavior.
- Modular monolith: auth/users, events, bookings; routes handle HTTP and validation, services enforce business rules and transaction boundaries, repositories/data access handle persistence. No unnecessary abstract interfaces, generic repositories or dependency layers. Explicit dependencies and injectable clock. Do not mix ORM objects directly into unrestricted responses.
- PostgreSQL is the inventory authority. Stateless API instances can be replicated later; no process-local inventory locks or caches as correctness mechanisms.

```text
Browser (React) -> REST API (FastAPI)
                       -> auth / events / bookings services
                       -> SQLAlchemy data access -> PostgreSQL
CI -> lint + typecheck + tests + build
Docker Compose -> reproducible local environment
```

### ADRs and trade-offs
Write concise ADRs with context, alternatives, decision, negative consequences, mitigation and conditions for reconsideration. Keep actual reasoning, not retrospective filler.

| Choice | Benefit | Cost / alternative |
|---|---|---|
| FastAPI | Typed contracts, validation, OpenAPI | Assemble auth and persistence ourselves; Django offers more built-ins |
| PostgreSQL | Transactions, constraints, row-level locking | Operational overhead vs SQLite; MySQL also viable |
| SQLAlchemy/Alembic | Explicit transactions, maintainable persistence, versioned schema | ORM/migration complexity vs raw SQL |
| Modular monolith | Simple deployment and atomic cross-module operations | Shared scaling and release unit vs microservices |
| JWT | Token auth, stateless verification | Revocation and token handling complexity vs sessions |
| Argon2id | Memory-hard password hashing | Resource cost; tune and measure vs bcrypt |
| React/TypeScript/Tailwind | Required React/Tailwind, typed components, consistent styling | Build complexity and utility verbosity |
| Docker/CI | Reproducible setup and automated verification | Build/runtime resource overhead |
| Row locking | Simple inventory correctness | Contention on popular events; measure before optimizing |

## 4. Mandatory API contract (P0)
Use exact official routes. FastAPI uses `{id}` internally for the PDF's `:id` notation. All event and booking routes require authentication. Optional additive routes cannot replace official ones.

| Method | Path | Access | Proposed success |
|---|---|---|---|
| POST | /api/auth/register | public | 201 |
| POST | /api/auth/login | public | 200 |
| POST | /api/events | admin | 201 |
| GET | /api/events | authenticated | 200 |
| GET | /api/events/search | authenticated | 200 |
| PUT | /api/events/{id} | admin | 200 |
| DELETE | /api/events/{id} | admin | 204 |
| POST | /api/events/{id}/book | authenticated | 201 |
| POST | /api/events/{id}/add-seats | admin | 200 |
| GET | /api/bookings/me | authenticated | 200 |
| POST | /api/bookings/{id}/cancel | booking owner | 200 |

Proposed additional endpoints: GET /api/events/{id}, GET /api/auth/me, GET /health/live, GET /health/ready (minimal safe output). Register static `/search` before dynamic `/{id}`. An admin-only listing for past/archived events is optional if needed for management.

Booking body exactly supports `{"tickets": 2}`. Add-seats supports `{"seats": 50}`. Reject floats, booleans, numeric strings, nulls and nonpositive values using strict integer validation. Define finite documented limits on input sizes and quantities without inventing a small arbitrary ticket cap. Search supports name, venue, category, date range and price range, combined filters with AND semantics; case-insensitive name/venue, documented category matching; date-only IST day bounds (upper exclusive), inclusive aware-datetime/price bounds; reject reversed ranges. Upcoming means strictly future according to the server clock, including sold-out events. Stable ordering by event datetime then ID. Publish query parameter names in OpenAPI. Proposed names: name, venue, category, date_from, date_to, price_min, price_max. If pagination is added, preserve access to every result and document response shape.

Proposed errors: 401 absent/invalid/expired token, 403 forbidden role, 404 missing resource (also non-owned booking to avoid ID disclosure), 409 duplicate code/email or business-state conflict, 422 malformed/invalid fields. Use a stable error envelope with machine-readable code and human-readable message; no stack traces or internal SQL. Normalize validation errors and document contract. Never change inventory on failed requests.

## 5. Data model and business semantics
Use UUID or integer IDs consistently (proposed UUIDs); migrations define constraints and indexes. UTC timezone-aware timestamps (PostgreSQL timestamptz), ISO 8601 API values with offsets; reject ambiguous naive timestamps. Display local timezone clearly. Use Decimal/NUMERIC for money, not floats; proposed INR and two decimal places, nonnegative price (free events permitted). Serialize exact decimal strings and use safe display formatting in UI. Document supported bounds and currency.

| Table | Fields / constraints |
|---|---|
| users | id PK, name, normalized email UNIQUE NOT NULL, password_hash, role constrained to customer/admin, created_at |
| events | id PK, event_code UNIQUE NOT NULL (trim + uppercase proposed), name, venue, category, optional description, event_datetime, ticket_price NUMERIC, total_capacity, available_seats, created_at, updated_at; capacity >= 0; 0 <= available_seats <= total_capacity; price >= 0 |
| bookings | id PK (also booking reference or separate unique reference), user_id FK, event_id FK, tickets > 0, unit_price_snapshot >= 0, total_price >= 0 and equals snapshot * tickets, booked_at, status confirmed/cancelled, cancelled_at nullable with status consistency |

Index events by datetime, category where useful; bookings by user/date and event/status; unique indexes for codes/emails. Avoid redundant indexes; review query plans if needed. Foreign keys restrict destructive deletion of booked events/users. Store no raw passwords. Do not cascade-delete financial/booking history.

### Approved policies for unspecified cases (Phase 1 owner review)
- Public registration always creates customer, never accepts privilege elevation. Provision admin via explicit environment-backed seed/CLI, no hardcoded production password; seed repeatable and safe.
- Event create accepts initial available seats; capacity initialized to that amount. Admin add-seats increments capacity and availability atomically. Do not allow arbitrary available-seat mutation through PUT. If capacity editing is exposed, compute availability from active reservations and reject capacity below confirmed tickets. Keep add-seats route regardless.
- Event deletion permitted only when no booking history exists; otherwise 409 with explanation. Do not silently erase or cancel bookings. No event-cancellation workflow required; if introduced later, define refund-free behavior explicitly.
- Price updates do not alter historical bookings. Event time edits with existing confirmed bookings: reject changes to scheduled time by default to avoid silently changing cancellation eligibility; other metadata edits allowed subject to validation. Document this product assumption.
- Reject creation of past events and scheduling updates into past (proposed); expired events cannot be booked/cancelled; historical bookings remain visible. At exact start instant both operations are forbidden.
- No payment gateway, refunds, seat maps, temporary holds, email verification or password reset required. Booking confirmation is not proof of payment. Repeated intentional bookings allowed; accidental retries addressed by optional idempotency.

### Atomic operations and concurrency (P0)
Book: begin transaction; lock event row (`SELECT ... FOR UPDATE`), re-read availability, price and current time after lock; validate event exists, future and sufficient seats; decrement inventory and insert booking with price snapshot; commit together; rollback on any error. Return success only after commit. Alternative conditional atomic UPDATE is acceptable with ADR and equivalent tests.

Cancel: read booking identifier/ownership, then acquire event row and booking row in consistent order; recheck ownership, confirmed status and current time under locks; mark cancelled and restore quantity atomically. Concurrent cancellation restores once. All mutations affecting the same event (book, cancel, add seats, capacity edit, delete) follow consistent lock ordering and revalidation. Avoid external I/O inside transactions. Handle deadlocks/timeouts safely (bounded retries only when appropriate; do not replay ambiguous commits). Never use a shared ORM session across requests/threads.

Invariant: available_seats = total_capacity - sum(tickets for confirmed bookings), including historical events. DB constraints guard bounds; cross-table invariant maintained transactionally and verified in integration tests. Use separate DB connections and synchronization barriers for concurrent tests; don't rely on sleeps alone.

## 6. Security baseline (P0)
- Validate inputs at API boundary; parameterized ORM queries; no raw concatenated SQL; escape wildcard literals for search if literal substring semantics are intended.
- Argon2id hash and verify via established library. Normalize email consistently; document password min/max and allow passphrases. Never log password/token/hash; generic invalid-login message.
- JWT signed with secret from environment, fixed allowed algorithm, verified signature and expiration, valid subject; validate user existence and current role server-side. Use short access-token lifetime (proposed 30 minutes), no refresh required. Browser holds token in memory by default; refresh requires re-login unless a securely designed persistence mechanism is explicitly adopted. Logout clears auth state; note stateless token remains valid until expiration. HTTPS for deployed app.
- Strict CORS allowlist; no wildcard credentials; enforce authorization at server not merely hidden buttons. Avoid unsafe HTML rendering. Protect admin actions and all ownership queries. Do not expose private emails or password hashes in event/booking responses.
- .env.example only placeholders; secrets ignored; fail safely on missing production secrets; no credentials in screenshots, logs or AI exports. Production demo admin credentials must not be published; provide controlled reviewer access separately if needed.
- P1: login/registration and booking rate limiting, bounded request sizes, deployment security headers. Document token revocation and abuse limitations if not implemented.

## 7. Hidden-edge-case acceptance matrix
These are inferred adversarial and boundary scenarios, not official hidden tests. Each P0 behavior needs a meaningful automated test; use table-driven tests where readable. Include negative assertions that rows and inventory remain unchanged.

| Domain | Cases |
|---|---|
| Registration | Valid user; duplicate normalized email; simultaneous duplicate registration; invalid email; empty/whitespace name; malformed payload; oversized input; role injection; password never returned or stored raw |
| Login/token | Wrong password, unknown account, expired/tampered/malformed token, wrong algorithm, missing bearer, deleted/nonexistent subject, ordinary user accessing every admin endpoint |
| Events | Duplicate normalized code on create/update; unchanged own code allowed; concurrent duplicate code; missing event; blank required fields; invalid price, negative/fractional capacity, invalid timestamp; add seats to sold-out event; add seats zero/negative/fractional/bool/string; delete with bookings rejected; failed update leaves old fields intact |
| Search | Each of five official filters independently and in combination; case behavior; exact range boundaries; reversed ranges; zero price; no results; special characters; no past events; sold-out still listed; stable order; protected route; /search not treated as ID |
| Booking | 1 ticket; exact available quantity; multiple tickets; zero, negative, fractional, bool, string, missing, null, huge values; sold out; exceeds seats; missing event; just before/at/after start; price snapshot after update; persistent record and server-computed total; client-supplied user/price ignored or rejected |
| Cancellation | Owner before start; other user/admin forbidden if not owner; missing booking; double cancel; already started; exact start; restored seats equal booked count; cancelled record retained; price history unchanged |
| Concurrency | Two clients last seat; 100 valid one-ticket requests against 10 seats (10 succeed, 90 business conflicts if no infra failures); concurrent booking/cancel/add-seats; two cancellations same booking; booking racing event delete or capacity change; price update racing booking; transaction rollback after decrement or status update; no negative inventory or orphan booking |
| Database | Unique/FK/check constraints enforced directly; Alembic upgrade on empty DB; restart persistence; clean test isolation; all invariant checks after races; no partial writes |
| Frontend | Auth form errors; 401 clears session; navigation permissions; loading/empty/error/retry; sold-out/start disabled; quantity controls; booking conflict refreshes inventory; duplicate-click prevention; cancellation confirmation and stale eligibility; keyboard/mobile layouts; admin add/update/delete/add seats; actual API integration |
| P1 idempotency | Same key/same request returns original result; same key/different payload conflict; scope key to user and operation; concurrent retries create one booking; don't cache failed or ambiguous outcomes without documented policy |

Use injected clock or fixed timestamps to test boundaries; no flaky wall-clock assumptions. Unit tests for pure logic; integration tests for actual DB and routes. Mock only genuine external boundaries, not DB correctness. Test rollback by deterministic fault injection. Add at least one full browser smoke path (register/login -> discover -> book -> cancel; admin manage) using browser automation if feasible, otherwise document manual evidence. No fabricated test results.

## 8. Original frontend design brief (P0)
Working brand: **Evently** (provisional, not a third-party brand claim). Create root `DESIGN.md` before implementation. Original visual direction: editorial event-discovery marketplace, warm paper background and ink typography, vivid coral accent, subtle forest green for availability, strong event photography or original category art. Distinctive ticket-shaped booking summaries, date blocks and asymmetric featured-event composition; restrained motion. Avoid default AI dashboard appearance, purple gradient hero, excessive glassmorphism, random icons, generic card-only pages, decorative charts or identical layouts for every page.

Proposed tokens (verify contrast): canvas #F7F5EF, surface #FFFFFF, ink #171C20, muted #53616A, primary #B83B2B with white text, success #216347, border #D8DAD5. Use 4/8px spacing scale, 12–16px radii, subtle borders, readable sans body and optional editorial display face with licensed fonts/fallbacks. Large headings only where meaningful. Use consistent icon family, not emoji as interface controls. Design original logo/wordmark and fictional seed content; use original/generated or appropriately licensed images with attribution, never scraped brand imagery. Keep assets local or provide robust fallbacks; no secret-bearing third-party URLs.

### Design resources (guidance only)
- https://github.com/VoltAgent/awesome-design-md — study how design-system documentation communicates tokens and layout patterns; do not import a brand's DESIGN.md verbatim or clone a brand.
- https://github.com/nextlevelbuilder/ui-ux-pro-max-skill — optional external design advisor for original design direction, responsive layout and UX critique. Both public repositories were inspected at README level on 2026-12-11 and advertise MIT licenses. This is not a review of all files, asset rights or executable safety.
- Do not fork, vendor or copy implementation from either repository or other developers into the assessment. Incubyte's originality rule is stricter than what an open-source license may allow. If using a skill externally, inspect its actual instructions, license and scripts, pin a reviewed revision, obtain owner approval before installation/execution, and record its use and all AI sessions. No unreviewed remote scripts or automatic third-party plugin installation. The design brief here works without installing either resource.
- Document references and design choices in DESIGN.md and My AI Usage. If a resource's output is derivative of a specific brand or project, reject it and create original work.

### Pages and interactions
| Page | Design and functionality |
|---|---|
| Sign in / register | Compact editorial split layout, clear form labels, inline validation, accessible password visibility |
| Explore | Featured upcoming event, category navigation, search and filter toolbar, event grid with date/venue/price/availability; responsive filter drawer |
| Event detail / booking | Strong event art, date/time and venue, quantity stepper with accessible input, server-validated price preview, sticky summary on desktop, mobile booking action |
| Confirmation | Distinct ticket-like receipt, booking reference, quantity, total and status; no payment claim |
| My Bookings | Upcoming and historical sections, clear status, cancellation eligibility, accessible confirmation dialog |
| Admin | Functional event table or mobile list, search, create/edit/delete and add-seats forms, clear destructive-action warnings; distinct from discovery UI |
| Error states | Auth expiry, 403/404, network failure, inventory conflict, empty list and no search results; actionable recovery |

No protected event data exposed on public landing page; static marketing content may be public. All official operations usable without Swagger. Backend is authoritative; refresh stale inventory on conflict. Prevent duplicate clicks, show pending state, avoid optimistic success for transactional operations. Never show fake metrics or nonfunctional buttons. Use real seeded API data rather than frontend mocks in normal operation.

Accessibility: target WCAG 2.2 AA design practices (not a claim of certified compliance); keyboard navigation, visible focus, meaningful labels, dialog focus management/Escape, semantic landmarks, accessible status announcements, contrast >=4.5:1 for normal text, don't rely only on color; reduced-motion support. Verify at 360, 390, 768, 1024 and 1440px; no horizontal overflow; reasonable touch targets (44px preferred). Test actual rendered pages, not just screenshot aesthetics. Use consistent loading skeletons, helpful error messages and empty states.

## 9. Clean code and engineering gates (P0)
- SOLID applied pragmatically: single responsibility, dependency boundaries, substitutable implementations where real alternatives exist; no ceremonial interfaces. Prefer composition, readable functions, clear names, typed contracts, explicit transaction ownership.
- DRY genuine duplication, KISS/YAGNI; no needless generic abstractions, huge controllers, god services, circular imports, dead code or placeholder TODOs in critical paths. Comments explain why, not obvious syntax. Keep secrets and PII out of logs.
- Lint/format backend, lint/typecheck frontend, compile production build, test both. Avoid disabling lint/type checks or suppressing failing tests to get green. Dependencies minimal, pinned and reviewed; scan for obvious vulnerabilities and secrets. Report known findings and limitations rather than claiming perfect security.
- Generate API docs automatically; README describes exact commands verified from a clean checkout. Docker Compose should work without local Python/Node setup except documented prerequisites. Health readiness includes DB connectivity; no exposed DB in production by default.
- Coverage target proposed: >=90% backend line coverage if feasible, meaningful branch coverage for booking/auth; report actual measurements and gaps. Coverage is not a substitute for assertions. Do not manipulate exclusions to inflate it.

## 10. TDD and AI workflow (mandatory)
1. For each behavior, identify requirement ID, acceptance criteria, failure modes and test plan before coding.
2. RED: write focused failing test, run it, verify failure is the expected missing behavior rather than broken infrastructure. Commit test with descriptive message and AI trailer as applicable.
3. GREEN: minimal implementation to satisfy test; run focused and relevant regression suite; commit separately.
4. REFACTOR: improve readability/structure without changing behavior; run tests; commit genuine changes if needed. Do not invent refactoring commits if no refactor necessary. Do not squash away TDD history. CI may fail on intentional RED commits; final branch must be green.
5. Human review: inspect diff and actual command outputs; explain trade-offs, tests, data flow and transaction boundaries. Don't blindly accept generated implementation. Record decision deviations. No fake logs, test counts, dates, coverage or historical commits.

Fresh repository; first commit after receipt of assessment. No reuse/copy of previous projects or other assessment implementations. No generated bulk code dump. All AI-assisted commits (planning, tests, code, debugging, docs) carry truthful attribution, including ChatGPT when its contribution is used. Follow official example with two empty lines before trailers:

```text
 test(booking): reproduce last-seat contention

Describe actual change and assistance.


Co-authored-by: Codex <AI@users.noreply.github.com>
Co-authored-by: ChatGPT <AI@users.noreply.github.com>
```
Use only tools actually involved in each commit. Preserve every assessment AI session, including earlier planning, this conversation, design advice, and Codex sessions. Store original exports/saved files or public share links in root `prompts/`; do not summarize, edit or convert. Official exceptions: redact credentials, personal information and local file paths. If a tool cannot export/store history, paste complete conversation and identify tool. Check link accessibility and privacy before submission. Never publish unrelated conversations. Start recording now, not retrospectively. README section exactly `My AI Usage`: tools, specific uses, human decisions/verification, reflection on impact and limitations. Do not claim manual work not performed.

## 11. Repository structure (guide, not mandatory scaffolding)
```text
PROJECT_SPEC.md
DESIGN.md
README.md
backend/
  app/ (core, api, auth/users, events, bookings, shared data access as needed)
  migrations/
  tests/ (unit, integration, concurrency)
  Dockerfile
frontend/
  src/ (pages, components, features, hooks, api, types, styles)
  tests/
  Dockerfile
docs/adr/
docs/architecture.md
docs/scaling-strategy.md
docs/security.md
docs/test-report.md
prompts/
screenshots/
.github/workflows/
compose.yaml
.env.example
.gitignore
```
Add load-tests/, monitoring/, performance report only if implemented. No empty folders or excessive skeletons solely for appearances. Use native tools to inspect Git state; do not overwrite unrelated files, rewrite history, push or make repository public without owner approval.

## 12. Delivery phases and timebox
Planning estimates only; not promises. P0 budget ~16 active hours with buffer, likely longer if infrastructure/debugging is difficult. Exam Saturday 13:00; preserve study time and final submission buffer. Sunday deadline 22:00 IST; aim to submit by 20:00. If behind, cut P1/P2 rather than official functionality or evidence.

| Phase | Gate | Estimate |
|---|---|---:|
| 0 | Fresh repo, spec approval, AI records, ADRs and API contract | 45 min |
| 1 | DB/migrations, test infrastructure, Compose baseline | 1 h |
| 2 | Auth and RBAC TDD | 1.5 h |
| 3 | Event CRUD, search, add seats TDD | 1.5 h |
| 4 | Booking/cancellation, rollback and real concurrency TDD | 2.5 h |
| 5 | Original DESIGN.md, frontend and UI tests | 3 h |
| 6 | Integration, security and regression checks | 1.5 h |
| 7 | Compose/CI clean-checkout verification | 1 h |
| 8 | README, screenshots, test report and AI audit | 1 h |
| Buffer | Debugging and submission | 2 h |

Total estimate 15h45m. Reserve submission time even if bonuses remain incomplete. At phase end report implemented requirements, actual test commands/results, failures, commits, changed decisions, risks and next phase. Owner reviews high-risk changes before proceeding. Do not implement entire project in one unreviewed pass.

## 13. P1 — ordered differentiators (only after core is stable)
1. Live deployment + automated deployment pipeline: choose provider only after checking current costs, supported PostgreSQL, HTTPS, secrets and sleep/limits. Verify real public URL and smoke tests; keep CI separate from deployment; no cloud charges without approval. FAQ explicitly values deployment/CI.
2. Structured logs, request IDs, consistent errors and health checks (basic error handling/health are P0 architecture needs, richer observability P1). Never log credentials or token data.
3. Locust load tests: record hardware, versions, worker count, dataset, duration, concurrency, throughput, p50/p95/p99, HTTP errors vs expected 409 conflicts and DB invariants. Test local or authorized deployed instance only; don't equate load results with production capacity. Repeat runs; report actual data, no fabricated charts.
4. Booking idempotency and rate limiting; ADR for retry semantics, storage and distributed limitations. Add tests before implementation.
5. Product improvements: downloadable confirmation, admin analytics using real data, pagination/sorting if needed. No fake payments or metrics.
6. Prometheus/Grafana if time: low-cardinality request duration/error and booking outcomes; no user IDs or event IDs in metric labels; protect monitoring endpoints. Report actual monitoring limitations.

## 14. P2 — scaling strategy, conditional only
Start with measurement, then optimize indexes/query shapes, connection pools and resource limits. Redis for read-heavy event catalog only if evidence supports it; define TTL/invalidation and never treat cache as booking authority. Nginx and multiple stateless API instances if throughput test justifies it; keep total DB connections bounded and shared token configuration. Distributed rate limiting if multiple instances require it. Background workers for justified asynchronous work; outbox/idempotent consumers if reliable notifications introduced. Read replicas for read-heavy queries with staleness policy; never use stale reads for booking decisions. Kafka only for justified event-streaming and delivery semantics. Kubernetes only for actual orchestration needs. Microservices only for independent scaling/ownership needs with explicit transaction and consistency trade-offs. No obligation to implement these. Document bottlenecks and triggers; do not claim scalability without tests.

## 15. Final acceptance / submission checklist
- [ ] Fresh original repository and all 11 mandatory endpoints, correct access and payloads.
- [ ] All official rules and full React/Tailwind flows, including admin add-seats and cancellation eligibility.
- [ ] Real PostgreSQL tests, migrations, persistence, constraints, rollback and concurrent correctness; no inventory corruption.
- [ ] Clean code, meaningful tests, actual Red-Green-Refactor commits, final CI green.
- [ ] Clean checkout runs via documented commands; Docker Compose works; no hardcoded secrets.
- [ ] Original accessible responsive frontend; screenshots from working app; no placeholders masquerading as features.
- [ ] Actual test report includes commands, environment, counts, failures/skips, coverage and limitations.
- [ ] ADRs, architecture, security and scaling strategy explain trade-offs and exclusions.
- [ ] Every original AI session preserved; every relevant commit attributed; README My AI Usage truthful.
- [ ] README includes setup for both frontend and backend, demo instructions, screenshots, API and test commands, known limitations; no claim of unimplemented features.
- [ ] Live deployment verified if delivered; otherwise clearly optional/not implemented.
- [ ] Review all tracked files and history for credentials/PII; verify submission artifact and access.
- [ ] Submit before 13 Dec 2026 22:00 IST using official form/link from assessment email.

Develop privately initially. Official options: public GitHub repository (verify public link) or Git bundle. For bundle, commit all work, run `git bundle create <your-full-name>.bundle --all`, then `git bundle verify <your-full-name>.bundle`; ideally clone bundle into a clean directory and verify startup/tests. Private GitHub link alone does not satisfy public-link option. Owner decides publication or bundle. Do not publish secrets or assessment PDFs.

## 16. Instructions for Codex at kickoff
Read this entire specification and approved DESIGN.md/ADRs before changing files. First inspect the fresh workspace and propose Phase 0 only: requirement traceability, proposed dependencies/versions, API contracts, business assumptions, test organization and history preservation method. Identify inconsistencies explicitly. Do not run external installers, deploy, publish, or modify unrelated files without approval. Keep decisions explainable to the owner. Execute subsequent phases in small test-first slices. Stop at phase gates with real evidence and clear risks. Never silently downgrade PostgreSQL, skip TDD, copy external implementations or promote P2 without approval.

**End goal:** A reviewer can run the project, inspect genuine development history, exercise every requirement, reproduce tests, and understand why each engineering decision was made. The owner can explain and modify the system independently of AI.

Phase 1 approval (11 December 2026) accepts A01?A18 with numeric/string exact price input, printable Unicode event codes, partial metadata PUT, date-only IST filters and 8?128 character passwords. [Assumptions](docs/assumptions.md) and [API contract](docs/api-contract.md) own these detailed semantics and supersede earlier proposed wording. Local commits and Phase 1 implementation are authorized; stop before Phase 2.
