# ADR-008: Browser JWT cookie with explicit CSRF protection

13 December 2026. Owner-approved Phase 6 usability improvement H03; R02–R04,
R08–R11; T91–T96. Supersedes ADR-004/A16 only for browser token transport.

Phase 7: [ADR-009](009-single-origin-production.md) implements same-origin hosting
within FastAPI behind Render TLS, preserving this authentication/CSRF design.

The original memory-only JWT reduced persistent JavaScript-readable credential
exposure and avoided ambient-cookie CSRF. The owner found that every browser
refresh also discarded login. This was expected behavior, but poor booking UX.

Use the existing fixed-expiry 30-minute JWT in an HttpOnly, host-only, Path=/,
SameSite=Lax cookie. Production always uses Secure and the `__Host-` prefix;
HTTP localhost development uses an unprefixed, non-Secure cookie. Do not add
localStorage, refresh tokens, sliding expiry, session tables or inventory changes.

Add POST/GET/DELETE `/api/auth/session`: browser login, read-only restoration,
and cookie deletion. POST accepts the existing login schema but returns user,
absolute expiry and a session-bound CSRF value, never the JWT. GET verifies
expiry and reads the current DB user/role, returning the same metadata with
Cache-Control: no-store. Restoration never renews the cookie or token. The
mandatory `/api/auth/login` response and Bearer clients stay unchanged.

Every browser session POST requires an exact configured trusted Origin and JSON.
Every cookie-authenticated unsafe request (including logout) additionally requires
`X-CSRF-Token`, derived with a domain-separated HMAC over the exact JWT and
compared in constant time. The value is returned only as JSON to the trusted
frontend, held in memory, and reacquired on reload. SameSite is defense in depth,
not the sole defense. Reject absent/null/untrusted Origin; do not infer trust
from Host or forwarded headers. Credentialed CORS uses the existing exact origin
allowlist and allows the CSRF header. A present Authorization header takes
precedence and must validate: malformed headers cannot fall back to cookies.
Bearer-only requests do not need CSRF. Browser session endpoints use cookies.

Startup waits for the safe GET before routing/rendering protected content.
An expired session prompts sign-in. Transient restoration failures offer an
explicit safe read retry. Neither restoration nor 401 handling replays mutations.
Logout waits for cookie deletion before reporting success; a failed deletion
must remain visible and retryable. Stale reads must not restore a signed-out user.
If a deletion acknowledgement was lost after the browser applied Set-Cookie,
a deliberate trusted-Origin logout retry with no cookie safely returns 204.
Any present cookie still requires its matching CSRF header, even when expired.

Cookies reduce token theft by script but XSS can still act as the user and read
CSRF metadata. Logout deletes this browser's credential, without revoking a
copied JWT; expiry and current-role lookup retain the original limitations.
Separate browser contexts have independent cookies; tabs in one context share
the session. Use the frontend's same-origin `/api` proxy locally and an HTTPS
reverse proxy in production (or explicitly allowlisted same-site HTTPS hosts).
Cross-site frontend/API deployment is intentionally unsupported by Lax cookies.
The production environment setting is required; TLS terminates at a trusted
proxy. No database migration or dependency change is necessary.

References: [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
and [MDN Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).
This is a project design, not a new official assessment requirement.

Planned acceptance: T91 cookie lifecycle/expiry/isolation; T92 CSRF/login CSRF
and Bearer precedence; T93 current role/ownership and cookie booking accounting;
T94 production/local flags and credentialed CORS; T95 startup/protected routing,
expiry/logout/race/error behavior without mutation replay; T96 real-browser
refresh, independent contexts, HttpOnly, logout, CSRF and unsafe-response-loss.
