# Requirements and planned acceptance evidence

Final submission audit (13 December 2026): all official requirements were checked
again against the complete private assessment and FAQ. Current full gate: 591
backend and 69 frontend tests, 97% backend line/branch coverage; historical subset
counts below are not cumulative. R15 is now deployed at owner-confirmed `c06f638`,
with passing hosted CI and read-only live HTTPS/browser verification. Owner
confirmed the startup cause as `CONFIG_INITIALIZE_DATABASE`. R13 original-history
delivery and R14 public repository/bundle delivery remain open; see
[submission readiness](submission-readiness.md) and [current test report](test-report.md).

Urgent Phase 7 follow-up, R01/R02/R14/R15 T101: preserve strict settings and
initialization guards while logging only allowlisted failure codes for PORT,
settings fields/JSON, database construction/acknowledgement and admin fields.
Define failure/redaction expectations before implementation. Render root cause
was initially unconfirmed; the owner later identified `CONFIG_INITIALIZE_DATABASE`.
No production configuration values are requested or logged.
Observed T101: genuine diagnostic RED commits followed by 172 passing focused
tests, Ruff, production build and image-level safe-failure/valid-startup checks.

Phase 7 (R01/R02/R09/R11/R14/R15): T97 production SPA/static/API boundaries and
caching; T98 migrate-before-serve, sanitized failures and repeat startup; T99
explicit production seed/admin guards, future dates and preservation; T100 actual
non-root production image and isolated HTTPS browser/API verification. Planned;
actual results will be recorded separately. Features remain frozen; ADR-009.

Observed Phase 7: T97/T98/T99 pass with genuine RED/GREEN history and real
PostgreSQL; T100 actual image build, seven local HTTPS browser groups, repeat
startup record equality and zero accounting violations pass. Final backend 557,
frontend 69; actual commands/failures/coverage are in phase-7-production.md.
Live Render HTTPS/connectivity/operational verification remains unexecuted.

H03 (owner-approved Phase 6, R02–R04/R08–R11): T91 cookie lifecycle/expiry/context
isolation; T92 CSRF and Bearer compatibility/precedence; T93 current role/ownership
and unchanged booking accounting; T94 local/production flags and CORS; T95 startup
restoration, routes, logout/errors/races without mutation replay; T96 real browser
refresh/HttpOnly/contexts/logout/CSRF/uncertain mutation checks. Defined before
implementation in ADR-008; observations will be recorded separately.

Observed Phase 6 H03: T91–T94 have 21 real-PostgreSQL cookie/CSRF/role/expiry/
production/Bearer/logout-retry cases; T03 adds four text-boundary regressions.
T95 adds five startup/restoration/logout-race frontend cases. Final complete
verification exits 0: 526 backend and 69 frontend tests, 97% combined backend
coverage. T96 passes six real session groups each in Edge and Chrome; all 32
existing browser groups also pass. Final SQL finds zero inventory/active-seat/
cardinality violations. R13/T63 still needs ChatGPT exports, current post-final
capture, reviewed original-format delivery and approved local trailer spacing
repair. Actual commands, failed runs, evidence and limits: phase-6-report.md.

Owner enhancement H02 (Phase 5B polish; R06/R08/R09/R10/R11): T88 real-service idempotent fictional catalogue, preserved customer activity and distributed occupancy; T89 authoritative capacity/mode/last-seat UI and varied layouts/art; T90 flagship 39/40 stale-browser and independent-connection races, sold-out/cancel/repeat-cancel and GA exhaustion. Tests precede changed behavior; observed evidence is recorded separately. No reset or business-policy change.

Observed H02 gate: T88 adds 13 real-PostgreSQL cases (501 backend total); T89 adds four frontend cases (64 total) and a real mobile-scroll regression; T90 verifies real two-browser 201/409/cancel/repeat behavior and separate synchronized PostgreSQL races for reserved/GA final tickets. All 32 browser groups pass; final combined coverage 97%, complete verification exit 0. Seven seeded scenarios retain their documented initial availability and no inventory/active-seat accounting violations. Full commands, counts, discarded failures, RED/GREEN/refactor hashes, screenshots and archival limitations are in the final polish test-report section. No publication is authorized.

