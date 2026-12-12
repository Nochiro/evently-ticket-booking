# Phase 1 implementation and verification report

Updated 12 December 2026 (IST), including the resumed completion request. Scope: executable foundation only. The owner approved Phase 0/A01–A18/DESIGN.md, the first commit and Phase 1. Stop for review before Phase 2. This report records observed results; future domain acceptance cases remain planned.

## Environment and delivery

Existing workspace/repository: `D:\Event Booking Project`, main, initially zero commits/no remote. No replacement repository or history rewriting. Foundation commit: `c33840ea6b90e78f624ea937d3e88cb303859403`, with the exact owner-specified message and confirmed Codex/ChatGPT trailers. Other implementation commits credit Codex only.

Docker Desktop 4.93.0, Linux Engine 29.8.1, Compose 5.5.1; storage setting and VHDX files verified under `D:\Docker\DockerDesktopWSL`. Initial free bytes: C 20,976,300,032 (~20.98 GB), D 141,879,996,416 (~141.88 GB). Later observed sample: C 19,669,721,088, D 141,778,210,816. Native tools were inspected; application tooling runs in containers. No global installs/configuration changes, remote, push, publication, deployment, unrelated cleanup or access to the Incident Postmortem Copilot project.

Exact versions/digests are in [dependencies](dependencies.md) and committed locks. Runtime: Python 3.14.11, Node 24.24.0/npm 11.21.3, PostgreSQL 17.12. Backend: FastAPI 0.167.0, SQLAlchemy 2.1.10, Alembic 1.20.1, Pydantic 2.14.4/settings 2.16.4, Psycopg 3.3.10, Uvicorn 0.56.0. Tests: Pytest 9.2.0/cov 7.1.0, HTTPX 0.28.1, Ruff 0.17.7. Frontend: React 19.3.1, TS 6.0.3, Vite 8.4.2, Tailwind 4.3.5, Vitest 5.1.2, RTL 16.3.3, ESLint 10.16.0. Browser runner: Playwright 1.66.0 with existing Edge 159.0.4402.55.

## Implemented and preserved

- Pinned Dockerfiles/Compose, Python/npm locks, typed settings, SQLAlchemy engine/session lifecycle, Alembic infrastructure, liveness/readiness, sanitized errors, exact CORS origins, Pytest/HTTPX and real PostgreSQL harness, strict frontend configuration and minimal accessible Evently shell/tokens.
- Development DB: persistent `evently_dev-data`, private development network and credentials. Test DB: separate user/database/credentials/network and disposable tmpfs, no published DB ports. Settings checks exact test host/name/user and forbids URL query overrides; fixtures verify actual PostgreSQL identity before cleanup. No SQLite/shared-session race substitute.
- Only `/health/live` and `/health/ready` are implemented application routes. All eleven mandatory business methods/paths and `tickets`/`seats` contracts remain documented and deferred. No domain models/tables/migrations introduced; `0001_environment` is a no-op revision establishing the readiness marker.
- Approved policy amendments are recorded in [assumptions](assumptions.md)/[API contract](api-contract.md): exact numeric/string price inputs, printable normalized Unicode codes, partial metadata PUT with protected inventory, date-only Asia/Kolkata day bounds (upper exclusive) plus inclusive aware datetime bounds, 8–128 character Argon2id password policy. Quantities reject `2.0`/`2e0`, strings, bools and fractions. These feature policies are documented, not prematurely implemented.

Main file groups: root Compose/env/line-ending rules; `backend/` configuration/application/migration/tests/lock; `frontend/` shell/tokens/test/toolchain/lock; `scripts/verify.ps1`; `.github/workflows/checks.yml`; separate `tools/browser/` lock/runner; six `screenshots/phase-1/` captures; existing contracts/environment/dependency/traceability/README and AI inventory/procedure updates. Git commit diffs give the exact file list.

## Executed checks

Commands below ran from the workspace unless noted. Each listed success exited 0; earlier failures are recorded separately. The Windows fail-fast script executes the individual container commands and aborts on any nonzero exit.

