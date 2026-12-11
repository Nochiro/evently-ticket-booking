# Security design and limitations

Status: proposed P0 controls, not a security certification or completed audit. See [ADR-004](adr/004-authentication-security.md), [API contract](api-contract.md) and [test cases T01–T09](requirements-traceability.md).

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
| Browser token theft / XSS | Memory-only token, escaped React text, no unsafe HTML, HTTPS when deployed | UI/security review |
| Credential leakage | Ignored env/secrets, placeholder examples, sanitized errors/logs/AI archives | Repository/evidence audit |

## Authentication details

Generate production signing material outside source control; require at least 32 random bytes of entropy, not a predictable 32-character phrase. Fail startup on missing/default production keys. Keep algorithm allowlist in code, never from token header. Require and type-check subject, issued-at and expiry; reject future issued-at beyond a documented small clock tolerance and expired tokens. Configure issuer/audience consistently across instances. Clock tolerance cannot relax event start-time rules. Role comes from the current DB record, not a client-supplied JWT role. A legitimate role change affects subsequent requests; in-flight requests may retain their already-authorized principal.

Approved password policy: 8..128 Unicode characters, no trimming or forced composition; reject too-long inputs before hashing. Explicitly use Argon2id and benchmark its library-supported parameters on the actual runtime; do not invent a performance/security claim before measurement. Hash verification and optional rehash stay outside event inventory transactions. Use generic invalid-credential responses and consider dummy verification for unknown accounts to reduce timing differences; tests must not rely on exact wall-clock equality. Registration duplicate response discloses that an email exists; accepted assessment UX proposal, document if changed.

Admin setup is an explicit idempotent CLI, never a public registration option. Read initial password from environment/input, do not print it or store it in committed seed files. Do not silently reset an existing admin password when rerunning seeds. Demo data is fictional. No password reset/email verification/payment flow is claimed in P0.

## API, browser and operational controls

All nine event/booking mandatory routes require bearer auth. Use explicit response DTOs to prevent hash/email leakage. Normalize Pydantic errors without raw input/context; sanitized error codes/messages only. Disable SQL echo and sensitive request-body/header logs. If request IDs are added, generate/validate them safely and never use user identifiers as metrics labels.

Use exact development/deployed CORS origins; do not combine wildcard origins and credentials. Bearer token in memory is explicitly attached to requests; cookies are not the chosen auth transport. Adding cookie auth requires a CSRF design. Logout clears browser state only; token remains valid until expiry. Public deployment requires HTTPS and reviewed operational settings, plus conscious review of rate-limit/revocation gaps. Security headers and richer request-size/rate controls are tracked as P1 in the baseline; field limits and safe parsing remain P0. Do not claim general abuse resistance before those controls exist.

Container images and dependencies must be pinned/reviewed and run with least privilege practical for the chosen platform. Database ports are not public in production. Test DB cleanup validates a test-only name/marker, and developer data uses a separate volume. Production migration credentials may differ from runtime credentials when deployed; do not add role-management infrastructure merely for Phase 0.

No credentials, identity documents, private contact data or unrelated AI conversations in repository screenshots/exports. `.gitignore` reduces accidental staging but does not remove previously tracked secrets. Review actual tracked files and history before an owner-authorized publication; do not rely on filename patterns alone. Only permitted credential/PII/local-path redactions may alter original AI artifacts; record them transparently.

## Known gaps

No implementation has been tested. P0 has no immediate JWT revocation, refresh rotation, distributed rate limiting, email verification or password reset. Unknown booking outcomes are not safely auto-retriable without P1 idempotency. Dependency metadata review is not a vulnerability scan. No cloud/public service was created; deployment safety must be reviewed in that later context.
