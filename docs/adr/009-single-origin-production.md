# ADR-009: Single-origin Render assessment deployment

13 December 2026. Owner-approved Phase 7; R01/R02/R09/R11/R14/R15. Features frozen.

Dedicated root multi-stage Dockerfile: locked Node build, locked Python production
dependencies, compiled React served by FastAPI, one non-root Uvicorn process and
existing private managed PostgreSQL. Preserve local Compose. Render terminates
HTTPS. Ignore forwarded headers: security uses explicit production settings and
exact configured Origin, never inferred proxy headers. Disable slash redirects
to avoid generating HTTP redirects behind TLS termination.

Only known client routes fall back to HTML. Missing API, health, documentation and
static paths keep errors. HTML is no-cache; fingerprinted Vite assets immutable.
Basic response security headers and an SPA content security policy accompany serving.
No Nginx or second frontend service; API and assets share instance limits.

Free Render has no shell, one-off jobs or pre-deploy hooks. Before binding PORT,
validate settings, migrate, then perform explicitly enabled initial setup.
Failures stop startup with a sanitized phase-specific error. The existing seed's
default local guard remains. Production initialization requires an exact database
name acknowledgement and explicit flags; reuse existing services and retained
seed completion records. New production dates are 60 days later than local dates;
existing dates/activity never change. Admin provisioning never promotes customers
or resets existing passwords. Remove initialization variables after successful
initial deployment; strip temporary credentials from the server environment.

This refines ADR-008's suggested production hosting, not its cookie/CSRF design.
No authentication contract or inventory algorithm changes. Cold starts, database
expiry/no managed backups and limited abuse resistance make this an assessment
demonstration, not an SLA. Reconsider hosting before real customer use.

Planned genuine TDD: T97 SPA/static/API boundaries and caching; T98 migration,
failure and repeated startup against real PostgreSQL; T99 explicit production
seed guard, future dates and retained activity; T100 actual non-root image and
local HTTPS browser/API journeys. T91-T96 retain cookie/CSRF/Bearer coverage.
Official references and actual results belong in the Phase 7 runbook.
