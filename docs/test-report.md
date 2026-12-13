# Implementation and verification report

## Final submission gate — 13 December 2026 (IST)

Tested application tree: deployed `c06f638ef7cd1b21edcb3bf231d3645ab8043900`.
Final preparation changes documentation and one archive destination alias only;
application, schema and dependencies remain unchanged. Features are frozen.

| Executed final check | Actual result |
|---|---|
| `COMPOSE_PROJECT_NAME=evently-reserved` with `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` | **Complete exit 0**: locked builds, Ruff lint/format, strict TypeScript, ESLint, frontend build, migrations/startup and all three HTTP health checks pass |
| Backend `pytest --cov=app --cov-branch` within that script | **591 passed**, 0 failed/skipped, **231.12s**; one unsuppressed Starlette/httpx deprecation warning |
| Combined statement/branch coverage | **97%**: 1,219 statements / 24 missed, 250 branches / 18 partial; no exclusions weakened |
| Frontend Vitest within that script | **69 passed / 9 files**, 0 failed/skipped, **34.16s** |
| `npm.cmd --prefix tools/browser test` | Exit 0; **19 groups**: 12 product, four edge/responsive and three keyboard; Edge 159.0.4402.55 |
| `npm.cmd --prefix tools/browser run test:reserved` | Exit 0; **five groups**, real independent-customer seat conflict, lost-response recovery and cancellation |
| `npm.cmd --prefix tools/browser run test:capacity` | Exit 0; **eight groups**: one mobile map-layout and seven capacity/venue/admin/accounting groups |
| `npm.cmd --prefix tools/browser run test:session` | Exit 0; **six groups** in Edge 159.0.4402.55 |
| Same session command with `EVENTLY_BROWSER_CHANNEL=chrome` | Exit 0; **six groups** in Chrome 158.0.8127.108 |
| `npm.cmd --prefix tools/browser run test:production` | Exit 0; **seven groups** against the isolated local HTTPS production image, never Render |
| `python tools/production/check-state.py --check` | Exit 0; all seven initial catalogue availabilities preserved; zero inventory, duplicate-active-seat, active/status, reserved cardinality or reserved-capacity violations |

The full backend run includes all mandatory API flows, real PostgreSQL rollback/
concurrency, authentication persistence and startup diagnostics. Browser checks
verify HttpOnly, production Secure, SameSite=Lax, protected-route restoration,
fixed expiration, independent identities, logout, CSRF, server roles and Bearer
compatibility. Lost-response tests verify one actual committed booking with no
automatic unsafe replay. Normal owner cancellation restores local availability
while retaining history. Final local production accounting: schema
`0005_reserved_seating`, 12 fictional users, seven events, 15 retained bookings;
all five violation counts zero.

No commands overlapped on the isolated test database. Browser suites ran
sequentially against development or the separate local production-image database.
`EVENTLY_SCREENSHOT_DIRECTORY` redirected captures, preserving approved screenshots.
Counts describe separate scopes, not additive coverage: historical 526/557 backend
gates and the 172-test diagnostics subset overlap the **591** above. Browser groups
are not unit-test counts. Earlier failures/invalidated runs and genuine RED logs
remain preserved. No assertions or timeouts were weakened.

### Actual public deployment verification

Owner confirmed successful Render deployment at
<https://evently-ticket-booking.onrender.com> using `c06f638`. Edge used trusted
public HTTPS and **GET/HEAD only**, enforced by the browser request guard. Login
and registration rendered, login reload worked, and no uncaught page errors
occurred. HTTP: live/ready 200; login/register/bookings shell 200; hashed JS 200
with immutable cache; HTML no-cache/CSP; unauthenticated events/session 401;
unknown API 404; OpenAPI 200. No production data was modified.
**Authenticated live session, booking, cancellation and admin flows were not
tested by this audit.** Local checks above do not establish their live outcome.