| Check / command | Observed result |
|---|---|
| `docker compose config --quiet` | Valid configuration; secrets not printed |
| `docker pull` pinned Python/Node/PostgreSQL tags | All available; image digests recorded and pinned |
| Container `uv lock`, `uv sync --locked`, `uv pip check` | 33 installed packages, compatible; lock committed |
| Node-container `npm install --package-lock-only`; image `npm ci` | 234 frontend packages installed; 241 audited, zero reported npm advisories, no peer overrides |
| Browser runner `npm.cmd ci` | 2 packages installed, 3 audited, zero reported advisories; no browser/global install |
| `docker compose up -d --wait` | Development PostgreSQL, backend and frontend healthy; explicit migration service exits 0 |
| `docker compose run --rm migrate` / isolated-test `alembic upgrade head` | Fresh DB upgrade and no-op repeat succeed; test downgrade/re-upgrade confined to disposable test DB |
| `backend-test pytest --cov=app --cov-branch --cov-report=term-missing -q` | 38 passed, 0 failed/skipped/xfail; 1 unsuppressed Starlette deprecation warning |
| `backend-test ruff check .` | Pass |
| `backend-test ruff format --check .` | 12 files already formatted |
| `frontend-test npm run typecheck` | Strict TypeScript passes |
| `frontend-test npm test` | 1 file, 2 tests pass; no failures/skips |
| `frontend-test npm run lint` | ESLint passes with zero allowed warnings |
| `frontend-test npm run build` | Production build passes: 16 modules; JS 220.13 kB / gzip 68.90 kB, CSS 6.17 kB / gzip 2.17 kB |
| `scripts/verify.ps1` | Complete fail-fast workflow exits 0; live=`ok`, backend ready=`ready`, Vite ready proxy=`ready` |
| `tools/browser: npm.cmd test` | Six widths 320/360/390/768/1024/1440 pass; heading/landmarks, no horizontal overflow, keyboard skip/focus, readiness proxy, no browser exceptions; minimum rendered text contrast 5.21:1; reduced-motion preference/styles verified |
| Development-only temporary SQL marker | Value 83 survives entire 30-test suite and development DB restart; marker then explicitly removed. Tests touch only test storage |
| Committed fixtures and rollback tests | Two simultaneous physical PG connections have different backend PIDs and see committed value 7; injected session failure rolls back write and returns pool checkout count to zero |
| Saved-session checks | Phase 0 exact original verified/captured; phase0 CheckOnly exits 0; phase1 CheckOnly deliberately exits 1 while active, creating no misleading complete archive |

Coverage applies only to the small foundation, not future auth/events/bookings. Final backend result: 38 tests pass; 114/114 application statements, combined line/branch display 99%, one unexercised validation-location branch in errors.py. No coverage exclusions or assertions were weakened. The final regression command exited 0 in 5.72 seconds.

## Clean committed-source reproduction

Exported committed source `e9a9bc0` with `git archive` into ignored `.verification/`, without host dependencies, `.env` or archives. A separate `evently-phase1-verify` Compose project used fresh PostgreSQL storage, isolated networks and alternate loopback ports 18000/15173. Configuration/build/startup passed; 36 backend tests, 2 frontend tests and production build passed; both readiness probes returned ready. Docker build cache was available; this was not a cold-cache claim. Backend dependency installation had already been verified; frontend npm ci executed again during this build.

Verification services/networks were stopped/removed with project-scoped `down`; volumes/images were not pruned. The original `evently` services remain available for owner review. Later changes add only privacy regression assertions and evidence/docs, with no application/dependency changes from that reproduced snapshot.

## Genuine TDD evidence

