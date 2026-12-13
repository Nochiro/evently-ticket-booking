# Decisions and discrepancies for owner review

Phase 6 H03 amendment, explicitly requested by the owner: ADR-008 supersedes A16
for browser transport. A 30-minute HttpOnly JWT cookie survives refresh until
fixed expiry. Exact-Origin/session-bound CSRF protects cookie mutations. Bearer
clients and server authorization remain; no localStorage, refresh tokens,
sliding expiry or session database is introduced.

Status: A01–A18 approved by the owner on 11 December 2026 in the Phase 1 request, with the amendments below. These are engineering policies, not additional official assessment requirements. Phase 1 and local commits are authorized; later phases retain their review gates.

## Source and schedule limitations

- Final review on 11 December 2026 read all four pages of `docs/reference/assessment.pdf` and both FAQ pages. The required routes and core rules match R01–R14; R15 is explicitly optional. See the source verification in [Phase 0 report](phase-0-report.md). The A01–A18 policies below remain proposals, not official requirements. PDFs must remain private without redistribution permission.
- The supplied deadline is Sunday, 13 December 2026, 22:00 IST; target submission 20:00 IST. The phase table sums to **15 h 45 min including 2 h buffer**, not a guaranteed delivery time. Phase 0's 45 minutes and Phase 1's 1 hour are optimistic given environment and evidence gaps.
- DESIGN.md is required now by the current request, although the baseline phase table mentions it again in Phase 5. Phase 5 implements and validates it.
- Dependency versions were unspecified; current registry metadata reveals real compatibility conflicts. See [dependencies](dependencies.md). Resolution/installation is deferred to Phase 1.

## Approved business and contract policies

| ID | Approved policy | Reason / consequence | Review priority |
|---|---|---|---|
| A01 | UUID IDs; INR only; accept validated JSON numeric or decimal-string prices; exact Decimal calculations/storage and fixed two-place decimal-string output | Reject excessive precision, nonfinite values, bools and values outside 0..99999999.99; no silent rounding | Approved |
| A02 | Email trim + lowercase for identity; display names trimmed; event codes trim + Unicode uppercase, 1..40 characters after normalization, printable text including punctuation and internal spaces; reject control/nonprintable characters | Case variants cannot create duplicates; no ASCII-only alphabet; email local part intentionally case-insensitive | Approved |
| A03 | Public registration rejects `role` and unknown fields; customer only; admin provisioned by explicit CLI using environment values | Prevents privilege injection; no admin registration API | Before auth |
| A04 | Create accepts `available_seats` 0..2,147,483,647 and initializes capacity; mandatory PUT accepts at least one editable metadata field, preserving omitted fields; never capacity or availability | Explicit null allowed only for nullable description; no implicit seat mutation; zero-capacity events listed sold out | Approved |
| A05 | Add-seats increases capacity and availability together; reject integer overflow with 409 | Keeps active bookings consistent; no small arbitrary booking limit | Before events |
| A06 | Delete only with no booking history, including cancelled history; 409 otherwise | Preserves booking records; no event cancellation/refund feature | Before events |
| A07 | Reject schedule changes while any confirmed booking exists; allow other metadata/price edits; changed schedules must be future | Avoids changing cancellation rights; when only cancelled records exist, time edits are allowed | Before events |
| A08 | Historical bookings retain monetary snapshots, but show current event metadata and immutable event ID | Full historical event metadata snapshots are outside P0; disclose metadata changes in UI | Before booking/UI |
| A09 | `event_datetime > server time` means upcoming; book/cancel at equality fail; decision time sampled after locks | A transaction admitted just before start may commit just after; not a guarantee of commit-before-start | Before concurrency |
| A10 | Repeat cancellation returns 409; other owner's booking (including admin) returns 404 | Restores seats once and hides existence; admin role grants no ownership override | Before cancellation |
| A11 | Name/venue literal case-insensitive substrings; category case-insensitive exact match; filters AND; datetime then UUID order. Date-only bounds use Asia/Kolkata: lower inclusive local midnight, upper exclusive next local midnight. Aware datetime bounds are inclusive instants. Price bounds inclusive | Date-only covers the whole selected day without precision gaps; timezone interpretation does not depend on server/browser settings; literal wildcard escaping | Approved |
| A12 | No P0 pagination; customer catalogue is upcoming only; add admin `scope=all` on GET /api/events | Small assessment data; admin can manage past events without replacing mandatory route; large data may require pagination later | Before events/UI |
| A13 | GET /api/events/{id}, GET /api/auth/me and live/ready routes supplement required APIs | Detail navigation, role bootstrap and safe health checks | Before API |
| A14 | Password 8..128 Unicode characters, preserve exact input; Argon2id; encourage longer passphrases without forced composition rules | Owner-approved policy; no trimming | Approved |
| A15 | Price 0..99,999,999.99; tickets 1..2,147,483,647 subject to availability; total NUMERIC(20,2) | Schema-derived bounds; free events allowed, no arbitrary per-customer cap | Before schema |
| A16 | 30-minute HS256 access token in browser memory; refresh loses login; validate DB user and current role | Simpler P0 auth; token revocation and persistent login not delivered | Before auth/UI |
| A17 | Failed DB operations roll back; no automatic mutation retry after uncertain commit; 503 for known rolled-back lock timeout | Avoids duplicate bookings without idempotency; ambiguous outcome requires checking My Bookings | Before booking |
| A18 | JSON login (email/password), array collection responses and stable custom error envelope | Small direct REST contract; API consumers need explicit error handling | Before API |

Capacity editing is conditional in the baseline, so it is deliberately not exposed in P0. A PUT attempt containing capacity or availability is rejected, including a below-booked value; no capacity-decrease feature is invented. If approved later, lock the event, derive confirmed quantity, reject lower capacity and recalculate availability in the same transaction.

Quantities use strict JSON integers: `2` is valid, `2.0` and exponent-form `2e0` are rejected even when mathematically integral. Strings, booleans, fractions, zero/negative positive quantities and overflow are rejected. Initial capacity alone permits zero.

All eleven mandatory routes and official role/ownership constraints remain fixed. Remaining A policies are accepted as originally proposed.

## Source-review cautions (policies not changed)

The PDFs do not prescribe UUIDs, currency, price JSON types, request/response field names beyond `tickets`/`seats`, password length, error status codes, search matching/bounds, update completeness, historical deletion rules or rescheduling restrictions. PostgreSQL, JWT, Docker, Argon2id and the rest of our detailed stack are project choices/owner requirements, not all assessment mandates. The official persistence requirement allows other databases, but our approved PostgreSQL choice remains unchanged.

The Phase 1 owner request resolves the earlier numeric-price, partial-PUT, date-only and password-policy review items. Deletion and rescheduling safety policies remain accepted. Numeric JSON tokens must be parsed directly to Decimal before price validation (not reconstructed from binary floats); numeric exponent notation is accepted within precision/bounds. Decimal strings use unsigned digits and an optional one/two-place fraction, without exponent notation. These policies will be implemented/tested in their feature phases.
