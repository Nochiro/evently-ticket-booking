# Phase 6 integration and craftsmanship audit

13 December 2026 (IST). Owner-approved integration: `0cef0a264b0155402cd69b37bd7d0625573b2fda`.
Phase 6 changes remain local for review. No deployment or subsequent audit push
is authorized. This report separates official requirements, approved policies
and optional enhancements. Automated and browser regression passed. Remaining
submission blockers are stated explicitly below.

## Integration and scope

Main was fast-forwarded from `662912d` to the exact approved reserved-seating
commit, preserving all RED/GREEN history. The existing private remote now points
to that exact hash. The explicit integration-only push returned “Everything
up-to-date”; it did not publish audit commits. GitHub's authenticated API verified
the repository is private and [run 49076233081](https://github.com/Nochiro/evently-ticket-booking/actions/runs/49076233081)
completed successfully for `0cef0a2`. This is evidence for the approved integration,
not hosted verification of local Phase 6 changes.

The outgoing integration audit inspected 25 commits and 119 blobs: no missing
Codex trailer/separator, matched local secret, private reference PDF, private
original archive or verification artifact was found. No history was rewritten.
The legacy pre-correction backup remains local as previously approved.

## Requirement and endpoint evidence

The original four-page assessment and two-page FAQ were read in full during
this phase. PostgreSQL/JWT/Argon2/Docker, exact error/status policies, INR and
retained-history restrictions are project decisions; optional reserved seats and
cookie persistence are owner enhancements. They do not replace mandatory flows.

| Official requirement / exact endpoint | Implementation | Acceptance evidence |
|---|---|---|
| R01 persistent REST backend | FastAPI; `database.py`; Alembic/PostgreSQL | `test_database`, `test_health`, migration and committed-history tests |
| R02 POST `/api/auth/register` | `auth/routes.py`, `auth/service.py`, customer-only schema | `test_registration`, `test_auth_text`; UI auth/browser journeys |
| R02 POST `/api/auth/login` | Fixed HS256 Bearer response, Argon2id | `test_authentication`, `test_auth_privacy`, `test_browser_session` |
| R03 GET `/api/events` | Authenticated, strictly upcoming, stable order | `test_event_discovery`; discovery UI/browser |
| R03 GET `/api/events/search` | Static route precedes IDs; seven combined filters | Discovery range/literal/ordering tests; actual filter UI |
| R04/R05 POST `/api/events` | Server admin check; unique normalized code; exact prices | `test_event_creation`, PostgreSQL duplicate race; admin UI |
| R04/R05 PUT `/api/events/{id}` | Admin, event lock, partial metadata, no arbitrary inventory writes | `test_event_mutations`, `test_booking_admin_rules`; admin UI |
| R04 DELETE `/api/events/{id}` | Admin, lock, any-history refusal, restrictive FKs | Mutation/admin/contention tests; actual confirmation/error UI |
| R04 POST `/api/events/{id}/add-seats` | Original `{seats}`; atomic capacity/availability addition | Mutation, overflow, contention tests; admin dialog |
| R06/R07 POST `/api/events/{id}/book` | Original `{tickets}`; strict integer; post-lock time; price snapshot | Creation/contract/failure/concurrency tests; GA and reserved browser flows |
| R07 GET `/api/bookings/me` | Current owner only; both statuses; exact historical totals | Contract/privacy/history tests; My Bookings UI |
| R08 POST `/api/bookings/{id}/cancel` | Owner only including admin; event then booking lock; exact restoration once | Cancellation/admin/failure/concurrency tests; browser cancellation |
| R09/R10 React/Tailwind responsive SPA | Actual API-backed auth/discovery/booking/history/admin; sold-out/start guards | Existing frontend tests and real responsive/keyboard/browser checks |
| R11 genuine TDD and clean code | Separate executed RED/GREEN commits; real PostgreSQL boundaries | Commit pairs below; final checks and limitations below |
| R12 original repository | Fresh assessment history and original source/SVG assets | Existing provenance; ancestry and outgoing diff review |
| R13 AI transparency | Coauthors, README My AI Usage, native inventory | Coauthor formatting corrected; original-export delivery blockers remain |
| R14 setup/screenshots/report/submission | README, existing real screenshots, Compose/CI | Local verification; public link or complete bundle remains owner delivery |
| R15 optional deployment | Not deployed | Readiness assessment below; no deployment claim |

## Findings and minimal resolutions

No confirmed Critical defect or unresolved High correctness defect was found
in the reviewed booking, cancellation or authorization paths. This is a focused
source/test/browser audit, not a penetration-test or complete-security claim.

| Severity / status | Actual source or artifact | Evidence, impact and disposition |
|---|---|---|
| Medium, resolved owner improvement | Original `auth/AuthProvider.tsx`; ADR-004/A16 | Memory-only login deliberately vanished on refresh. Owner found this disruptive. ADR-008 adds fixed-expiry HttpOnly cookies and safe restoration, preserving the mandatory token API. |
| Medium, fixed | `auth/routes.py:browser_logout` | A retry after applied cookie deletion returned 403. Executed RED reproduced it. Trusted-Origin empty-cookie retry now returns 204; present cookies still require matching CSRF. Failed logout remains visible in the UI. |
| Low, fixed | `auth/schemas.py:RegisterRequest.name` | NUL name reached PostgreSQL and returned sanitized 500. Executed RED reproduced it with no write. Shared `app/text.py:database_text` now rejects it with 422; event validation is preserved. |
| High submission blocker, owner action | `prompts/session-inventory.md` | Native originals are privately preserved but ignored and absent from Git delivery. Earlier ChatGPT planning exports, private source/privacy review and original-format delivery remain incomplete. Current session needs post-final capture. |
| High public-deployment gate, not a local application defect | `frontend/Dockerfile`, `compose.yaml` | Current web image serves Vite development runtime. There is no provisioned TLS/static production host or operational backup setup. Do not expose this development stack unchanged. No resources/deployment were authorized. |
| Medium, accepted before public deployment | `auth/passwords.py`, `http.py`, collection queries | Two simultaneous hashes bound active Argon memory, but do not rate-limit requests/queue size. No global body-size cap or collection pagination. Apply bounded proxy requests and login/registration rate controls before public exposure; no Redis requirement demonstrated. |
| Low, retained dependency warning | `backend/pyproject.toml`; Starlette TestClient | Installed Starlette warns that HTTPX support is deprecated in favor of httpx2. Existing compatibility works. No suppression or unapproved dependency migration; reconsider with a reviewed dependency update. |
| Medium mandatory provenance formatting, resolved | Eight unpublished Phase 6 commits; mapping below | With explicit owner approval, corrected only the collapsed coauthor separators. Verified every tree, author/committer identity and date, commit order and RED/GREEN separation. Published history is unchanged; the old local lineage is retained. |

## Authentication/security review

ADR-008 preserves the original memory-only rationale and the owner-observed
limitation. The browser now keeps the same 30-minute JWT in a host-only,
HttpOnly, Path=/, SameSite=Lax cookie. Production always adds Secure and the
`__Host-` prefix; HTTP localhost development uses an unprefixed cookie. Compose
passes the explicit environment and exact origin allowlist to API/migrations.
No localStorage token, refresh-token rotation, sliding lifetime or session table.

Browser login requires a trusted exact Origin and JSON. Cookie domain mutations
require both that Origin and a constant-time-checked, domain-separated HMAC CSRF
header bound to the exact JWT. GET restoration returns current DB user/role,
absolute expiry and CSRF metadata with no-store, never the JWT and never renewal.
Malformed Authorization cannot fall back to a cookie; valid Bearer clients keep
the original endpoint/response and do not require CSRF. Protected routing waits
for startup restoration; a network failure offers an explicit GET retry.
Generation checks reject stale responses after logout. No mutation replay exists.

Reviewed controls include fixed JWT algorithm/issuer/audience/claims/expiry,
current DB identity/role, Argon2id and dummy unknown-user verification, strict
protected fields/quantities, owner-filtered history, safe DTO/error mapping,
parameterized queries and escaped literal search, React text rendering, exact
credentialed CORS and environment signing material. Cookies protect against
JavaScript token reads, not XSS actions. Logout clears this browser credential
but cannot revoke a copied JWT; fixed expiry remains the bound. Tabs in one
context share cookies; separate contexts remain independent. Use same-origin
HTTPS `/api` hosting in production; cross-site frontend/API hosting is unsupported.
See [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
and [cookie attributes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

On 13 December 2026, after explicit owner authorization, OSV querybatch returned
42 results for all 42 registry packages in `backend/uv.lock`, with **zero known
advisory matches**. Frontend and browser-tooling npm audits each reported **zero
vulnerabilities at every severity**, including development dependencies. Only
dependency metadata was sent; no source, credentials, environment secrets or
customer data. No dependency changes were necessary. The earlier automatic-review
rejection remains historical evidence, superseded by this approval and execution.
Private result files: `.verification/phase6-python-advisories.json`,
`phase6-npm-audit.json` and `phase6-browser-npm-audit.json`.
Sources: [OSV query API](https://google.github.io/osv.dev/api/),
[npm audit](https://docs.npmjs.com/cli/commands/npm-audit).
These are point-in-time advisory checks, not a vulnerability-free guarantee.
Image CVE scanning and public abuse/penetration testing are not claimed.

## Transactions, tests and maintainability

`bookings/service.py` owns atomic book/cancel changes through
`events/transactions.py:locked_event`. All existing event writers acquire the
event first; cancellation then locks/revalidates its booking. Fresh sessions
avoid cached inventory. Database decision time is sampled after waiting.
Results leave the transaction only after commit. Operational failures inside
the use case roll back; commit acknowledgement loss stays ambiguous, without
automatic retry. External I/O stays outside inventory transactions.

GA inventory and reserved associations remain one transaction. The PostgreSQL
partial active-seat uniqueness index and composite event/booking FKs backstop
double allocation and cross-event associations. Aggregate inventory/cardinality
is a protocol invariant checked from independent connections, not a claimed
cross-table CHECK. Historical prices/status/seat labels remain retained.
The migration defaults existing events to GA and preserves old bookings; fresh,
old-data, repeat-upgrade/metadata and guarded downgrade tests exercise this.
Phase 6 adds no migration or inventory algorithm change.

Concurrency tests use distinct physical connections, committed fixtures and
barriers/observed lock blocking. They cover 100 requests for ten tickets,
last-seat and overlapping multi-seat contention, both admin/cancel serial orders,
post-wait start checks, partial-write faults and repeated cancellation. Assertions
check actual committed rows, exact totals, counters, ownership and seat state.
Browser availability is advisory; conflict recovery requires deliberate selection.
Normal seeding uses the services, preserves customer activity and retains real
last-ticket occupancy; it does not reset or reschedule existing data.

The modular monolith fits the atomic requirements. Small HTTP adapters, explicit
service transactions, focused SQL queries and DTO boundaries are justified.
No generic repository, service bus, distributed inventory lock or pattern layer
is needed. The shared database-text validator reuses one boundary rule for events
and registration.
Frontend auth, remote-resource reads, forms and feature pages have distinct
responsibilities. Dense JSX and bounded-map repeated filtering are readability/
performance trade-offs, not demonstrated defects requiring a rewrite. Repeating
client validation improves UX while server validation stays authoritative.
Coverage is evidence of execution, not proof of correctness. Local subprocess
timeouts and intentionally failed RED runs are retained below, without weakening
timeouts/assertions. No scalability/load, full WCAG, screen-reader, physical-device
or complete browser-compatibility certification is claimed.

## Verification and TDD evidence

`COMPOSE_PROJECT_NAME=evently-reserved`, then
`powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/verify.ps1`
completed with **exit 0**: builds, Ruff check/format, real PostgreSQL Pytest/coverage,
strict TypeScript, ESLint, all Vitest tests, production build, migration/startup,
three HTTP live/ready checks and whitespace verification. Private complete log:
`.verification/phase6-final-verification.log`.

| Check | Observed result |
|---|---|
| Backend `pytest --cov=app --cov-branch` | **526 passed**, no failures/skips; 221.74s; one retained Starlette/HTTPX deprecation warning |
| Backend coverage | **97% combined line/branch**; 1,083 statements, 22 missed, 212 branches, 14 partial; no exclusions changed |
| Frontend `npm test` | **69 passed / 9 files**, no failures/skips; 26.16s; frontend coverage percentage not measured |
| Ruff, strict TS, ESLint | Exit 0, no checks disabled |
| Production build | Exit 0; JS 283.06 kB / 86.10 kB gzip; CSS 31.09 kB / 7.32 kB gzip |
| Migrations/startup/health | Exit 0; API live=ok, API ready=ready, proxied ready=ready; persistent dev data retained |
| `npm.cmd --prefix tools/browser run test:session` | Exit 0, six actual session groups in Edge 159.0.4402.55 |
| Same command with `EVENTLY_BROWSER_CHANNEL=chrome` | Exit 0, six groups in installed Chrome 158.0.8127.108 |
| Existing `npm.cmd --prefix tools/browser test` | Exit 0, 19 GA/product/boundary/keyboard groups; 5.21:1 minimum rendered contrast across 149 samples |
| Existing `run test:reserved` | Exit 0, five groups with real two-customer conflicts, exact restoration and no unsafe replay |
| Existing `run test:capacity` | Exit 0, eight groups: map scrolling plus seven venue/last-ticket/customer/admin scenarios |

All **44 browser groups** pass (32 existing Edge regressions plus six session
groups each in Edge and Chrome). Browser captures use ignored
`.verification/phase6-browser-shots`; approved screenshots are unchanged. A current
mobile catalogue capture was visually reviewed. Keyboard sign-in, booking,
cancellation, account-switch logout and admin flows use real Tab/Enter events.
The six-width baseline and reserved/mobile map checks retain their assertions.

Final independent read-only SQL after browser work: schema `0005_reserved_seating`,
13 users, 19 events and 54 retained bookings; **zero** inventory
violations, duplicate active seats, active/status mismatches, reserved booking
cardinality violations or reserved capacity/seat-count violations. Capacity
browser checks also prove their unrelated-record fingerprint is unchanged and
the seven demonstration events have their original availability restored.

Both browsers restore protected bookmarks using GET only, keep JWT cookies
HttpOnly with no web-storage token, isolate current customer/admin identities,
reject missing CSRF/untrusted Origin, clear logout cookies/access after reload,
and prompt reauthentication at fixed browser-clock expiry. A real booking commits
before its response is deliberately dropped; refresh/history restoration creates
no replay and finds exactly one booking. Normal owner cancellation restores the
exact quantity. Server JWT expiry and production Secure/host cookie behavior are
covered by real PostgreSQL API tests, not inferred from browser clocks.
This is focused cross-browser evidence, not full browser/device certification.

| Genuine slice | Executed RED | Passing GREEN evidence |
|---|---|---|
| Cookie/CSRF API | `6983e6f`: session login 404 instead of 200 | `8f6f0f1`: 20 new session + eight CLI checks pass, 67.24s; Ruff passes |
| Startup restoration | `7d1482c`: three missing-restoration/routing/read failures | `45e6ca5`: 24 auth/restoration/recovery checks pass, 12.71s; TS/lint pass |
| Lost logout acknowledgement | `e9b5a46`: retry 403 instead of 204 | `2bc791f`: all 21 session checks pass, 39.28s; Ruff/Compose config pass |
| Invalid registration name | `8ee0e52`: one intended NUL-name failure, three passing Unicode checks | `d601f8e`: 44 registration/event-text regressions pass, 17.63s; Ruff passes |

These execution-time hashes remain reachable on local backup branch
`phase6-before-trailer-correction`. The owner subsequently authorized eight
separator-only corrections. Their new main-history hashes are recorded below;
all preserve executed failures, with no manufactured RED, squash, backdate or
weakened assertion. The final suite includes every new API/frontend test and all
existing PostgreSQL inventory/concurrency tests.

| Original commit | Corrected main commit |
|---|---|
| `6983e6f35c3bafc3cd620300f1cb1a8edab1ab87` | `3f657c25ea61b86534c9c2991507b25a902daf12` |
| `7d1482c2e11892e1a2f89a7381721b2b4046257f` | `5ee694a15a1d604cead46c306e238956977c5ecc` |
| `8f6f0f1e7910b1a7173112f16160c195d8717fa9` | `4d4d3607bf3bd07632db7bc9ff70453a742c7953` |
| `e9b5a464f1d8a7632a041e381682434a54550067` | `c804e182cf43d306703f836b41afc53cf6207e77` |
| `2bc791ff2421e358c0c83bbe774cc9dcd5d9d983` | `84470191314124c9800e70168d9339b3861ab35d` |
| `45e6ca554581b36bca7f1f1dd1501d6a64cc91ea` | `e70245e67b9e9fd7f34f840f603d652e00719203` |
| `8ee0e5207699165c84c543860cbb25f133391598` | `a99356bffffe2d708d60ef29551ddab16b44206a` |
| `d601f8eb64baaf3c218789c186b03afde906c2da` | `f32fb0117dc7ac57c3b38a15c7ac1173fb54942e` |
| `6968880e4eafe1b254b516e15764e5f078efbfd4` | `dfc16939ccb99d0f8626a751bc45cd4737774155` |

The ninth message was already correctly formatted and changed only its parent.
All nine per-commit trees and author/committer headers match byte-for-byte;
tip tree remains `d2b9300d84ec7b1a5b5aaba2462059afb4fce530`.
The published base remains `0cef0a264b0155402cd69b37bd7d0625573b2fda`.
Machine evidence is retained in `.verification/phase6-trailer-repair-result.json`.
No expensive regression was repeated solely for message corrections. Completion
documentation also leaves all tested application, configuration and lockfiles unchanged.

Earlier failures remain evidence, not successful verification:

- PowerShell initially treated redirected Docker progress as a terminating native
  error; subsequent commands use native log redirection. A database overlap
  invalidated a baseline (500 passes, one missing-table failure): a harness error,
  not a genuine RED. No DB tests overlapped during resumed work.
- The standalone approved baseline later had 498 passes and three unchanged CLI
  timeouts at 20 seconds. An interrupted diagnostic had six failures/37 passes.
  Isolated CLI rerun: eight pass, 73.50s. Later cookie+CLI: 28 pass, with CLI calls
  4.48–12.27s (largest case spawns two processes). Final complete verification
  passes all CLI checks with original assertions/timeouts. Resource contention/
  startup overhead is supported by these observations, not proven the sole cause.
- A baseline frontend run under load had two timeout failures/62 passes. The first
  adapted run had 66 passes and one fixture typing before asynchronous startup;
  it now waits for the form. Effect lint errors were fixed with promise callbacks,
  without suppressions. Final result: all 69 pass.
- Legacy browser account-switch helpers assumed refresh discarded identity. The
  first GA and reserved runs passed their first group then timed out expecting
  a login form. Helpers
  now use real logout, including keyboard-only logout, before deliberate account
  switching. Authorization and journey assertions remain intact.

Logs remain under ignored `.verification/phase6-*`; outputs without separate
files remain in this native session, to be captured after final save.

The pre-gate repository audit checked all 102 then-current main commits and 522
history blobs. No matched local secret, private PDF/transcript or verification
artifact was found in history. The final pre-repair scan checked 103 commits and
538 history blobs; its eight separator findings have now been corrected with
owner approval. The earlier main history passes. This scan does not prove
the absence of every possible secret or establish a vulnerability-free system.

Post-repair completion audit: all 103 main commits and 538 history blobs plus
the three completion-document changes pass trailer, prohibited-artifact and
eight actual-local-secret checks, with zero findings. Tested backend/frontend,
Compose and environment-example trees remain unchanged. Original failed and
invalidated verification logs, scanner outputs and old history remain preserved.

Native Phase 0/1 originals match their exact sources and inventory hashes.
The complete 18,275,732-byte Phase 2–5B polish original is privately preserved
with SHA-256 `92370a4fcf8a78c3416ea04934eb7de4341b8b591cfc7fcd511b00f3fe520385`.
The improved helper also created a separate `codex-phase-2.original.jsonl`
byte-identical copy of that entire continuing thread, verified source/snapshot/
destination hashes, and refused overwrite of the existing polish archive.
Current Phase 6 CheckOnly correctly returned exit 1 while active. No shortened,
converted, redacted or reconstructed history was substituted for an original.
These are private preservation results, not submission delivery.

## Deployment and owner review gate

The smallest suitable architecture is one HTTPS reverse proxy/static frontend,
one API service and one persistent PostgreSQL service with private networking,
backups and an explicit migration step. Serve the production Vite build as static
assets and forward `/api` on the same HTTPS origin. Set
`EVENTLY_ENVIRONMENT=production`, an exact HTTPS `EVENTLY_CORS_ORIGINS` list and
independent random signing/database secrets. Production settings reject HTTP
origins and known CI/test signing material; cookie flag/deletion tests exercise
the HTTPS setting against isolated PostgreSQL. The local Compose project remains
loopback-bound and uses a persistent dev volume separate from disposable tests.

Before public hosting: provide the production static/TLS runtime, review proxy
request/abuse limits and security headers, arrange backups/recovery, keep DB
ports private, and provision controlled reviewer credentials. Demo CLI refuses
production; fictional shared demo availability naturally changes with customer
activity and dates are not rolled forward. No cloud account, cost, extra service,
global install, deployment or public publication was performed.

Owner actions: review the local audit changes; export every original ChatGPT
planning conversation; after the final reply/save run the Phase 6 archive command
in prompts/README; privately review and deliver complete original-format histories
through an approved submission artifact/link; approve the final audit push if
desired; choose the official public repository or verified Git-bundle submission
before **22:00 IST on 13 December 2026**. A private repository link alone does not
satisfy the public-link option. Deployment is optional and not a submission
prerequisite. Stop at this Phase 6 review gate.

The owner explicitly approved the local trailer repair and dependency metadata
queries; both are complete. No published commit was rewritten, no audit commit
was pushed and deployment has not begun. The exact final documentation commit
and working-tree status are reported in the chat review gate.
