# Phased implementation plan

Planning date: 11 December 2026, Asia/Kolkata (IST). Submission deadline supplied by owner: **Sunday 13 December 2026, 22:00 IST**. FAQ page 1 confirms 13 December, 10 PM; year/timezone come from the owner, not explicit FAQ text. Target 20:00 IST for delivery buffer. Preserve Saturday study/exam time described in the baseline. Estimates are active engineering time, not commitments; actual available hours and exam duration have not been confirmed.

The owner approved Phase 0, the first foundation commit and Phase 1 on 11 December 2026. A01?A18 and DESIGN.md are accepted with amendments in assumptions.md. ChatGPT planning provenance is confirmed. Stop at Phase 1 review before implementing Phase 2.

| Phase | Dependency / focused work | Acceptance and testing gate | Baseline estimate | Main risk |
|---|---|---|---:|---|
| 0: foundation | Read full baseline and now-supplied PDFs; inspect environment; fresh repo; docs/ADRs/design; AI inventory | Documents consistent, eleven routes mapped, assumptions explicit, actual review evidence; owner reviews before commit | 45 min (optimistic) | Final archive/approval pending |
| 1: executable foundation | Phase 0 approved; Docker resources/runtime ready; resolve lockfiles; Compose DB/migrations/API test harness/CI skeleton | Clean install; PostgreSQL ready; Alembic empty DB upgrade and no-op repeat; direct constraints/test-isolation checks; no app feature dump | 1 h (high risk) | Low disk space, dependency/transport compatibility; engine now reachable |
| 2: identity | Schema/harness green; A02/A03/A14/A16 accepted | Small genuine TDD slices: register -> duplicate/validation -> login -> JWT -> roles -> admin CLI; T01–T09 green | 1.5 h | Auth details, token leakage, preserving real RED commits |
| 3: events | Auth/roles green; event policies reviewed | Create -> list -> filters -> update -> delete -> add seats; T10–T24 incl. route order and races | 1.5 h | Update/time semantics, uniqueness races, all-field validation |
| 4: bookings | Event services/locks exist; transaction ADR accepted | Book -> snapshots -> boundary/rollback -> owner history -> cancel -> concurrent races; T25–T41 | 2.5 h | Real connection coordination and uncertain commits |
| 5: frontend | API contract stable; approved DESIGN.md | Auth -> Explore/detail -> booking/receipt -> My Bookings/cancel -> admin; interaction T50–T57, real API | 3 h | Original design plus complete states/mobile/accessibility takes time |
| 6: integration | All official flows implemented | Real customer/admin browser smoke, security/negative regression, fresh-state tests; no mocked end-to-end claims | 1.5 h | Cross-layer gaps and stale data |
| 7: reproduction/CI | Focused gates green | Clean checkout/locked installs, Compose startup+migration, persistence restart, final CI lint/types/tests/build | 1 h | Platform drift and resource constraints |
| 8: submission evidence | Working app/tests/reproduction | Actual test report/screenshots/setup, full AI archives and coauthor audit, secrets/originality check; owner chooses public repo or bundle | 1 h | Missing original histories/submission link/publication approval |
| Buffer | Reserved debugging/submission | Use for defects and delivery; do not fill with stretch features | 2 h | Late failures |

Baseline total: 15 h 45 min including buffer. The remaining Phase 1–8 estimate is 13 h plus 2 h buffer, and may be longer. Do not cut official functionality, TDD evidence, transaction tests or AI transparency to fit this estimate. Cut P1/P2 first. Re-estimate after Docker starts and dependency resolution; if the remaining P0 work does not fit, tell the owner early with concrete remaining requirements.

## Phase 1 entry checklist (historical plan; actual evidence in test-report.md)

1. Owner reviews proposed assumptions/API/ADRs and gives permission for the first foundation commit and next phase. Confirm earlier planning provenance for trailers.
2. Confirm adequate disk/memory; the final review now reaches Docker Desktop's Linux engine, but C: has very little free space. No automatic pruning/deleting unrelated images or files. Python and PostgreSQL can run entirely in approved containers; native installs are unnecessary for this workflow.
3. Resolve/pin Python 3.14.11, Node 24.24.0 and package candidates; verify HTTPX/Starlette behavior and peer ranges; record exact image digests after availability check.
4. Introduce small configuration/migration changes with meaningful checks. New application behavior follows RED/GREEN; environment smoke checks are not misrepresented as business-feature TDD.
5. Use separate PostgreSQL test storage and refuse destructive cleanup outside the test target. Add the first CI checks without secrets or deployment actions.

## Ongoing phase report

State requirement IDs implemented, actual commands/results and failures, genuine commits, changed decisions, outstanding exports, risks and recommended next phase. At each gate stop for owner review according to the baseline. A gate is not passed by claiming tests "should work". No remote, push, deploy, public share or global tool installation is implied by planning.

## After P0 is stable

P1 order: live deployment/CI-CD -> richer observability -> measured load tests -> idempotency/rate limits -> useful product refinements -> optional metrics tooling. Check provider costs/limits and obtain explicit deployment/publication approval at that time. P2 follows [scaling triggers](scaling-strategy.md), never automatic. The assessment PDF's submission section is now verified, but its upload link is a placeholder; obtain the actual submission destination from the owner's email. CI/CD and deployment are official differentiators, not required core functionality; simple CI remains our own P0 commitment.

Documentation budget after this review: freeze the initial environment/Phase 0 reports as dated evidence, keep ADRs stable until a decision changes, and update API/assumptions/test mapping only for real changes. Use lockfiles as installed-version authority once resolved. No new planning documents or general documentation rewrite before implementation; prioritize test-first slices when the next phase is authorized.

Phase 1 completion work is recorded in test-report.md. Stop at owner review; Phase 2 auth/RBAC remains unauthorized until that gate.
