# ADR-004: Short-lived JWT and Argon2id

Phase 6: [ADR-008](008-browser-session-persistence.md) supersedes the memory-only
browser transport after owner-observed refresh logout. Original rationale follows.

Status: accepted by owner on 11 December 2026. Requirements: R02–R04, R08, R13. Date: 11 December 2026.

**Problem.** Authenticate the SPA, protect admin actions, and prevent a client from choosing roles or booking ownership.

**Decision and fit.** Argon2id via argon2-cffi; explicit settings tuned on target runtime. PyJWT with a fixed HS256 allowlist, 30-minute expiration, required subject/issued-at/expiry and configured issuer/audience. Secret comes from environment; require strong random production material. Resolve subject and current role in DB on each request. Registration always creates customer. Admin CLI reads environment input and never logs the password. Browser stores access token only in memory; logout clears it.

**Alternatives.** Server sessions simplify revocation but change the mandatory JWT approach and require session storage. Secure HttpOnly cookies reduce JavaScript token access but require CSRF and cookie lifecycle design. Browser localStorage persists login but extends token exposure to injected scripts. Refresh-token rotation adds storage/reuse policy beyond P0. bcrypt is familiar; Argon2id is the mandated memory-hard choice. Asymmetric JWT keys support separate signers/verifiers but add unnecessary key management for one service.

**Advantages.** Small explicit auth surface, portable stateless tokens and no hardcoded admin credential. Current-role lookup makes subsequent authorization reflect DB role changes.

**Costs and mitigations.** Reload requires login; stolen tokens can remain valid until expiry and logout does not revoke them. XSS can still act as the user or read memory. Use semantic escaped React rendering, no unsafe HTML, HTTPS, limited token lifetime, strict CORS, sanitized logs, input limits and no credential dumps. Password hashing consumes CPU/memory; benchmark parameters and bound workers. Rate limiting and immediate revocation remain P1 limitations, especially before any public deployment.

**Reconsider when.** Persistent sessions, immediate revocation, external clients or public abuse risk make additional mechanisms necessary. Any adoption needs a new ADR and CSRF/refresh/revocation tests, not silent storage changes.
