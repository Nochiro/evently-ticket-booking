# Working contract

Read the entire `PROJECT_SPEC.md`, `DESIGN.md`, `docs/api-contract.md`, `docs/assumptions.md` and relevant `docs/adr/` records before changing behavior. The user's Phase 0 request approves the planning baseline despite its older "proposed" header. Original assessment PDF > FAQ > approved baseline/decisions. Both supplied PDFs in `docs/reference/` were read completely during final Phase 0 review; see `docs/phase-0-report.md`. Distinguish official requirements from our chosen stack/policies and optional enhancements. Keep reference PDFs and unreviewed original AI archives out of publication.

## Scope and phase gates

- Phase 0 is documentation only. Stop for owner review before the first commit and before Phase 1. No remote, push, publication, deployment, global installs or history rewriting without explicit authorization.
- P0 correctness and official flows precede P1; P2 requires evidence and approval. Do not silently change business policies, API, dependencies or accepted decisions. Record a proposed change and its trade-offs first.
- Work must be original. Do not import previous projects, other assessment solutions or third-party application implementations. Reference documentation is allowed; external skills/install scripts require owner approval.
- Keep modules small and explainable. Use typed boundaries, single responsibility, composition, explicit transaction ownership and minimal duplication. Avoid generic repositories, ceremonial interfaces, speculative scaffolding and process-local inventory locks.

## Genuine TDD and evidence

- Trace each feature to Rxx and planned Txx IDs in `docs/requirements-traceability.md`. Define expected behavior before implementation.
- RED: write a focused test, run it, confirm the intended missing-behavior failure, then preserve a genuine RED commit. Infrastructure failure does not count as RED.
- GREEN: implement only the behavior required, run focused and relevant regression tests, commit separately. REFACTOR only when there is a real improvement; rerun tests and preserve that commit. Do not manufacture, backdate or squash away this sequence.
- Use real PostgreSQL for DB, API, rollback and concurrency tests. Separate connections and synchronization barriers must exercise real commits. Do not substitute SQLite, mocked persistence or shared-session concurrency tests.
- Run relevant Ruff/Pytest, ESLint/strict TypeScript/Vitest, production build and browser checks as phases introduce them. Report actual commands, exit codes, failures/skips, counts and limitations. No invented coverage or test history; no weakened assertions to obtain green.
- Review diffs, migrations, secrets, requirement coverage and AI records at each gate. Record observed results separately from planned acceptance tests.

## Architecture and invariants

- Modular monolith: auth/users, events, bookings. HTTP adapters validate/map errors; services enforce business rules and own transactions; focused data access uses SQLAlchemy. Never expose unrestricted ORM objects.
- Preserve all eleven mandatory methods/paths and `tickets` / `seats` payloads. Register `/api/events/search` before dynamic IDs; all event/booking routes require authentication. Role and ownership checks are server-side.
- PostgreSQL is inventory authority: `0 <= available_seats <= total_capacity`, and available equals capacity minus confirmed tickets. Booking plus decrement and cancellation plus restoration commit or roll back together. Success follows commit.
- All event mutations acquire the event row first; cancellation then locks the booking. Re-read values under lock, check time after waiting, never share sessions between requests/threads, keep external I/O outside transactions. Follow ADR-002 for time and ambiguous failure semantics.
- Use `timestamptz` / aware UTC and exact Decimal/NUMERIC, serialize money as decimal strings. Preserve booking price snapshots and history; no cascading deletion of bookings.

## Security and product quality

- Strictly reject bool/string/fractional quantities, unknown protected fields and privilege injection. Normalize email/code consistently with DB uniqueness. Use parameterized queries and literal substring search escaping.
- Argon2id, fixed JWT algorithm, expiration/subject verification, current user/role lookup. No raw passwords, hashes, tokens, secrets or unnecessary PII in responses/logs/exports. Environment secrets, exact CORS allowlist, safe production configuration.
- Follow `DESIGN.md`: original Evently editorial identity, real API-backed flows, mobile responsiveness, keyboard/focus/status accessibility, accessible contrast and reduced motion. No fake metrics, inert controls or claimed payment processing.
- Preserve all assessment-related original AI sessions using `prompts/README.md`; update inventory immediately and identify missing exports. Do not access unrelated sessions or treat a prompt summary as full history.
- Descriptive commits name the actual change; every AI-assisted commit includes only contributing tools, with two empty lines before `Co-authored-by` trailers. Never claim generated work was manual. Confirm earlier planning provenance before adding its attribution.