| Behavior | RED commit and executed failure | GREEN commit and observed success |
|---|---|---|
| Safe PostgreSQL/test/CORS settings | `3850c70`: 16 DID NOT RAISE failures, 3 passes, exit 1 | `4e159f4`: 19 passes |
| Real DB/schema readiness and safe errors | `6bbdf79`: 8 failures for absent routes/CORS/envelopes, exit 1; PostgreSQL fixture connected | `ea5dab5`: 27 backend passes |
| Semantic Evently shell / keyboard entry | `53c0062`: 2 missing-landmark/skip-link failures, exit 1 | `f1d2245`: 2 frontend passes, types/lint/build pass |
| Connection override and invalid origin boundaries | `175343d`: 6 DID NOT RAISE failures, 19 existing passes, exit 1 | `405d52e`: 36 backend passes, Ruff/format pass |

`dd06538` establishes infrastructure/locks; `e9a9bc0` records DB/isolation/browser/Windows/CI verification; `810e7e7` preserves the passing startup-error privacy assertions. Infrastructure checks are not fabricated business RED evidence. Additional startup-error privacy assertions passed against existing behavior; no implementation change or invented RED is claimed. No speculative refactor was needed.

## Failures, limits and review gate

Initial sandbox Docker access was denied; authorized escalation reached the engine. An inline native quoting smoke command failed with SyntaxError and was replaced by actual test-module verification; it never counted as RED. Initial Ruff formatting, non-root `/app` cache permissions and a useless-expression lint finding were corrected; reruns passed. Alembic's path-separator warning was resolved explicitly. One **Starlette HTTPX deprecation warning remains**, unsuppressed; the selected transport works. No comprehensive Python CVE/image scan is claimed. Hosted CI is authored/pinned but has not run: there is no remote or push.

Browser evidence covers the minimal shell only; full product flows, visual acceptance, screen-reader/manual accessibility, authentication, domain constraints, booking rollback/races and all business endpoints remain future phases. No full design/compliance or booking-correctness claim.

AI-001 Phase 0: original saved JSONL preserved privately, 314 records/1,738,133 bytes, SHA-256 `81412d424144d2933439501a617eb8a29f6b256988ac4da489c71b8f72bb5189`. Earlier ChatGPT planning exports are still missing. AI-003 remains active, including the resumed request: complete capture must happen after the final response is saved. [Inventory](../prompts/session-inventory.md) and [procedure](../prompts/README.md) distinguish preservation from submission. Ignored private copies do not satisfy submission; review/publication decisions remain outstanding.

Run/start/stop commands are in [README](../README.md). Recommended next phase, **only after owner review**, is Phase 2 auth/RBAC TDD. No advancement is authorized by this report.

## Final repository audit

Staged review and `git diff --cached --check` pass. Audit inspected 72 intended tracked files and resolved 60 local Markdown links (zero missing); reference PDFs, original private transcripts, `.env`, dependencies and `.verification/` are untracked/ignored as intended. Both PDF SHA-256 values match the Phase 0 originals. No generated local password value or checked private-key/GitHub-token/AWS-key pattern was found in tracked files; this limited scan is not a security certification. All existing commits have truthful contributors and two empty lines before the trailers. No remote exists. Final Git status/hash are reported after the gate commit in chat.

The rebuilt final backend image independently ran all 38 tests with the same 99% combined coverage and one deprecation warning (exit 0, 3.00 seconds). Current generated OpenAPI lists only `/health/live` and `/health/ready`. Development PostgreSQL/backend/frontend are healthy; migration service exited 0. No feature phase was started beyond this foundation.

## Phase 2 authentication/RBAC — 12 December 2026 (IST)

Observed evidence, not planned acceptance: final `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` exited **0**. Its private local log is `.verification/phase-2-final-verification.log`; the earlier complete 133-test run is separately retained in `.verification/phase-2-verification.log`.

