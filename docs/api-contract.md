# Evently API contract

Phase 6 integration: owner-approved `0cef0a2` includes the reserved-seating
enhancement on main. Earlier feature-branch/fallback statements below describe
the historical Phase 5B gate. ADR-008 adds the current browser transport.

## Phase 6 browser session transport (owner enhancement H03)

All eleven mandatory routes and `/api/auth/login` Bearer JSON remain intact.
Event/booking routes also accept the HttpOnly JWT cookie with the same expiry
and DB user/role checks. A present Authorization header takes precedence;
invalid headers cannot fall back to cookies.

- POST `/api/auth/session`: LoginRequest, trusted exact Origin and JSON; returns
  200 `{user, expires_at, csrf_token}` plus cookie, without a JWT in JSON.
- GET `/api/auth/session`: cookie-only restoration; returns the same metadata
  with current DB role, absolute expiry, and no renewal; invalid/expired -> 401.
- DELETE `/api/auth/session`: trusted Origin plus session-bound `X-CSRF-Token`;
  returns 204 and deletes the exact cookie scope; no server-side revocation.
  With no cookie, a trusted-Origin retry returns 204 to confirm the empty browser;
  any present cookie, including an expired one, still requires CSRF proof.
- Cookie-authenticated domain POST/PUT/DELETE requires both trusted Origin and
  matching CSRF header, otherwise 403 `CSRF_REJECTED` before mutation. Bearer
  clients require neither cookies nor CSRF headers.
- Successful session responses use `Cache-Control: no-store`. Host-only cookie:
  Path=/, HttpOnly, SameSite=Lax, Max-Age=1800. Production adds Secure and uses
  `__Host-evently_session`; local HTTP uses `evently_session`. Credentialed CORS
  permits only configured exact origins and the CSRF header.

Startup/focus restoration is GET only; never replay bookings/cancellations.
Use same-origin `/api` hosting (Vite proxy locally, HTTPS reverse proxy in
production). Cross-site hosting is unsupported. ADR-008 records the trade-offs.

## Owner enhancement on feature/reserved-seating (Phase 5B)

This additive contract supersedes only the corresponding baseline schema restrictions below on the enhancement branch. Main at 662912d remains the assessment fallback. See ADR-007 for resource bounds/trade-offs.

- EventCreate optionally accepts `seating_mode` (`general_admission` default, or `reserved`) and `seating_layout: {rows: 1..50, columns: 1..40}` with strict integers. Reserved initial `available_seats` must equal rows × columns. GA rejects a layout. Mode/columns stay immutable through PUT. Event responses add `seating_mode` and nullable `seat_columns`.
- Authenticated `GET /api/events/{id}/seats` returns ordered `{id, label, row_number, seat_number, available}` entries, or `[]` for GA. No owners/booking IDs are exposed. Missing event 404; missing auth 401; malformed ID 422.
- BookRequest retains required `tickets`, adds optional `seat_ids` (unique nonempty UUID array, maximum 2,000, length equals tickets). Omitted selection on reserved events assigns first available seats in row order, without an adjacency promise. Null/malformed/foreign/duplicate/mismatched selections or explicit IDs on GA fail 422; occupied selections fail 409 `SEATS_UNAVAILABLE` without partial writes. Existing quantity-only GA behavior/limits remain.
- Booking responses add `seats: [{id, label}]` in immutable position order, including cancelled history. Existing/GA records return `[]`. Money, ownership, time, cancellation and no-replay semantics are unchanged.
- Add-seats retains `{seats: integer}` and appends positions in the existing column width for reserved events. Partial last rows are allowed. Reserved capacity beyond 2,000 fails 409 `SEATING_LIMIT`; GA keeps its INTEGER bound. Any history blocks deletion; confirmed bookings block rescheduling as before.
- Frontend selection is not a hold. Open/focus/conflict refreshes are GET only. No automatic mutation retry after unknown outcomes.

Status: owner-approved on 11 December 2026 with the Phase 1 amendments; the eleven required methods and paths are fixed. Policies reference [A01–A18](assumptions.md). Phase 4 implements all eleven methods, supporting authentication/event detail/health routes, booking-history deletion restrictions, confirmed-booking schedule restrictions and booking/admin contention rules. All request JSON objects reject unknown fields. API version is implicit in `/api` for this assessment; a later version must not silently break these paths.

Final source review verified all eleven routes/access rules and `tickets`/`seats` names against assessment pages 1–2. Other schema types, status codes and query names are approved engineering choices rather than official assessment mandates. Approved policy amendments are recorded in assumptions.md. Actual Phase 4 evidence is in the test report; full frontend flows remain Phase 5.

## Common types and schemas

Content type is `application/json`. IDs are canonical UUID strings; malformed IDs return 422, well-formed missing IDs return 404. Timestamps are RFC 3339 with an explicit offset, converted to UTC and returned with `Z`. Naive/invalid timestamps fail. Monetary input accepts JSON numeric tokens parsed directly to Decimal, or unsigned decimal strings with digits and at most two fraction places. Numeric exponent notation is allowed within bounds/precision; string exponents are rejected. Reject bools, nonfinite values, excessive precision and values outside 0..99999999.99; never round input silently. Output always has two places. Currency is INR. Bounds and normalization below apply consistently in API, services and database.

