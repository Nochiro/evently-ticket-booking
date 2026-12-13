# Security design and limitations

Phase 6 H03 supersedes the memory-only browser statements below. The owner found
refresh logout unnecessarily disruptive. ADR-008 records the accepted replacement:
fixed-expiry HttpOnly/SameSite=Lax JWT cookie, Secure/host-prefixed in production,
current DB role checks, explicit Origin and session-bound HMAC CSRF header on
cookie mutations, and read-only restoration. Mandatory Bearer clients are preserved.
Successful session metadata is no-store; the browser never reads/stores the JWT.
Logout deletes its cookie but cannot revoke a stolen token. XSS can still act as
the user. Same-site HTTPS hosting, exact credentialed CORS and synchronized clocks
are required. No refresh token, localStorage or new persistence infrastructure.

Status: implemented controls, with the Phase 6 independent audit and final regression evidence in [the test report](test-report.md); not a security certification. Production is deployed at owner-confirmed `c06f638`. Final live checks were read-only; bootstrap cleanup remains unverified. See [the runbook](phase-7-production.md). Earlier implementation-stage notes below are historical where superseded by these current controls. See [ADR-004](adr/004-authentication-security.md), [API contract](api-contract.md) and [test cases T01–T09](requirements-traceability.md).

## Trust boundaries and threats

Browser input, JWT contents before verification, path/query parameters, logs and imported documents are untrusted. Client UI hiding a button never establishes permission. API process and PostgreSQL enforce identities, ownership, uniqueness and inventory. Database credentials and signing keys are server-only. Asset URLs and AI exports are potential data-leak paths and need review before publication.

| Threat | P0 control | Planned evidence |
|---|---|---|
| Account/role injection | Forbid unknown fields; customer-only registration; explicit admin provisioning | T03, T09 |
| Forged/expired bearer | Fixed HS256 algorithm; required exp/iat/sub, issuer/audience; signature/expiry/current DB user validation | T05–T07 |
| Other user's booking | Filter by current owner; recheck under lock; 404 for non-owner including admin | T08, T33 |
| Password compromise | Argon2id via maintained library, no plaintext/hash output, generic login error | T01, T04 |
| Injection/malformed payload | Typed strict validation, bounded fields, parameterized queries, escaped literal search | T03, T13, T17, T26 |
| Overbooking/replay | Database locks/constraints/atomicity, pending UI; intentional repeats allowed, unknown-outcome warning | T31–T41, T53 |
| Browser token theft / XSS | HttpOnly/Secure/Lax cookie, Origin/session-bound CSRF, escaped React text, no unsafe HTML and production HTTPS; XSS can still act as the user | UI/security review |
| Credential leakage | Ignored env/secrets, placeholder examples, sanitized errors/logs/AI archives | Repository/evidence audit |

## Authentication details

Generate production signing material outside source control; require at least 32 random bytes of entropy, not a predictable 32-character phrase. Fail startup on missing/default production keys. Keep algorithm allowlist in code, never from token header. Require and type-check subject, issued-at and expiry; reject future issued-at beyond a documented small clock tolerance and expired tokens. Configure issuer/audience consistently across instances. Clock tolerance cannot relax event start-time rules. Role comes from the current DB record, not a client-supplied JWT role. A legitimate role change affects subsequent requests; in-flight requests may retain their already-authorized principal.

Approved password policy: 8..128 Unicode characters, no trimming or forced composition; reject too-long inputs before hashing. Explicitly use Argon2id and benchmark its library-supported parameters on the actual runtime; do not invent a performance/security claim before measurement. Hash verification and optional rehash stay outside event inventory transactions. Use generic invalid-credential responses and consider dummy verification for unknown accounts to reduce timing differences; tests must not rely on exact wall-clock equality. Registration duplicate response discloses that an email exists; accepted assessment UX proposal, document if changed.

Admin setup is an explicit idempotent CLI, never a public registration option. Read initial password from environment/input, do not print it or store it in committed seed files. Do not silently reset an existing admin password when rerunning seeds. Demo data is fictional. No password reset/email verification/payment flow is claimed in P0.

## API, browser and operational controls