| Executed check | Final result |
|---|---|
| Compose config/build; locked uv install and pip check | Exit 0; 40 compatible installed Python packages |
| `docker compose --profile test run --rm backend-test ruff check .` | Exit 0 |
| Same runner: `ruff format --check .` | Exit 0; 29 Python files formatted |
| Same runner: `pytest --cov=app --cov-branch` | Exit 0; **137 passed, 0 failed/skipped**, 1 existing HTTPX deprecation warning; 94.28 s |
| Backend coverage (real CLI subprocesses included) | **97% combined**; 331 statements / 4 missed, 50 branches / 7 partial. Statement coverage 327/331 = 98.79%; no exclusions added |
| Frontend runner: `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build` | Each exit 0; **2 Vitest tests passed**, 0 failed/skipped; production bundle built |
| Development startup and live/ready/proxy HTTP checks | Exit 0; live=ok, ready=ready, proxied ready=ready |
| `npm.cmd test` in tools/browser | Exit 0; Edge 159.0.4402.55, all six widths 320–1440px, keyboard skip/focus, no overflow/browser errors, reduced motion and proxy pass; rendered text contrast minimum 5.21:1 |
| `docker compose run --rm --no-deps migrate alembic check` | Exit 0; no new upgrade operations |
| PostgreSQL identity/data check | Development `evently_dev`, migration `0002_users`, **0 users**; separate test target/user `evently_test` |
| Diff/secret/history review | `git diff --check` exit 0; 89 tracked files audited, no actual generated local secret found; .env/reference PDFs/private originals untracked; no remote |

The pytest command uses actual PostgreSQL 17.12. Tests verify empty/repeated/downgrade/re-upgrade migrations; direct UNIQUE/role/normalization constraints; independent committed duplicate-registration connections synchronized immediately before INSERT; password boundaries/hash verification; prohibited fields; generic login failure; malformed/tampered/expired/wrong-key/wrong-algorithm/wrong-issuer/audience/missing-claim/invalid-subject tokens; deleted users; current-role authorization; CLI idempotence/no promotion/no reset; rollback and safe API failures. The commit fault is injected before the physical commit and does not prove behavior after a real lost commit acknowledgement.

### Genuine development history

Focused RED commands were `docker compose --profile test run --rm --no-deps --volume 'D:\Event Booking Project\backend:/app' backend-test pytest <file> -q` (registration initially used `--build` rather than the source mount). `-x` was used for the initial registration/login/CLI failures; privacy and availability ran all focused cases. Each observed missing behavior preceded its implementation commit.

| Slice / requirements | Verified RED commit and observation | Verified GREEN commit / regression |
|---|---|---|
| Registration R02 T01–T03/T40 | `92d81ef`: 404 instead of 201 | `71cb9c4`: 68 passed |
| Login/JWT/current roles R02/R04 T04–T06/T09 subset | `7f6374b`: login 404 instead of 200 | `8467ddb`: 120 passed |
| Admin provisioning/production key R04 T09 | `9f724a2`: missing CLI; known test key accepted in production | `1a48c6f`: 129 passed |
| Shared validation/fixtures | Genuine refactor `a3b9c94`, no behavior added | 129 passed after refactor |
| Error privacy/OpenAPI R02/R11 T45/T61 | `90d408b`: 3 privacy/schema failures; CI key also accepted | `62c7d0c`: complete script, 133 backend/2 frontend passed |
| Known outage vs commit ambiguity A17/T45 | `7071b22`: 3 wrong-status failures (500 vs 503), existing commit safeguard passed | `1a505e0`: complete final script, 137 backend/2 frontend passed |

All commits have the correct Codex coauthor. Final audit found Git's default cleanup collapsed the required two empty lines to one in the first **ten** Phase 2 commits (`92d81ef` through `7071b22`). The owner explicitly approved the message-only correction on 12 December 2026. Those ten separators are now corrected; the two descendants retain their original messages. Every code tree, commit order, author/committer identity and original timestamp is preserved. The original twelve-commit history remains on `phase-2-before-trailer-correction` at `945d0f4`; the corrected equivalent tip is `55f13ea`. `git diff --exit-code phase-2-before-trailer-correction 55f13ea` exits 0. No squash, remote or push occurred.