| Schema | Fields and rules |
|---|---|
| RegisterRequest | `name`: trimmed nonblank string, 1..100 chars; `email`: validated email <=254 chars, trim/lowercase; `password`: 8..128 chars preserved exactly, not trimmed; `role` forbidden |
| LoginRequest | `email`: same normalization/validation; `password`: nonempty string <=128 chars (wrong short passwords yield generic 401, not registration-policy validation) |
| User | `id`, `name`, `email`, `role` (`customer` or `admin`), `created_at`; no password/hash |
| LoginResponse | `access_token` string, `token_type`: `bearer`, `expires_in`: 1800 seconds, `user`: User; never log response body |
| EventCreate | `event_code`: 1..40 chars after trim/uppercase, printable Unicode text including punctuation/internal spaces; reject control/nonprintable characters; `name`: 1..160 trimmed; `venue`: 1..200 trimmed; `category`: 1..60 trimmed; `description`: nullable string <=5000 chars, optional default null; `event_datetime`: aware timestamp strictly future; `ticket_price`: validated decimal string or JSON number 0..99999999.99; `available_seats`: strict JSON integer 0..2147483647 |
| EventUpdate | Partial update of the editable fields in EventCreate **except** `available_seats`; at least one editable field required. Omitted fields retain their values; explicit null clears only nullable `description`. The aware `event_datetime` must be future if changed; an unchanged historical time is allowed for metadata edits. `id`, audit timestamps, capacity and availability forbidden. Empty object fails 422; unchanged own code is valid |
| Event | `id`, `event_code`, `name`, `venue`, `category`, `description`, `event_datetime`, `ticket_price`, `currency`: `INR`, `total_capacity`, `available_seats`, `created_at`, `updated_at` |
| BookRequest | Exactly `tickets`: strict JSON integer 1..2147483647; no user ID, client price or total |
| AddSeatsRequest | Exactly `seats`: strict JSON integer 1..2147483647; resulting capacity must fit signed INTEGER |
| Booking | `id` (booking reference), `user_id` (current owner only), `event_id`, `event`: EventSummary, `tickets`, `unit_price_snapshot`, `total_price`, `currency`: `INR`, `booked_at`, `status`: confirmed/cancelled, `cancelled_at`: timestamp or null |
| EventSummary | `id`, `event_code`, `name`, `venue`, `category`, `event_datetime` (current event metadata; money comes from booking snapshots) |

Quantities reject zero where positive is required, negatives, fractions (including `2.0`), bools, numeric strings, missing/null and overflow. Required fields cannot be whitespace-only. Required strings must actually be strings. Decimal multiplication is server-side. Normalization happens before uniqueness checks; the DB unique constraint settles races.

Example required bodies:

```json
{"tickets": 2}
```

```json
{"seats": 50}
```

## Mandatory routes (exactly eleven)

| Method | Path | Auth / authorization | Request | Success | Additional expected failures |
|---|---|---|---|---|---|
| POST | /api/auth/register | Public; always customer | RegisterRequest | 201 User | 409 EMAIL_EXISTS; 422 |
| POST | /api/auth/login | Public | LoginRequest | 200 LoginResponse | 401 INVALID_CREDENTIALS; 422 |
| POST | /api/events | Bearer; admin | EventCreate | 201 Event | 403; 409 EVENT_CODE_EXISTS; 422 |
| GET | /api/events | Bearer; customer/admin | No body; optional `scope` below | 200 Event[] | 403 for non-admin scope=all; 422 |
| GET | /api/events/search | Bearer; customer/admin | Query filters below; no body | 200 Event[] | 422 INVALID_RANGE / validation |
| PUT | /api/events/{id} | Bearer; admin | EventUpdate | 200 Event | 403/404; 409 EVENT_CODE_EXISTS or SCHEDULE_LOCKED; 422 |
| DELETE | /api/events/{id} | Bearer; admin | No body | 204; empty body | 403/404; 409 EVENT_HAS_BOOKINGS |
| POST | /api/events/{id}/book | Bearer; current user (admin may book as self) | BookRequest | 201 Booking | 404; 409 EVENT_STARTED or INSUFFICIENT_SEATS; 422 |
| POST | /api/events/{id}/add-seats | Bearer; admin | AddSeatsRequest | 200 Event | 403/404; 409 CAPACITY_LIMIT; 422 |
| GET | /api/bookings/me | Bearer; current user only | No body or user selector | 200 Booking[] | 401 |
| POST | /api/bookings/{id}/cancel | Bearer; original owner only | No body | 200 Booking with cancelled status | 404 missing/non-owned; 409 ALREADY_CANCELLED or EVENT_STARTED |

All protected routes also return 401 for missing, expired, malformed, tampered, unsupported-algorithm or nonexistent-subject tokens. Add `WWW-Authenticate: Bearer` on 401. Authenticated non-admin users receive 403 on admin routes before resource lookup. Cancellation has no administrator override. Unknown paths return normalized 404; unsupported methods 405 with Allow; unsupported content type 415. Unexpected internal failures return sanitized 500; confirmed rolled-back temporary DB unavailability/lock timeout returns 503. No inventory changes survive a failed transaction. Client disconnect/transport loss after commit has an unknown outcome, not a promise of rollback.