Owner enhancement H01 (Phase 5B, not an official R requirement) extends R04–R10 while retaining their baseline. Defined before implementation: T80 optional mode/layout, numbered seats and quantity-only auto-assignment; T81 selection/ownership validation and atomic conflicts; T82 exact cancellation/history/rebooking; T83 admin additions/deletion/schedule guards and bounds; T84 PostgreSQL partial uniqueness/composite FKs/migration upgrade of old data and fresh schema; T85 independent-connection contested/overlapping booking, cancel/admin races and rollback with final seat/counter accounting; T86 accessible responsive seat selection, conflict/focus refresh and receipt/history labels; T87 real two-session browser conflict and recovery. Decisions/trade-offs: ADR-007. These are planned, not observed results.

Observed Phase 5B: T80–T85 have 41 additional real-PostgreSQL cases; complete regression is 488 backend tests. T86 adds eight frontend tests (60 total); T87 has five real two-customer browser groups, plus the 19 existing browser regressions. SQL checks find no duplicate active reservations or seat/counter accounting violations. Fresh/old-data upgrades, metadata drift and guarded downgrade are exercised. Original native final capture remains pending (T63); no merge/push/deploy is authorized. Actual commands, failures, TDD hashes, screenshots and limits are in the Phase 5B test-report section.

All implementation/test statuses are **planned / not run** in Phase 0. R IDs retain the baseline's meaning. Final Phase 0 review independently checked the complete supplied assessment (4 pages) and FAQ (2 pages); R01–R14 are supported, and R15 is optional. Specific technologies beyond the allowed backend choices/required React and Tailwind, numerical limits and A01–A18 policies are our engineering contract. T cases are inferred acceptance/adversarial scenarios, not leaked or official hidden tests. Test names are planning labels, not existing files. Source mapping is in [Phase 0 report](phase-0-report.md).

## Requirement mapping

| ID | Requirement | Planned module / route or artifact | Acceptance cases / phase |
|---|---|---|---|
| R01 | Approved REST backend, persistent DB | FastAPI/PostgreSQL; architecture, ADR-001/006 | T40–T45; phases 1,7 |
| R02 | Register/login/token | Auth APIs, auth UI, ADR-004 | T01–T09, T50; phase 2/5 |
| R03 | Protected upcoming list/search | GET /api/events and /search | T10–T14, T51; phase 3/5 |
| R04 | Admin create/update/delete/add seats | Four admin mutations; admin UI | T09, T15–T24, T55; phase 3/5 |
| R05 | Required event fields, unique ID/code | Schema/API validation, event forms | T15–T20, T40; phase 1/3 |
| R06 | Positive whole tickets, no overbooking/past | POST /api/events/{id}/book; ADR-002 | T25–T31, T35–T39; phase 4 |
| R07 | Persistent booking and historical total/status | Booking schema and GET /api/bookings/me | T28–T30, T33, T40–T45; phase 4 |
| R08 | Owner cancellation before start, restore once | POST /api/bookings/{id}/cancel | T32–T39; phase 4 |
| R09 | React/Tailwind SPA and complete workflows, including Book on each event | DESIGN.md, all customer/admin pages | T50–T58; phase 5/6 |
| R10 | Disable unavailable/start booking and ineligible cancellation | UI + server checks | T27, T32–T33, T51–T54; phase 4/5 |
| R11 | Genuine TDD, coverage, clean SOLID code | AGENTS.md, test strategy, actual commits/report | T60–T61; every feature phase |
| R12 | Fresh original repository, descriptive commits | New main repository, originality rules | T62; Phase 0/submission |
| R13 | AI attribution, My AI Usage, original histories | prompts/, README and commit audit | T63; every phase; exports pending |
| R14 | Setup, screenshots, report, public repo or bundle | README, final evidence and submission | T64–T65; phases 7/8 |
| R15 | Optional live deployment | Render live at c06f638; read-only verification | T70; authenticated live checks remain open |

## Authentication and authorization

Observed Phase 2: R02 T01–T06 and reusable authorization/provisioning subset of R04/T09 are exercised against real PostgreSQL. T02 synchronizes two actual INSERT connections and checks one committed row; T03 includes A14 boundaries and protected-field injection. T40 covers user role/normalization/uniqueness constraints; T42 verifies empty/repeat/downgrade/re-upgrade migrations and metadata drift. T45 includes sanitized failure handling and known-outage/commit-ambiguity distinction. R11 T60/T61 preserves executed RED/GREEN/refactor history and complete verification. T07/T08 and the four actual admin event operations remain Phase 3/4 work; no unimplemented routes are claimed protected. T50 auth pages remain Phase 5. See the [actual Phase 2 results](test-report.md).