The preceding evidence table retains the original IDs on which checks actually ran. Equivalent corrected IDs are mapped below; all twelve corrected trailers were verified. Tests were not rerun for message-only changes because the trees are identical. The first correction-script invocation stopped before Git mutation because Windows PowerShell lacked an encoding property; explicit UTF-8 byte-stream input resolved it. This evidence update also repairs the agent-added Phase 2 report section's Windows ANSI encoding to UTF-8, preserving the earlier report prefix and intended text.

| Original | Corrected |
|---|---|
| `92d81ef` | `9f2c80a` |
| `71cb9c4` | `1c91c5c` |
| `7f6374b` | `f97cde4` |
| `8467ddb` | `fd1fd6a` |
| `9f724a2` | `97deb3f` |
| `1a48c6f` | `ad60e51` |
| `a3b9c94` | `b076a1a` |
| `90d408b` | `79e4cb5` |
| `62c7d0c` | `60fb125` |
| `7071b22` | `f3c24eb` |
| `1a505e0` | `dcb6f68` |
| `945d0f4` | `55f13ea` |

Intermediate failures were retained honestly: the direct-role fixture initially exceeded VARCHAR length rather than exercising CHECK (changed to invalid role `owner`); the migration test assumed table enumeration order (changed to set equality); an HTTPX null-body test omitted JSON content type (made explicit); signing-key validation exposed its raw input before hide_input_in_errors was enabled. Initial Ruff findings were fixed. An inline benchmark failed on Windows quoting (exit 1), then the same measurement from a private script passed. None of these infrastructure/test-fixture errors substitutes for the verified missing-feature REDs above. Docker/git initially required sandbox escalation; no global install, remote, push or deployment occurred.

### Security and remaining gate limitations

A14 passwords preserve exact input, 8–128 Unicode characters; Argon2id RFC 9106 low-memory profile (64 MiB, time cost 3, parallelism 4) runs outside DB transactions with two concurrent operations per process. Five sequential local hash operations measured min/median/max 124.64/144.97/197.45 ms; verification 118.78/121.81/133.93 ms (exit 0). This is a small runtime sample, not throughput/abuse evidence. HS256 tokens require canonical UUID subject, integer iat/exp, issuer/audience and 30-minute expiry, with zero leeway; role claims cannot elevate privileges. The approved model has no disabled flag. Public registration is customer-only. The explicit CLI never promotes existing customers or resets existing admin credentials. Safe DTOs exclude hashes, and SQL/database failures are sanitized.

Coverage gaps remain in defensive non-email integrity failure handling, canonical-subject rejection and configuration/handler branches; CLI branches are partially covered even though every CLI statement is measured. No rate limiting, immediate revocation, refresh tokens, email verification, password reset or comprehensive CVE/security scan is claimed. T07/T08 and actual admin event-route protection await their feature phases; frontend auth pages and full browser auth/booking flows are deferred. The existing HTTPX deprecation warning is unsuppressed. CI configuration is updated but hosted CI was not run.

Native Phase 0/1 originals are privately preserved. Phase 2 remains active and requires post-final capture; earlier ChatGPT originals and submission/privacy review remain outstanding. See prompts/session-inventory.md. Stop here for Phase 2 owner review; Phase 3 is not authorized.

## Phase 3 event management/search — 12 December 2026 (IST)

The required complete `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` exited **0**. Private local output: `.verification/phase-3-verification.log`. Actual results:

| Check | Observed result |
|---|---|
| Backend `pytest --cov=app --cov-branch` on PostgreSQL | **340 passed, 0 failed/skipped**, 1 existing unsuppressed HTTPX deprecation warning; 144.54 s |
| Backend combined coverage | **98%**; 666 statements / 10 missed, 122 branches / 9 partial; no exclusions added |
| Ruff check / format check | Exit 0; 49 Python files formatted |
| Strict TypeScript, ESLint, Vitest, production build | Each exit 0; **2 frontend tests passed**, no failures/skips |
| Development migration/startup and live/ready/proxy | Exit 0; healthy at `0003_events`; HTTP checks return ok/ready/ready |
| `docker compose run --rm --no-deps migrate alembic check` | Exit 0; no new upgrade operations |
| Development/test isolation check | `evently_dev`: 0 users / 0 events; separate `evently_test` database/user |
| `npm.cmd test` in tools/browser | Exit 0; Edge 159.0.4402.55; all six widths 320–1440px, keyboard focus, no overflow/errors, reduced motion and readiness proxy passed; minimum text contrast 5.21:1 |

