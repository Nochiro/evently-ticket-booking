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
