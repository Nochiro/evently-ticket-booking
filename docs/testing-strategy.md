# Test-first engineering strategy

Status: Phase 1 foundation harness/tests now execute; future domain acceptance remains planned. No executable application tests existed or ran during Phase 0. [Traceability](requirements-traceability.md) defines planned cases; [Phase 0 report](phase-0-report.md) separates documentation checks from application evidence.

## RED, GREEN, REFACTOR

For each small behavior: name Rxx/Txx, write the acceptance statement and focused test, run it and inspect why it fails. A missing database, dependency or broken import is infrastructure failure, not proof of the intended business behavior. Preserve the genuine RED commit only after that distinction is clear. Implement the minimum behavior, rerun focused plus impacted tests, preserve GREEN. Refactor only with a concrete benefit, rerun tests and commit separately if changed. Do not generate a full service then write tests around it. Keep actual outputs and honest timestamps; no invented historical evidence.

Commit messages identify behavior and real AI contributors with two blank lines before trailers. Phase 0 has no test-driven code change or fabricated RED/GREEN commit. The owner approved the foundation commit and Phase 1; c33840e preserves that baseline. Subsequent authorized feature phases preserve actual TDD history; intentional RED commits may fail CI, the final submission head must pass.

## Layers and boundaries

| Layer | Tool / environment | What it proves |
|---|---|---|
| Unit | Pytest; no DB where unnecessary | Exact price math, normalization/policies, boundary rules with injected clock |
| API integration | HTTPX/FastAPI client + actual PostgreSQL | Parsing, auth/RBAC, error envelope, DTO privacy, route order and business responses |
| Persistence | Psycopg/SQLAlchemy, real PostgreSQL | Constraints, FK/unique races, transaction rollback, migrations, persistence |
| Concurrency | Independent connections/processes, real commits | Last-seat, duplicate cancel and administrator races; no process-local correctness |
| Frontend interactions | Vitest, RTL, user-event, jsdom | User-visible pending/conflict/error/keyboard behavior; mock HTTP boundary only |
| Browser smoke | Real built UI/API/PostgreSQL; automation preferred | Core customer/admin flows and routing across layers |
| Accessibility/responsive | Browser keyboard/zoom, contrast and screen reader checks | Real DOM/focus/layout at defined widths, beyond screenshots |
| Regression/security | Parameterized negative API tests and CI | Every protected route, ownership, JWT failures, no privilege/secret leakage |

Proposed organization in later phases: backend tests/unit, integration and concurrency; frontend tests beside features or a focused tests directory; browser smoke suite separate. Do not create empty test directories in Phase 0. Avoid testing implementation details, broad snapshots or asserting mock calls instead of user outcomes. HTTP mocks are appropriate for isolated UI interaction states, never for proving PostgreSQL correctness. Browser smoke must use real APIs and data.

## PostgreSQL harness

Start a dedicated test service/database matching development major and migration head. Use a separate credential/URL and an explicit test-environment marker; cleanup refuses a non-test DB name. Migration tests run on an empty disposable DB. Ordinary tests may use rollback/savepoint isolation where API sessions share the intended test transaction; race/commit/restart tests **must not** use that pattern. Use separate test database/schema per concurrent worker and release resources deterministically. No SQLite fallback or automatic skipping because PostgreSQL is unavailable: required integration CI fails clearly.

Commit seed data before starting race workers. Each worker obtains its own Session and physical DB connection; assert connection identity where useful. A start barrier releases contenders; a lock-holder handshake verifies the waiting path. Set bounded worker/join timeouts so a deadlock fails instead of hanging CI. Do not synchronize all 100 contenders at a barrier after checking out fewer than 100 pool connections; synchronize requests before checkout or provision enough capacity. Report pool/worker limits when interpreting contention results.

From a new connection, verify aggregate confirmed tickets, available/capacity, statuses, snapshots and no orphans after all workers finish. For 100 requests against 10 seats, infrastructure failures are not counted as the expected 90 business conflicts: report them as a failed/inconclusive run and investigate. Include separately launched API instances sharing one DB to rule out hidden process-local locks.

Fault injection targets a narrow persistence boundary after the first write, and a deterministic pre-commit failure. Do not mock the whole transaction/session. On exceptions inspect DB state using another connection. A network break during commit is a separate uncertain-outcome scenario; test no automatic replay and verify eventual database state instead of asserting rollback that cannot be guaranteed.

## Time, randomness and stable tests

Inject a clock returning aware UTC; production mutation adapter uses post-lock PostgreSQL clock_timestamp. Test just-before/exact/after start and a request that waited across the boundary. Seed UUIDs or compare invariant properties rather than ordering by random generation. Use deterministic event times and dataset sizes; avoid flaky sleep-based scheduling and live external network calls in correctness tests. Hash verification uses real Argon2id with test-appropriate documented parameters, plus one production-parameter verification check; never replace auth with a fake pass in security tests.

## CI and evidence

Backend job: locked install, Ruff check/format check, migration from empty, Pytest unit/integration/races and coverage. Frontend job: npm ci, ESLint, strict typecheck, Vitest interactions and production build. Integration job: Compose startup and real browser smoke where feasible. Pin reviewed GitHub Actions SHAs with minimal read permissions; no deployment secrets needed for checks. The Phase 1 CI file now exists; hosted execution remains unverified.

Proposed backend line target >=90% if feasible, plus deliberate branch coverage of auth/booking/cancel failures. Report measured lines/branches and gaps; never hide important modules or disable tests to inflate numbers. Frontend coverage should concentrate on state transitions and required interactions, not a ceremonial percentage. Manual browser evidence is acceptable only where the baseline permits it and must be labelled manual with actual steps/outcomes, not automated coverage.

Later `docs/test-report.md` records command, runtime/DB versions, date, exit code, passed/failed/skipped counts, coverage source, failures and limitations. Preserve useful raw command outputs without tokens/PII; CI links may supplement them. A planned command is labelled planned until actually run. At each phase run only relevant checks, broaden on a new risk, and stop at the owner review gate rather than advancing automatically.