Hosted CI for deployed `c06f638` completed successfully:
[run 49116445358](https://github.com/Nochiro/evently-ticket-booking/actions/runs/49116445358),
updated 13:42:06 UTC. No hosted result is claimed for unpushed final documentation.
Owner-confirmed startup cause: `CONFIG_INITIALIZE_DATABASE`. Bootstrap-variable
cleanup and redeployment remain unverified.

### Evidence and limits

Ignored logs: `.verification/submission-final-verification.log`,
`submission-browser-{general,reserved,capacity,session,session-chrome,production}.log`,
`submission-production-accounting.log`, `submission-live/result.json`,
`submission-github.json`, `submission-security-audit.json` and
`submission-inventory.json`. Private logs are not automatically delivered in Git.
The [submission audit](submission-readiness.md) records artifacts and owner actions.

Archive source comparison confirmed seven files as exact byte prefixes. The older
Phase 1 snapshot differs, as already recorded; it remains unchanged, and the
separate final Phase 1 original exactly matches its native source. Initial helper
checks stopped on that known difference and overly narrow single-tool/LF-only
trailer assumptions. Those invalidated checks remain in private logs/native
history; they are neither application failures nor genuine RED evidence. The
corrected scanner preserves required blank lines and approved tool attribution.

The following sections are historical gate records; former pending-publication,
deployment and phase-gate statements do not describe the current release.

## Phase 7 local production checkpoint — 13 December 2026 (IST)

Final focused/recovery commands pass: **557 PostgreSQL backend tests**, **69 frontend
tests**, **97% combined backend coverage**, and **seven local HTTPS production-image
browser groups**. Locked multi-stage image builds; repeated startup preserves all
records and final accounting finds zero violations. Ruff/types/ESLint/build pass.
The original complete script stopped on one frontend timing assertion; its failure
is retained separately from successful recovery and final backend verification.
Actual evidence, genuine RED/GREEN pairs, exact Render instructions and limitations
are in [Phase 7 production checkpoint](phase-7-production.md). No cloud deployment,
Phase 7 push or live verification yet. Earlier phase sections are historical.

## Phase 6 current review gate — 13 December 2026 (IST)

Complete `scripts/verify.ps1` **exit 0**: 526 real-PostgreSQL backend tests,
69 frontend tests, 97% combined backend coverage; Ruff, strict TypeScript,
ESLint, production build, migrations/startup and HTTP health checks pass.
All 32 existing browser groups and 12 additional Edge/Chrome session groups pass.
Final SQL finds zero inventory/active-seat/cardinality violations. Approved
integration `0cef0a2` has passing hosted CI; subsequent audit changes stay local.
The [Phase 6 report](phase-6-report.md) contains the requirement matrix, findings,
RED/GREEN evidence, failed/invalidated runs, exact commands, security/deployment
limits and outstanding provenance/approval/submission blockers. Older gates below
are historical, not current delivery claims.

Updated 12 December 2026 (IST), through Phase 5. Sections record the observed scope at each historical gate. Phase 4 is approved/published; Phase 5 remains local for owner review. The initial foundation report follows; current evidence is in the Phase 5 section below.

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

## Phase 5 original frontend and product experience — 12 December 2026 (IST)

The owner approved Phase 4 `9688283` and authorized its publication before Phase 5. The outgoing reachable main audit inspected **52 commits / 260 blobs / 1,560,628 bytes**, with no flagged secrets, native transcripts or reference PDFs. Only main was pushed (`cf6aecf..9688283`), with follow-tags disabled. The remote symbolic HEAD and main matched `9688283004bebcbe3283c44e4e14b753fe18be67`. The private repository has only `refs/heads/main`; the local original-history backup was not pushed. Hosted [CI run 48947297145](https://github.com/Nochiro/evently-ticket-booking/actions/runs/48947297145) completed **success**, verified again at this gate. GitHub CLI remains unavailable; the existing Git credential helper supplied credentials in memory to the read-only verification API. No credential output or remote history rewrite occurred. Phase 5 has not been pushed and has no hosted Phase 5 CI result.

### Observed verification

| Command/check | Actual result |
|---|---|
| `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` | **Exit 0**: locked image builds, Ruff check/format, PostgreSQL Pytest, strict TypeScript, ESLint, Vitest, production build, migration/startup, three HTTP health checks and Git whitespace check |
| Backend `pytest --cov=app --cov-branch` within that script | **447 passed**, no failures/skips; **98% combined statement/branch coverage** (795 statements, 11 missed; 138 branches, 9 partial); 147.86s |
| Backend warning | One existing Starlette TestClient `httpx` deprecation warning; no dependency change or suppressed check |
| Frontend `npm test` within complete verification | **52 passed**, six files, no failures/skips; 14.46s |
| Final CSS correction regression: `docker compose --profile test run --rm frontend-test npm test` | **52 passed**, no failures/skips; 14.69s |
| Final `docker compose --profile test run --rm frontend-test npm run build` | **Exit 0**, including `tsc --noEmit`; JS 271.98 kB / 83.05 kB gzip, CSS 27.41 kB / 6.58 kB gzip |
| `npm.cmd test` in `tools/browser` | **Exit 0**: 12 product groups + four boundary groups + three keyboard groups; Edge 159.0.4402.55; zero uncaught browser exceptions |
| Final dialog correction `node tools/browser/edges.mjs` | **Exit 0**, all four boundary groups including balanced mobile gutters and initial focus |
| Screenshots | **18** real working-app PNGs, desktop/tablet/mobile, visually inspected; linked from README |
| DB isolation/final accounting | `evently_dev` / `evently_dev`: **5 fictional users, 6 events, 7 retained cancelled bookings, 0 confirmed bookings**. Separate `evently_test` / `evently_test`. Fresh SQL check finds **0 inventory violations** |

The complete script ran after the long-metadata reflow fix. A later one-property CSS correction restored native dialog centering; affected real-browser boundary checks, all 52 frontend tests, strict TypeScript/production build and affected captures were rerun afterward. Backend source, migrations, dependencies and all eleven API contracts are unchanged throughout Phase 5; the unchanged 447-test suite was not repeated for that CSS adjustment. Frontend coverage percentage was not measured and is not inferred from backend coverage.

### Product/browser evidence (R02/R09/R10, T50–T58)

`tools/browser/product.mjs` uses the actual Vite proxy/FastAPI/PostgreSQL stack. It executes customer registration, duplicate-registration errors, generic invalid credentials, empty own bookings, customer rejection of the admin destination, real upcoming discovery and all seven combined filters. An explicit IST date-only range and exact price bounds find the persisted event. It exercises detail quantity rejection, booking, server receipt/focus, private history and owner cancellation. Administrator flows create an event with explicit IST conversion and exact decimal price/zero capacity, partially edit metadata, add seats and delete it with real 204 handling. A confirmed booking disables schedule editing; a price update leaves its historical snapshot unchanged. Any retained booking history prevents deletion, including after cancellation. Primary customer/admin page layouts are captured at desktop/mobile sizes; catalogue reflow checks cover **320/360/390/768/1024/1440 CSS px**.

An independent real API request takes the last available seat after the customer opens its detail page. The browser receives actual **409**, refreshes to sold-out and displays no confirmation. A separate fault injection calls `route.fetch()` to let the actual backend **commit a booking**, then discards only the response. The UI reports an uncertain outcome, disables replay, and exactly one new persisted booking is found through GET My Bookings. Owner cancellation restores inventory. This is a lost-response-after-commit browser test, distinct from the earlier Phase 4 pre-commit failure injection. A held read demonstrates honest loading; a deliberately aborted read offers a safe manual retry returning real data. No product response is fabricated.

`edges.mjs` uses a real temporary unbooked event with maximum-length unbroken name/venue/category/description, maximum price and capacity. It verifies 320px catalogue/detail/admin reflow, 44px primary/quantity controls, ticket-input/final-button focus above the mobile shortcut, modal gutters and initial focus. A browser-clock transition disables detail/catalogue booking while still open; server time is deliberately unchanged. `product.mjs` separately advances the browser session clock to verify expiry/logout; backend JWT/start boundaries remain covered by PostgreSQL tests. `keyboard.mjs` navigates with real Tab/Enter/text input, without mouse clicks or scripted element focus: sign-in, bookmarked detail, booking, owner cancellation, administrator edit/add-seats/refused history deletion, Escape/focus return and restoration of demo copy all pass.

Filters trap Tab, support Escape and restore origin focus; mobile menu and skip navigation are checked. Focus moves to acknowledged receipts/cancellation. Visible Explore text/control samples measure **5.21:1 minimum across 56 samples**; reduced-motion preference and empty local/session storage are checked. This is focused accessibility evidence, not WCAG certification. Native screen-reader announcements, OS-level 200% zoom and a Safari/Firefox/physical-device matrix were not independently verified. 320 CSS px reflow is exercised explicitly.

`prepare-demo` is an explicit development utility, using random ignored credentials, the existing secure admin CLI and real registration/event APIs. It never resets owner data. Browser checks retain successful cancelled bookings, deliberately increase demo capacity and remove only their own unbooked temporary fixtures through the API. Screenshots show real fictional records at different points in those workflows, not a synthetic design mockup. Artwork/system-font provenance is recorded in DESIGN.md; no external application code, assets, skills, subagents or dependencies were imported.

### Executed RED/GREEN and refactor evidence

Each RED below exited **1 for the intended missing behavior** before implementation; each GREEN exited **0**. Focused Vitest RED commands used `docker compose --profile test run --rm --volume 'D:\Event Booking Project\frontend\src:/app/src' frontend-test npm test -- src/<suite>.test.tsx -t '<focused behavior>'`. Development GREEN runs used the same source mount and, after worker bounding, mounted `frontend/vite.config.ts` too. Full verification uses built committed sources.

| Slice / trace group | Genuine RED | GREEN / observed result |
|---|---|---|
| Account forms, protected navigation T50 | `9aed4f5`: missing Email address on protected bookmark; one failure/eight filtered | `91617d2`: **11** tests pass |
| Catalogue/detail/filter/stale results T51 | `f6970a2`: missing real event article; one failure/nine filtered | `597aa8c`: **21** pass |
| Booking/history/owner cancellation T52–T54 | `21fc5e8`: missing Tickets input; one failure/twelve filtered | `6020231`: **34** pass |
| Administrator workflows T55 | `46adf2e`: missing Programme desk; one failure/seven filtered | `d34a883`: **42** pass |
| Route/read/focus/mobile recovery T50–T54 | `09cbf61`: four intended failures/six filtered | `bd7a0f2`: **52** pass |
| Maximum valid metadata at 320px T56 | `60fb918`: actual Edge horizontal overflow | `bf127e7`: four real-browser boundary groups pass |
| Mobile modal gutters T56/T57 | `b2ea193`: actual Edge left/right gutter assertion fails | `3c82648`: four browser boundary groups, **52** frontend tests and production build pass |

Refactor `a9bdb36` replaces nested page-routing conditionals with explicit protected-page dispatch; **all 52 behavior tests pass unchanged** afterward. Browser evidence/captures are committed as `28b9390`. Every Phase 5 commit credits only Codex with two empty lines before its trailer; no history was manufactured, squashed or rewritten.

An initial 42-test run produced **33 passes / nine timeouts** under unrestricted jsdom workers; it is discarded as GREEN evidence. Limiting workers to two produced **42 passes** with unchanged 5s test timeouts/assertions, then the final 52-test runs passed. No resource timeout is counted as feature RED. A browser-harness selector initially looked for Book links instead of the actual required Book buttons; the harness was corrected before successful runs. Screenshot inspection led to the two preserved browser RED/GREEN layout fixes above. An initial screenshot file-URL encoding mistake was corrected by copying only the two generated images into this workspace, verifying byte hashes and removing only those exact mistaken image files; no unrelated directory/data cleanup occurred.

### Security, history and review gate

The token stays only in tab memory. Login verifies current principal/role through `/auth/me`; protected 401 clears the matching session, and focus refreshes current role. Backend authorization remains authoritative. Registration sends only approved fields, preserves the 8–128 Unicode-character policy and never grants admin. API decoding validates server responses; raw diagnostics and secrets are not rendered. Prices/previews use exact decimal strings/BigInt, while only server-confirmed receipts establish successful bookings. Client pending guards prevent duplicate submissions; network/timeout/unreadable mutation success is treated conservatively as uncertain, with no automatic replay. Uncertain cancellation/admin outcomes have explicit read/review recovery. No refresh tokens, persistence cookies, payments, idempotency, unsupported password reset or optional infrastructure were added.

Before the browser-evidence commit, the new Phase 5 history audit checked **15 commits / 73 new blobs plus 22 staged files**, found no local database/JWT/browser credentials, private artifacts or malformed trailers, and confirmed approved published history remained an ancestor. Final gate documentation is also scanned before commit. This is targeted repository hygiene, not a comprehensive security/vulnerability certification. Development fixtures remain isolated from disposable test storage. Known backend coverage/security/deployment limitations in earlier sections still apply.

Native history continues in the original Phase 2–5 JSONL, without editing or splitting originals. The exact Phase 5 request attachment is privately preserved with its checksum in the inventory. `archive-session.ps1 -Session phase5 -CheckOnly` returned expected **exit 1** for the active-session guard. After this final reply and client save, run:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5
```

Complete Phase 5 capture/checksum remains pending until that command succeeds after save. Earlier ChatGPT exports and reviewed original-format submission delivery remain outstanding; ignored private archives are absent from the Git repository. **Stop at the Phase 5 owner review gate. Local Phase 5 implementation is complete; push requires owner approval.**

## Phase 5B — optional reserved seating, 13 December 2026 (IST)

Owner enhancement H01, not an original assessment requirement. Clean main and private remote HEAD were verified at approved `662912de934f7d757f560e15f77cbb17bbf9028a`; hosted [CI 49062067831](https://github.com/Nochiro/evently-ticket-booking/actions/runs/49062067831) completed successfully. Work is isolated on `feature/reserved-seating`. Main, its original-history backup and all published commits remain unchanged; no enhancement push/merge/deploy occurred.

ADR-007 and the additive API contract document general-admission preservation, immutable optional numbered layouts, deterministic first-available assignment when `seat_ids` is omitted, strict explicit selections and the reserved-only 2,000-seat resource bound. The existing booking/cancellation services retain transaction ownership and event-first locking. PostgreSQL partial uniqueness prevents two active associations for one seat; composite FKs constrain seat/booking to the same event. History and price snapshots remain intact. Cross-table status/cardinality/counter consistency is maintained by the transaction protocol and checked through fresh connections, not claimed as a SQL CHECK.

| Executed check | Actual result |
|---|---|
| `$env:COMPOSE_PROJECT_NAME='evently-reserved'; powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` | **Exit 0**: locked builds, Ruff check/format, PostgreSQL Pytest, strict TypeScript, ESLint, Vitest, production build, migration/startup, HTTP health and whitespace checks |
| Backend `pytest --cov=app --cov-branch` | **488 passed**, no failures/skips; **98% combined coverage** (928 statements, 12 missed; 174 branches, 9 partial); 321.78s |
| Frontend `npm test` | **60 passed**, seven files, no failures/skips; 32.35s; frontend coverage percentage not measured |
| Production build | **Exit 0**; JS 278.36 kB / 84.83 kB gzip; CSS 29.81 kB / 7.03 kB gzip |
| `npm.cmd --prefix tools/browser run test:reserved` | **Exit 0**, five real reserved-seat browser groups, two distinct customer accounts/browser processes, zero uncaught exceptions |
| `npm.cmd --prefix tools/browser test` | **Exit 0**, all **19 existing GA browser groups**; 5.21:1 minimum visible Explore contrast across 63 samples; regression images stay ignored |
| PostgreSQL migration | Fresh schema; upgrade populated Phase 5 with retained booking/money; repeat upgrade; Alembic metadata check; safe GA downgrade/re-upgrade; refusal to discard reserved data |
| Final enhancement SQL | 4 fictional users, 7 events, 7 cancelled bookings, 0 confirmed. **40 numbered seats / 3 retained seat associations / 0 active**. Zero aggregate-counter, individual-seat or duplicate-active violations |
| Approved Phase 5 fallback DB | Separate original volume remains **0004_bookings / 6 users / 6 events / 8 bookings**, matching the pre-enhancement observation; its API was stopped before enhancement writes |

The separate Compose project reuses the same services without additional infrastructure, ports or dependencies. Development and test databases remain separately guarded/namespaced; tests use `evently_test` / user `evently_test`, while browser writes use the enhancement's `evently_dev` volume. README gives exact restoration commands for the unmodified main/database fallback.

T80–T85 add **41 PostgreSQL cases**. Contested single and overlapping multi-seat requests on independent physical connections produce exactly **one 201 / one 409**, one booking, no partial loser allocation. Duplicate cancellation produces **one 200 / one 409**; rebooking the released seats cannot be undone by cancelling the old booking again. Both real serial orders pass for booking versus seat addition, deletion, rescheduling and price updates, and booking versus cancellation of the same seat. Lock-holder/barrier helpers observe actual PG blocking; final records, exact prices, statuses, per-booking seat counts, active flags, uniqueness and capacity accounting are checked after races. Price snapshots reflect the locked committed price. Delete-first leaves no seats/orphans and booking 404; book-first protects history/schedule.

Faults after actual association INSERT/UPDATE return known-rollback 503 and restore all counters/status/associations. Reserved booking/cancellation lock timeouts leave state intact; an injected clock crossing start while waiting rejects with EVENT_STARTED. Direct SQL tests reject duplicate active seats, cross-event associations and invalid reserved layout state. Existing GA concurrency/failure tests also pass in the 488-test regression. These are correctness tests, not throughput/production-load measurements.

T86 adds **eight frontend cases**, preserving all prior 52. The map has stage/rows/numbers/aisles, visible text/tick/cross states, native keyboard buttons, a scrollable labelled region and exact selection/price summaries. Reads refresh on open, focus and conflict; focus refresh updates both the map and event counter. Lost selected seats are named and alternatives require a deliberate new submission. Pending guards and uncertain-outcome handling reuse BookingForm for both modes. Receipts/history display stored seat identities. The administrator form derives capacity from validated rows × columns; mode/columns cannot be silently rebuilt later.

T87 creates a real 5 × 8 event through the admin UI. Both customers select **A3** before any reservation exists. A books it; B receives the real conflict and refreshed A3 state, then deliberately books **A4**. Cancellation releases A3 alone, repeated cancellation cannot release A4, and both cancelled histories keep their seats. A further **A5** booking commits before its response is deliberately dropped; exactly one record is recovered through My Bookings with no replay, then cancelled. All 40 seats are finally available. Seven actual desktop/mobile PNGs are visually inspected under `screenshots/phase-5b/`; no fake conflict response, credentials or owner data appears. Reserved reflow is checked at 320/390/768/1440px; the existing browser suite retains all six baseline widths and keyboard journeys. No new screen-reader, physical-device, OS zoom or cross-browser certification is claimed.

### Genuine development evidence

Each listed RED was executed with exit 1 for the stated missing observable behavior before implementation; the corresponding GREEN checks exit 0. Focused commands use the existing Docker test services, source mounts and explicit Pytest/Vitest test names; all persistence tests use real PostgreSQL.

| Slice | RED commit / observed failure | GREEN evidence |
|---|---|---|
| Optional layout/compatible booking | `1fa3633`: reserved creation 422 rather than 201 | `1c81b1e`: 20 new cases and **81** relevant regressions pass |
| Numbered selection/conflict/history UI | `a4d38bb`: missing Seat A1 control | `70e6227`: **58** frontend tests, strict types/lint pass |
| Admin layout configuration | `a5eb009`: missing Booking mode control | `70e6227`: real rows/columns/capacity behavior passes |
| Mobile shortcut focus | `468a687`: focus stays on shortcut | `734bd02`: **16** selection/recovery cases pass |
| Focus-refreshed event counter | `c65e8a6`: missing sold-out summary after external booking | `579d0c0`: all **7** reserved UI cases pass |

`944c907` records passing concurrency/migration regressions without claiming an invented RED. Refactor `a984a7a` removes database reads from DTO mapping and batch-loads retained seats for My Bookings; **41** relevant cases pass afterward. `3e79571` updates the exact fresh-schema/head regression expectation. All feature commits credit only Codex with the required two empty separator lines. No squashing, backdating or history rewrite.

Discarded runs are reported separately: the first broad regression had **182 passes / three failures** because exact old booking-response assertions omitted the additive `seats: []`; they were extended without dropping any old fields. The initial full script had **487 passes / one failure** because the foundation table/head expectation still described Phase 4. Its corrected attempt first stopped at Ruff for that assertion's line length, then the final complete script passed as above. An initial new clock test replaced the app clock after the request had captured it; switching the test fixture to a shared mutable clock value preserved the post-wait assertions (**19 pass / two fail** before correction, then **21 pass**). Unsupported frontend test-query options, a focus-hook dependency and lint formatting/import issues were corrected; no timeout, assertion, type rule or lint check was weakened. These failures are not counted as feature REDs.

### Gate limitations and native history

No temporary holds, polling, payments, WebSockets, seat relocation/removal, pricing tiers or arbitrary venue plans were added. Reserved layouts are bounded to 2,000 places; a wide row scrolls within the map. Mode/column width stay fixed, and legacy auto-assignment does not promise adjacent seats. Event-level serialization remains a hot-event throughput limit. Operational direct writes must follow the same protocol for cross-table accounting. Native session final capture and earlier ChatGPT exports/private submission delivery remain outstanding. Existing JWT/deployment/security limitations still apply.

The exact Phase 5B request attachment is privately preserved with its checksum in the inventory. Shared read verified the original native thread contains that request; the source is untouched. `archive-session.ps1 -Session phase5b -CheckOnly` returned expected **exit 1** for the active-session guard. After the final reply and client save, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5b` to preserve the entire original JSONL under a new private filename. Ignored originals are not delivered by Git; review/submission remains required. **Stop at the Phase 5B owner review gate; feature commits stay local, unmerged and unpushed.**

## Phase 5B final product polish — observed review gate

13 December 2026. H02 / R06, R08–R11, T88–T90. Builds on `dcdea97` on `feature/reserved-seating`; approved main/origin/main remain `662912d`. No merge, push, deployment, history rewrite or Phase 6 work.

### Actual verification

| Executed check | Observed result |
|---|---|
| `COMPOSE_PROJECT_NAME=evently-reserved` then `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1` | **Exit 0**: Compose build/config, Ruff check/format, real PostgreSQL Pytest/coverage, strict TypeScript, ESLint, Vitest, production build, migrations, three live/ready checks and Git whitespace check |
| Final PostgreSQL regression | **501 passed**, no failures/skips; 223.83s; one existing Starlette/httpx deprecation warning |
| Combined backend line/branch coverage | **97%**: 1,021 statements, 21 missing, 198 branches, 13 partial; no exclusions changed. Demo module 86%; some CLI/defensive paths remain uncovered. The live CLI also ran successfully outside coverage |
| Frontend | **64 passed / 8 files**, 28.93s; types/lint/build exit 0; JS 281.70kB (85.71 gzip), CSS 31.09kB (7.32 gzip) |
| `npm.cmd --prefix tools/browser run test:capacity` | **8 passing groups**: map-scroll regression and seven capacity/venue/customer/admin scenarios |
| `npm.cmd --prefix tools/browser run test:reserved` | **5 passing groups**, including response lost after a real commit without replay |
| `npm.cmd --prefix tools/browser test` | **19 passing groups**: 12 product, four boundaries and three keyboard journeys; Edge 159.0.4402.55, no uncaught exceptions; 5.21:1 minimum across 149 visible contrast samples |

Final complete log is private `.verification/polish-complete-verification-final.log`; browser logs use `polish-capacity-browser-final`, `polish-reserved-browser-regression` and `polish-ga-browser-regression`. Earlier complete verification passed 500 backend/64 frontend before the additional renamed-code regression; the final count above supersedes it. No dependencies, API schemas, transaction algorithms or migrations changed in this polish.

### Real data and capacity evidence

The seven `DEMO5B-*` events match the README table exactly: Orbit 16/40 booked, 24 available; Cinema 60/96, 36; Stories 39/40, **one**; Listening 24/24, **zero**; Jazz 85/120, 35; GA Workshop 29/30, **one**; GA Festival 180/500, 320. Dates are 15–22 December 2026, 19:00 IST. The flagship's remaining actual seat is **B6**. There are seven genuine initial confirmed bookings accounting for 433 tickets, not a claim of 433 customers; all content/accounts are explicitly fictional.

`python -m app.demo --confirm-demo` calls the existing create/book services. A seed-only PostgreSQL advisory lock serializes parallel setup; normal event-first row locks remain inventory authority. Stable scattered seat selection and retained seed history make setup repeatable without resetting customer activity, prices, schedules or cancelled records. Identity/code collisions, renamed seed codes and unknown/production targets fail safely. Interrupted setup resumes between committed service transactions. No reset/startup hook, inventory SQL writes or known account password was introduced.

The **sequential stale-browser** scenario uses independent Mira/Dev accounts and separate Edge processes: both select B6; A receives 201 with B6/₹180.00; B receives genuine 409 SEATS_UNAVAILABLE; authoritative map/details/catalogue show 40 booked, zero available and disabled booking. SQL confirms no additional losing booking or duplicate active association. Non-owner cancellation returns 404. A's normal My Bookings cancellation returns exactly B6; repeat cancellation is 409; availability returns to one. GA Workshop exhausts and restores its final ticket; Festival preserves the original `{"tickets": 2}` contract and exact ₹1,500.00 total.

The **genuinely concurrent database** tests use distinct API pools/physical PostgreSQL connections and the existing lock-acquisition barrier against committed 39/40 and 29/30 fixtures. Both reserved and GA cases produce **one 201 and one 409**, two total records (seed + winner), zero remaining inventory, then one restored place after cancellation/repeat rejection. Each scenario independently verifies inventory/records, exact totals and reserved active associations. Existing transaction rollback, timeout, migration, locking and administrator contention tests all remain in the 501-test regression.

Live setup was repeated before and after customer activity. The focused seed/browser checks fingerprint unrelated event/booking records and leave them unchanged; existing GA regressions separately exercise their own named fixtures through normal services. Final direct SQL reports **zero aggregate inventory violations, zero duplicate active reservations and zero active/status mismatches**. All seven demo availability figures are restored; cancelled test history remains. Only receipt/event-scoped test bookings were cleaned up through owner cancellation; no unrelated customer booking was cancelled or overwritten. Admin browser evidence covers GA/reserved creation, configured dimensions, safe additions including a partial row, and history deletion/rescheduling guards.

### Executed TDD and visual evidence

| Behavior | Genuine executed RED | GREEN |
|---|---|---|
| Real idempotent demo catalogue | `ce5b673`: missing seed module after PostgreSQL fixture setup | `ab03a2b`: 26 demo/seating regressions pass |
| Mode/capacity/last-place UI | `5be02cd`: four missing-behavior failures | `8487dc8`: **21** focused cases, types/lint pass |
| Singular availability/mobile orientation | `0bca8b8`: one unit failure + actual Edge horizontal-scroll assertion failure | `12f00b8`: 64 frontend tests and browser assertion pass |
| Preserve owner-renamed seed codes | `827e74e`: missing refusal would create a replacement event | `6d29953`: all 13 demo PostgreSQL cases pass |

Meaningful refactor `8f0075a` separates immutable programme definitions from setup orchestration; 32 demo/seating regressions pass, including interruption, parallel setup, collisions and preservation. It also corrects the preceding UI commit body's count typo (20 → actual 21), without rewriting history. `9f39cc7` records all 32 passing browser groups and twelve real screenshots under `screenshots/phase-5b-polish/`; representative desktop/mobile renders were visually inspected. The earlier Phase 5/5B screenshots are retained unchanged. Capacity labels/meters use server counts; film/jazz/festival/listening prints are original SVG; seat colors retain text/tick/cross states; stage orientation and row identities remain visible when mobile maps scroll.

Discarded intermediate runs are not counted as feature REDs: the first seed implementation supplied a datetime object to a schema requiring an aware string (five fail/one pass); this was corrected without relaxing validation. A UI recovery expectation was corrected to retain the deliberate selection after it became available again, and an artwork fast-refresh lint issue was fixed. Existing browser scripts initially assumed globally empty customer history or globally unique names/seat labels. Assertions now target the exact new event/booking and admin row, preserving the original business expectations. Their interrupted test bookings alone were cancelled through owner APIs, and all 24 original browser groups subsequently passed. No timeout or authorization/inventory assertion was relaxed.

### Limits, provenance and gate

Demo dates stay fixed after creation; seeding never rolls existing schedules forward. Shared reviewer activity changes availability until its owner cancels. Wide/tall maps scroll; fixed mode/column width, the 2,000 reserved-seat bound, no holds/adjacency promise/payment processing and existing security/deployment limits remain. Browser evidence is Edge-only, not a complete device/screen-reader audit. The local feature has no hosted CI run because it has not been pushed; no fresh hosted-CI claim is made.

README records the owner's actual review, multi-account testing and last-seat/venue requests; Codex implemented the changes. All contributing-tool trailers use two empty separator lines. The feature history/staged artifacts were checked for private PDFs, transcripts and actual local secrets with no findings; approved main is preserved. Native user-attachment identity is verified and original request bytes/hash registered. The archival guard returned expected exit 1 while active. After this final reply is saved, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\prompts\archive-session.ps1 -Session phase5bpolish`; it preserves the entire continuing original under a new private filename. Final capture/checksum, earlier ChatGPT exports and private original-format submission review/delivery remain pending. **Stop at owner review; no merge/push/deploy.**