| Test | Behavior and assertions | Level |
|---|---|---|
| T01 | Register valid customer; normalized email/name; response no raw password/hash; DB contains verifiable Argon2id, not plaintext | API/DB |
| T02 | Same normalized email including case/whitespace conflicts; concurrent registration on independent connections yields one row and one 409 | API/DB/race |
| T03 | Missing/extra/malformed/null/oversized fields, invalid email, blank name, password min/max; role injection rejected, never creates admin | API |
| T04 | Correct login; wrong password and unknown email share generic 401; wrong short password still 401 | API |
| T05 | Missing bearer, malformed/tampered/expired token, wrong algorithm/signature/issuer/audience, missing claims, invalid/nonexistent/deleted subject reject | API/security |
| T06 | Auth user/role read from DB; stale JWT role claim cannot elevate; next request reflects role downgrade | API/DB |
| T07 | Every event/booking route, including detail and search, rejects unauthenticated access; no protected data leak | Parameterized API |
| T08 | /bookings/me returns only current user's records; user selectors rejected; event/booking responses expose no other user email or hash | API/DB |
| T09 | Customer denied all four admin operations; admin succeeds when valid; admin seed repeatable and no hardcoded/logged secret | API/DB/CLI |

## Event administration and discovery

Phase 3 observed scope: T07 protects all seven implemented event methods; T09 checks all four admin mutations. T10–T19 and T22–T23 cover actual PostgreSQL catalogue/search/metadata/inventory behavior, including duplicate creation/update races. T20 covers only future/unchanged historical time validation; T21 covers only no-history deletion. Booking-history/FK restrictions, confirmed-booking rescheduling and T24 booking/admin races remain Phase 4. Event-only row-lock waits, post-wait decision time, atomic addition races and failure classification are exercised now. See [actual evidence](test-report.md); no booking-dependent case is marked complete.

Phase 4 observed scope: R06–R08 T25–T39 exercise booking/cancellation, price history, owner-only access and exact start boundaries. T07/T08 cover the three new authenticated routes, private history and rejected user selectors. T20/T21/T24 now cover confirmed-booking schedule protection, any-history deletion/FKs and administrator contention. Independent applications/physical PostgreSQL connections exercise simultaneous last-seat booking, 100 requests for ten seats, duplicate cancellation, mixed book/cancel/add and both actual lock orders for booking vs cancel/add/price/delete/reschedule and cancellation vs rescheduling. T41 checks committed records, exact totals, statuses, no orphans and capacity accounting after every race. T31/T34/T38/T39 include faults after real writes, event/booking lock waits/timeouts and commit classification without retries. T40/T42 cover restrictive foreign keys, money/status/ticket checks and Phase 3 data across migration upgrade/downgrade/re-upgrade with no metadata drift. Persistence is checked across independently started API lifespans; T43 named-volume/PostgreSQL crash-restart coverage was not newly exercised. Frontend T50–T58 remain Phase 5; no complete browser booking flow is claimed. Actual commands, outcomes and limitations are in the test report.

| Test | Behavior and assertions | Level |
|---|---|---|
| T10 | Upcoming strictly future only; sold-out included; empty array; datetime then UUID ordering stable | API/clock/DB |
| T11 | Each name/venue/category/date/price filter alone and combined AND; category exact vs substring; case behavior documented | API/DB |
| T12 | Date-only IST day bounds (upper exclusive), inclusive datetime/price edges, free price, timezone-equivalent instants; reversed ranges, invalid formats, repeated/unknown/empty params rejected | API |
| T13 | Literal `%`, `_`, backslash and quote characters cannot become wildcards/SQL; empty result; /search never parsed as UUID | API/DB |
| T14 | Admin scope=all includes past; customer denied; default upcoming; detail historical ID works; missing ID 404/malformed 422 | API |
| T15 | All required event fields persist; server UUID unique; normalized code; description optional/null | API/DB |
| T16 | Duplicate code create/update and concurrent create yield 409/one winner; unchanged own code allowed; other fields unchanged on conflict | API/DB/race |
| T17 | Missing/blank/oversized/string-type fields, naive/invalid/past timestamps, numeric/string prices accepted exactly; invalid syntax/negative/too precise/too large/nonfinite/bool rejected | API |
| T18 | Initial seats 0 and max-bound accepted, negative/fractional/bool/string/null/huge rejected; capacity equals availability | API/DB |
| T19 | PUT preserves omitted editable fields; rejects empty body/null for required fields; disallows capacity/available/id; even below-booked capacity injection rejected with no change | API/DB |
| T20 | Schedule change with confirmed bookings 409; metadata/price edit allowed; cancelled-only time edit allowed if future; unchanged time allowed | API/DB |
| T21 | Delete no-history event 204; any confirmed/cancelled history blocks 409; no orphan; missing/malformed ID correct | API/DB |
| T22 | Add seats positive integer increments both quantities, including sold-out; zero/negative/fraction/bool/string/null/missing rejected | API/DB |
| T23 | Add seats capacity overflow 409; all failed changes leave full prior state intact | API/DB |
| T24 | Concurrent admin update/add/delete vs booking has a serializable outcome under event lock; price/time/capacity policies remain true | Race |