All nine event/booking mandatory routes require Bearer or protected browser-cookie authentication. Use explicit response DTOs to prevent hash/email leakage. Normalize Pydantic errors without raw input/context; sanitized error codes/messages only. Disable SQL echo and sensitive request-body/header logs. If request IDs are added, generate/validate them safely and never use user identifiers as metrics labels.

Use exact development/deployed CORS origins; do not combine wildcard origins and credentials. Bearer token in memory is explicitly attached to requests; cookies are not the chosen auth transport. Adding cookie auth requires a CSRF design. Logout clears browser state only; token remains valid until expiry. Public deployment requires HTTPS and reviewed operational settings, plus conscious review of rate-limit/revocation gaps. Security headers and richer request-size/rate controls are tracked as P1 in the baseline; field limits and safe parsing remain P0. Do not claim general abuse resistance before those controls exist.

Container images and dependencies must be pinned/reviewed and run with least privilege practical for the chosen platform. Database ports are not public in production. Test DB cleanup validates a test-only name/marker, and developer data uses a separate volume. Production migration credentials may differ from runtime credentials when deployed; do not add role-management infrastructure merely for Phase 0.

No credentials, identity documents, private contact data or unrelated AI conversations in repository screenshots/exports. `.gitignore` reduces accidental staging but does not remove previously tracked secrets. Review actual tracked files and history before an owner-authorized publication; do not rely on filename patterns alone. Only permitted credential/PII/local-path redactions may alter original AI artifacts; record them transparently.

## Known gaps

Phase 2 implements and tests the authentication controls; observed results are in [the test report](test-report.md). P0 has no immediate JWT revocation, refresh rotation, distributed rate limiting, email verification or password reset. Unknown booking outcomes are not safely auto-retriable without P1 idempotency. Same-day owner-authorized OSV/npm advisory scans reported zero matches; see the Phase 6 report for scope and limits. Production deployment and current operational limitations are recorded in the Phase 7 runbook.

## Phase 2 implementation decisions

The approved model has no disabled-user flag; a missing/deleted UUID subject is rejected. `current_user` returns an explicit DTO after closing its read session; `require_admin` checks its current database role. Future event/booking services must use fresh mutation sessions and wire these dependencies into each route. Those route-specific checks remain future-phase evidence.

JWT issuance uses HS256 only, required canonical UUID subject, integer issued-at/expiry and configured issuer/audience (`EVENTLY_JWT_ISSUER` / `EVENTLY_JWT_AUDIENCE`, defaults `evently-api` / `evently-web`). Validation allows zero clock leeway: expired tokens and any future issued-at are rejected. Instances need synchronized clocks and identical signing/configuration values. `EVENTLY_JWT_SECRET` is required in every environment; obvious weak/placeholder material is rejected, and known test/CI fixture prefixes are rejected in production. Length/diversity checks cannot prove entropy: operators must generate independent random production material.

Argon2id uses the library's RFC 9106 low-memory profile: 65,536 KiB, time cost 3, parallelism 4, 16-byte salt and 32-byte hash. At most two hash/verify operations run concurrently per process (128 MiB profile memory, excluding runtime overhead). This bounds active hash work; it is not request rate limiting or a bound on the request queue. Unknown accounts perform dummy verification; responses remain generic, without a claim of exact timing equality. Login reads close before password verification; registration and provisioning hash before opening write transactions. Hash rehash/rotation is not added speculatively.

The CLI uses environment inputs and a conflict-safe PostgreSQL insert, never updates existing credentials or promotes customers, and reports sanitized failure with exit 1. Registration relies on normalized-email UNIQUE plus role/normalization CHECK constraints, handles only the named duplicate-email constraint as 409, and returns success after commit. SQLAlchemy hides bound parameters; database exceptions have a dedicated sanitized handler to prevent unredacted driver diagnostics escaping to server exception logging. This is not a comprehensive logging/security audit.

Read-only database outages and registration flush failures return sanitized 503 only after their session/transaction has exited. A registration commit failure keeps the sanitized 500 path; no automatic retry or false rollback promise is introduced. The fault-injection test fails before the physical commit, so it verifies error classification/rollback and does not simulate an actual lost commit acknowledgement.

Container measurement (five sequential operations, no test pass/fail timing threshold): hash min/median/max 124.64/144.97/197.45 ms; verification 118.78/121.81/133.93 ms. This local sample is not an abuse-resistance or capacity claim; retune and remeasure on the deployment runtime.