New tests trace R03/R04/R05 to T07/T09–T19, no-history T21, T22/T23 and event-only portions of T24/T40/T42/T45. They exercise real constraints, exact numeric/decimal-string prices, UTC/IST bounds, literal filters, partial updates, protected fields, strict quantities, overflow and rollback. Concurrent creation, duplicate updates and additions synchronize separate PostgreSQL connections at actual INSERT/UPDATE/lock statements and verify committed state. A lock-holder handshake plus `pg_blocking_pids` proves a real wait before advancing the injected clock. Production clock integration proves time advances within one transaction rather than freezing at its start.

### Genuine commit evidence

Focused runs used `docker compose --profile test run --rm --no-deps --volume 'D:\Event Booking Project\backend:/app' backend-test pytest <test files> -q`; initial REDs added `-x` (later ones also `--tb=short`). Each RED exited 1 for the intended behavior, not infrastructure failure.

| Slice | Verified RED | Verified GREEN |
|---|---|---|
| Creation/schema/constraints | `58f6765`: POST 404 instead of 201 | `73c9be7`: 91 focused passes |
| Catalogue/detail/search | `c9e6ad9`: GET catalogue 405 instead of 200 | `2a008a1`: 133 creation/discovery passes |
| Updates/deletion/add-seats | `5d53ca6`: PUT 405 instead of 200 | `9ba9ebd`: 97 mutation/discovery passes |
| Unsupported PostgreSQL text | `3cd04f5`: NUL metadata 500 instead of 422 | `8db7de8`: 137 focused text/clock/creation/mutation passes |

`2473726` adds 14 passing lock/failure/OpenAPI regression tests; no invented RED is claimed. Genuine refactor `d12509c` separates shared HTTP/ORM boundaries and consolidates event transactions; **245 relevant regressions pass afterward**. `be7bde3` strengthens an existing positive future-rescheduling assertion after coverage review: **1 targeted pass**, unchanged implementation/test count. Full verification coverage above was measured before this additional assertion; no new coverage percentage is inferred. All Phase 3 commits use verified verbatim Codex trailers, and published history remains an ancestor without rewriting. No Phase 3 push or hosted run occurred.

The gate review checks the 34 changed Phase 3 files: valid UTF-8, no actual generated local secrets/private artifacts detected, unchanged dependency manifests/locks and no application change after full verification. The strengthened test's Ruff/format checks also pass (exit 0). This targeted diff review does not claim a comprehensive security scan.

Initial nonfinite JSON assertions exposed 400 instead of 422; corrected parsing now returns sanitized validation errors. Initial Ruff findings were corrected. A first RED traceback included a test-only JWT header representation; event fixtures now mask authorization headers. No production secret is embedded in those fixtures. These failures are not substituted for the missing-feature REDs. Commit-failure injection occurs before physical commit; it verifies rollback/error classification and absence of retry, not an actual lost commit acknowledgement. Remaining coverage gaps include defensive Unicode/integrity paths, read-outage handling and existing auth/config branches.

**Deferred, not verified:** any-booking-history deletion prevention/FKs, confirmed-booking rescheduling restrictions, cancellation/booking behavior, inventory SUM invariants and booking/admin races remain Phase 4. Complete frontend pages and browser event workflows remain Phase 5. No dependency or business-policy change, booking scaffold or optional infrastructure was added. The existing shell browser regression is not a full product walkthrough.