## Booking, cancellation and contention

| Test | Behavior and assertions | Level |
|---|---|---|
| T25 | 1/multiple/exact remaining tickets succeed; server owner, confirmed status and timestamp persisted; total exact | API/DB |
| T26 | Tickets 0/negative/fraction/2.0/bool/string/missing/null/huge; extra user/price/total fields rejected; no writes | API |
| T27 | Exceeds availability/sold-out 409; missing event 404; just before start succeeds, exactly at/after fails; recheck after lock wait | API/DB/clock |
| T28 | Price update after booking cannot change unit/total snapshot; decimals such as 0.10 *3 yield 0.30; max arithmetic fits schema | Unit/API/DB |
| T29 | Booking record persists across sessions/restart with IDs, tickets, timestamp/status; My Bookings order deterministic | DB/API |
| T30 | Intentional repeated bookings create separate records; client cannot choose ownership or totals | API/DB |
| T31 | Failure after inventory decrement/before insert/at commit rolls back inventory and booking; no false success | Fault-injected DB/API |
| T32 | Owner cancellation just before start restores exact tickets once; record remains cancelled with timestamp and unchanged monetary history | API/DB/clock |
| T33 | Missing/non-owner/other admin 404; already cancelled 409; at/after start 409; no inventory/status changes on failure | API/DB |
| T34 | Failure after cancellation status write/before restoration or commit rolls back both; no partial cancellation | Fault-injected DB/API |
| T35 | Two independent clients last seat: one success/one 409; final inventory 0 and one confirmed ticket | Real PG race |
| T36 | 100 valid one-ticket requests/10 seats: 10 successes/90 business conflicts only if no infrastructure failures; totals/invariant checked | Real PG contention |
| T37 | Two simultaneous cancellations: one 200/one 409, single restoration; booking+cancel+add seats conserve inventory | Real PG race |
| T38 | Booking vs price/time/delete updates and lock wait over start; fresh locked values decide; no orphan or incorrect snapshot | Real PG race/clock |
| T39 | Two separately started API instances share DB; mixed operations maintain inventory; lock timeout rolls back; uncertain commit never auto-replayed | Multi-instance/DB |

## Persistence, UI and delivery

Phase 5 observed scope: R02/R09/R10 T50–T58 now have executed frontend/browser evidence. Six RTL files exercise authentication, protected navigation, URL-backed seven-filter discovery, stale responses, quantity/price presentation, server-confirmed receipts, uncertain mutation recovery, own cancellation and all four administrator operations. Real Edge against FastAPI/PostgreSQL executes registration through cancellation and admin create/edit/add/delete, an actual last-seat conflict and response loss after an actual committed booking. T56/T57 add six-width reflow, maximum-length metadata at 320 CSS px, mobile focus visibility, modal/menu keyboard behavior, rendered contrast and reduced motion. Browser-clock expiry/start checks describe client behavior; backend boundaries remain covered by real PostgreSQL tests. OS-level zoom, screen-reader announcements and a cross-browser/device matrix are not claimed. T60/T61 preserve executed RED/GREEN/refactor commits and the complete verification script; T62 records original SVG provenance. T63 remains incomplete until post-final native capture, earlier ChatGPT exports and submission review/delivery. See the [actual Phase 5 evidence](test-report.md).