## Search and collection rules

GET /api/events defaults to `scope=upcoming`; include only `event_datetime > now`, including sold-out. Proposed additive `scope=all` requires admin and includes past events for management; other values fail 422. Both use `(event_datetime ASC, id ASC)`. No pagination in P0; return a JSON array, including `[]` for no results. My Bookings returns both statuses and past/upcoming records ordered `(booked_at DESC, id ASC)`, only for the authenticated principal. It accepts no query parameters: user selectors and other filters fail 422 (T08).

| Parameter | Meaning / validation |
|---|---|
| name | Trimmed nonempty literal substring, case-insensitive, max 160 |
| venue | Trimmed nonempty literal substring, case-insensitive, max 200 |
| category | Trimmed nonempty case-insensitive exact match, max 60 |
| date_from | Date-only: inclusive Asia/Kolkata midnight; aware timestamp: inclusive instant |
| date_to | Date-only: exclusive next-day Asia/Kolkata midnight; aware timestamp: inclusive instant |
| price_min | Decimal query string, inclusive lower bound, 0..99999999.99 |
| price_max | Decimal query string, inclusive upper bound, same bounds |

All present filters combine with AND and the upcoming condition. Reject reversed date/price ranges and malformed/empty filter values with 422. Escape `%`, `_` and backslash for literal substring semantics; use bound parameters. Date-only strings are ISO YYYY-MM-DD and interpreted in Asia/Kolkata, explicitly labelled in the UI. Aware datetime strings include an offset and are converted to UTC; naive datetime strings fail. Mixed bounds use those same rules; reject empty/reversed effective intervals (equal inclusive instants are allowed). Date-only upper bounds are exclusive, avoiding artificial end-of-day microseconds. Unknown query parameters and repeated instances of the same filter are rejected with 422 to catch typos rather than silently ignoring filters.

Register static `/api/events/search` before additive `GET /api/events/{id}`. Tests exercise literal `/search`, UUID detail, nonexistent ID and malformed ID separately. Dynamic routes use the exact `{id}` contract.

## Approved additive endpoints (not replacements)

- `GET /api/events/{id}`: authenticated, 200 Event including past event for history links; 404 missing, 422 malformed. Booking eligibility still comes from server time/inventory.
- `GET /api/auth/me`: authenticated, 200 User for current DB role; 401 invalid subject/token.
- `GET /health/live`: public, 200 `{"status":"ok"}` when process responds.
- `GET /health/ready`: public, 200 `{"status":"ready"}` or 503 `{"status":"unavailable"}` based on bounded DB/schema readiness check; no credentials/topology. Health is the explicit exception to domain error envelope below.

## Error envelope

```json
{
  "error": {
    "code": "INSUFFICIENT_SEATS",
    "message": "The requested number of tickets is no longer available.",
    "fields": []
  }
}
```

Validation uses `code: VALIDATION_ERROR` or `INVALID_RANGE`, message suitable for users, and `fields` entries `{"field":"tickets","code":"positive_integer","message":"Enter a positive whole number."}`. Field paths use dotted names including `query.date_from` or `path.id`. Never echo input values, passwords, tokens, SQL, stack traces or raw Pydantic exception context. Always provide `fields` (empty if not field-specific). Standard codes include NOT_FOUND, FORBIDDEN, UNAUTHENTICATED, INVALID_CREDENTIALS, EMAIL_EXISTS, EVENT_CODE_EXISTS, EVENT_HAS_BOOKINGS, SCHEDULE_LOCKED, EVENT_STARTED, INSUFFICIENT_SEATS, ALREADY_CANCELLED, CAPACITY_LIMIT, TEMPORARILY_UNAVAILABLE and INTERNAL_ERROR.

Error priority: authenticate and enforce role before use-case resource lookup; boundary parsing failures remain 422 for otherwise authenticated requests. Booking checks event existence then start time then quantity-versus-availability under lock. Cancellation checks owner first, then confirmed status, then start time under locks. Duplicate cancellation therefore remains ALREADY_CANCELLED even after start. Register error handlers consistently and verify actual FastAPI validation ordering in API tests.

## Invariants and client behavior

Book and cancellation write atomically; success only after commit. Book snapshots price and computes total, quantity never changes after booking. Add-seats changes capacity/available together; PUT cannot bypass it. Delete with any booking history is forbidden. Strictly future time is checked after lock acquisition, including exact-boundary tests. Full race semantics are in [ADR-002](adr/002-postgresql-transactions.md).

UI must disable pending mutations, refresh details on inventory conflict, preserve field input on recoverable errors, clear auth on 401, and never automatically retry a booking after transport loss. Check My Bookings to resolve uncertainty. No payment has occurred. Add idempotency only as tested P1 work with a revised contract. Phase 1+ must compare generated OpenAPI against this document; status codes and schema changes require explicit review.