Phase 3 runs in the original Phase 2 native thread. Complete post-final capture is pending: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File prompts/archive-session.ps1 -Session phase3`. Its active-session guard was checked and correctly refused premature capture (expected exit 1). Preserve the entire native JSONL, not a split/summary; previous ChatGPT originals and private submission review remain outstanding. **Stop at the Phase 3 owner review gate; Phase 4 and pushing these commits require owner approval.**

## Phase 4 transactional booking engine — 12 December 2026 (IST)

Before implementation, the owner-authorized Phase 3 publication audited all 38 reachable main commits / 219 blobs (1,325,193 bytes): no flagged credentials, actual local secrets, private transcripts or reference PDFs. GitHub CLI is unavailable; the existing Git credential helper authenticated the private repository. Explicitly pushed only `main` with tag following disabled. Remote HEAD matched `cf6aecfbbd4cb2a6c5a3dcc9f87814ed34a85c1c`; GitHub had only `refs/heads/main`. [Hosted Phase 3 CI](https://github.com/Nochiro/evently-ticket-booking/actions/runs/48943809552) completed successfully. No backup references or Phase 4 commits were pushed; no published history was rewritten.

The final sequential `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` exited **0**. Output is retained privately in `.verification/phase-4-verification.log`.

| Check | Observed result |
|---|---|
| PostgreSQL backend `pytest --cov=app --cov-branch` | **447 passed, 0 failed/skipped**, 1 existing unsuppressed HTTPX deprecation warning; **200.19 s** |
| Combined backend coverage | **98%**; 795 statements / 11 missed, 138 branches / 9 partial; no exclusions added |
| Ruff check / format check | Exit 0; **63 Python files** formatted |
| Strict TypeScript, ESLint, Vitest, production build | Each exit 0; **2 frontend tests passed**, no failures/skips |
| Compose migration/startup and HTTP live/ready/proxy | Exit 0; `0004_bookings`, ok/ready/ready |
| `docker compose run --rm --no-deps migrate alembic check` | Exit 0; no new upgrade operations |
| Database isolation | `evently_dev` / user `evently_dev`: **0 users, 0 events, 0 bookings**; separate `evently_test` / user `evently_test` |

### Transactions and concurrent outcomes

R06–R08 / T25–T39: strict positive JSON integers, exact maximum totals, free tickets, server ownership, persisted monetary snapshots, current event metadata, private stable history and owner-only cancellation are exercised. Cancellation preserves records and prices, restores exactly once, rejects other owners (including admins), and rejects at/after start. T20/T21/T24 complete the Phase 3 deferrals: any history blocks deletion, confirmed bookings block changed schedules, cancelled-only history permits future rescheduling. PostgreSQL constraints/FKs reject invalid tickets, totals, prices, statuses/timestamps and orphaning/deletion; T42 upgrades Phase 3 data and checks disposable downgrade/re-upgrade and metadata drift.

Races use separately started ASGI application instances and database pools within one test process, committed fixtures, independent physical PostgreSQL connections and barriers at actual event-lock statements. Ordered cases hold the first request's lock until `pg_blocking_pids` confirms the second is blocked. No process-local inventory lock is used. Observed results:

- Last seat: **one 201 / one 409**, one confirmed ticket, zero available.
- 100 one-ticket requests, ten workers, two applications, ten seats: **10 successes / 90 INSUFFICIENT_SEATS conflicts**, no infrastructure failures.
- Duplicate cancellation: **one 200 / one ALREADY_CANCELLED 409**, one restoration and retained cancelled history.
- Mixed booking/cancellation/addition: all three succeed; capacity 8, available 7, one confirmed ticket and one retained cancelled booking.
- Both observed serial orders pass for booking versus cancellation, seat addition, price update, deletion and rescheduling; cancellation versus rescheduling also rechecks confirmed state after waiting. Deletion first produces booking 404 and no orphan; booking first makes deletion/rescheduling conflict. Price snapshots match the committed price observed under the event lock.
- Every race checks final records, status/timestamp consistency, exact totals, no orphans, bounds and `available = capacity - SUM(confirmed tickets)` through a fresh connection.

T31/T34/T38/T39: failures before insert and after actual inventory/history writes roll back all effects. Actual event-lock and booking-lock waits crossing start reject the operation without changes; real lock timeouts return sanitized 503 with released sessions. Commit-fault tests return sanitized 500 with exactly one attempt. Injection occurs before the physical commit: these tests do **not** simulate an actual lost commit acknowledgement. The approved uncertain-outcome policy remains no automatic retry; consult My Bookings. Eligibility is decided after required locks; an admitted operation can commit shortly after start. Aggregate accounting is maintained by this transaction protocol, not a cross-table SQL CHECK; direct operational writes must follow it.

### Genuine TDD and refactoring

Focused tests ran through `docker compose --profile test run --rm backend-test pytest ... -q`; development runs mounted the current backend into `/app`. Each listed RED exited 1 for the intended missing behavior; GREEN runs exited 0.

| Slice | Executed RED commit / failure | GREEN commit / focused passes |
|---|---|---|
| Booking, snapshots, private history and constraints | `3bd180e`: book 404 instead of 201 | `e0e65ad`: **65** |
| Owner cancellation and real multi-instance races | `fd94259`: cancellation 404 instead of 200 | `0b3c556`: **69** |
| Administrator history and schedule guards | `3ed39e2`: confirmed-booking reschedule 200 instead of 409 | `025b5c4`: **64** |
| Decrement-before-insert fault window | `d858027`: actual pre-insert inventory 10 instead of 9 | `57e5380`: **38** |
| Rejected history user selectors (T08) | `d7c7ce9`: selector accepted 200 instead of 422 | `94282d0`: **84** |

`5fd792e` adds passing migration/OpenAPI and cancel/reschedule regressions; no invented RED. Refactor `5356927` moves shared row locking into event transactions and owner lookup into booking queries, avoiding a booking-service dependency on event business services: **166 relevant regressions passed afterward**. All Phase 4 commits use verbatim, verified Codex trailers with two empty separator lines. Dependency manifests/locks, frontend code and CI configuration are unchanged; no application change followed this refactor/full verification.

Initial constraint testing correctly exposed PostgreSQL's numeric-infinity overflow exception type; the expectation was corrected while retaining rejection/unchanged-state assertions. The first full verification reported **445 passed / 2 failed** and is discarded as gate evidence: one existing outage fixture could not drop users with the new restrictive FK; an overlapping targeted run then reset the shared test schema during a registration test. `610a909` adapts only the disposable outage setup to `DROP TABLE users CASCADE`, preserving all assertions. The final complete run above was sequential, with no competing test invocation. No infrastructure failure is counted as a feature RED. Ruff findings were corrected; no assertions/exclusions were weakened.

Before the gate documentation commit, all 51 reachable main commits / 253 blobs were scanned again with no flagged local secrets/private artifacts. Changed files are also checked for valid UTF-8 and actual local secrets. This is a targeted repository hygiene review, not a comprehensive vulnerability audit. Coverage gaps include defensive locked-booking consistency revalidation and existing auth/config/catalogue/integrity branches. Persistence is verified across connections and independent API lifespans; a PostgreSQL crash/restart was not newly exercised. Concurrency tests are correctness evidence, not a production load benchmark or multi-process deployment test. Full frontend booking/admin workflows and browser product acceptance remain Phase 5; the existing shell was not changed. No payments, idempotency, optional infrastructure or new dependencies were added.

Phase 4 continues the original native Phase 2–4 thread. The documented CheckOnly invocation correctly refused premature capture (expected exit 1); originals remain untouched and private. After the final reply is saved, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase4` to preserve the entire JSONL under a new private filename. Complete capture/checksum, earlier ChatGPT exports and private submission review remain pending. **Stop at the Phase 4 owner review gate. Phase 4 push and Phase 5 require owner approval.**