| Test | Behavior and assertions | Level |
|---|---|---|
| T40 | Direct SQL violates unique/FK/check constraints: negative/excess inventory, invalid role/status, nonpositive tickets, incorrect total/timestamp consistency; transaction rejected | Real PG |
| T41 | After every race, new connection checks available=capacity-SUM(confirmed), bounds, no orphans and stored totals | Real PG |
| T42 | Alembic upgrades empty DB to head; tables/indexes/constraints present; second upgrade no-op; reviewed downgrade/re-upgrade only on disposable DB | Migration |
| T43 | Stop/start services with named development volume retains users/events/bookings; test database isolated from dev | Compose |
| T44 | Per-test committed fixtures isolated; separate race connections use visible seed rows; cleanup never targets non-test DB | Harness |
| T45 | Readiness fails safely when DB/schema unavailable; recovery succeeds; no topology/secrets in output; rollback/session cleanup | Integration |
| T50 | Register/login errors, password toggle, auth navigation, memory-session expiry/401 clearing, safe return path | Vitest/RTL/browser |
| T51 | Loading/empty/error/retry, each filter and clear, reversed ranges, latest request wins, sold-out still visible; Book on each event opens quantity flow, disabled when sold out/started including while list remains open | Vitest/RTL/API |
| T52 | Detail quantity input, exact preview, sold-out/started disable, pending duplicate-click prevention; keyboard booking | Vitest/RTL/browser |
| T53 | Conflict refresh, success receipt from API, uncertain outcome points to My Bookings; no optimistic success or automatic retry | Vitest/RTL |
| T54 | Own bookings/status/history, cancel eligibility/dialog/focus, concurrent eligibility loss, cancellation success | Vitest/RTL/browser |
| T55 | Admin create/edit/delete/add seats incl. past events, backend role denial, history/schedule conflicts and field errors | Vitest/RTL/browser |
| T56 | 360/390/768/1024/1440px, 320px reflow/zoom, long text, no overflow, 44px targets, sticky controls do not hide focus | Browser/manual |
| T57 | Keyboard, landmarks/headings, labels, focus return/Escape, live status, text/nontext contrast and reduced motion | Browser/accessibility |
| T58 | Full real API smoke: register/login -> discover/filter/detail -> book -> My Bookings -> cancel; admin create/edit/add/delete unbooked event and reject booked deletion | Browser |
| T60 | Inspect genuine requirement-linked RED/GREEN/refactor commits and actual command evidence; final branch green | Process audit |
| T61 | Ruff, ESLint, strict TS, meaningful coverage review, Vitest/Pytest, production build and no disabled failing checks | CI |
| T62 | Fresh repo history, no copied application/previous projects, descriptive commits, original asset provenance | Review |
| T63 | Every relevant AI session exported/original or complete-copy fallback; inventory/hash/redaction audit; truthful coauthors and My AI Usage | Evidence audit |
| T64 | Clean checkout exact setup/test commands, screenshots of actual app, actual results/limitations, no secrets | Reproduction/review |
| T65 | Owner-chosen public repository access or verified Git bundle/clone; final submission before deadline | Owner delivery |
| T70 | P1 deployment HTTPS/real URL, smoke tests and CI/CD only if delivered | Deferred P1 |
| T71 | P1 idempotency same-key replay, key/payload conflict, per-user scope and concurrent single booking; failure/expiry policies | Deferred P1 |

P1 rate limits/observability/load results and all P2 technologies are outside Phase 0 implementation. No acceptance row is marked passed merely because a document exists. Owner resolves A01–A18 and missing AI evidence before implementation/submission gates as applicable. Original source reading is now complete; submission access/link verification is still outstanding.

## Phase 1 foundation acceptance (defined before implementation)

R01/R11/R14: T42 migration on empty PostgreSQL and repeat upgrade; T43 separate dev/test services/storage; T44 guarded test target and independent committed connections; T45 live/ready with DB/schema failure and recovery, session cleanup and safe errors. R09/R11: T56/T57 minimal semantic Evently shell, skip navigation, responsive/reduced-motion tokens (full visual gate stays Phase 5). T61 locked installs, lint/types/tests/build. Foundation tests are subsets, not completion of future domain cases. Typed settings must reject non-PostgreSQL URLs and unsafe production origins. HTTP errors must not echo input, SQL or secrets.

Observed Phase 1: T42 foundation migration; T43 persistence/isolation; T44 committed independent connections and guarded cleanup; T45 health/schema/error/session subsets; T56/T57 shell subsets; T61 lint/types/tests/build executed. Domain cases remain planned, including auth/events/bookings/concurrency. See [actual evidence](test-report.md); foundation coverage does not complete R02?R10. T63 remains incomplete: ChatGPT exports and active-session post-final capture/submission review are outstanding.
