# Architecture decision records

Phase 6: [008](008-browser-session-persistence.md) records owner-approved browser
JWT cookies, fixed expiry, restoration/logout, explicit CSRF and Bearer compatibility.

All records dated 11 December 2026. Status: accepted by the owner on 11 December 2026 for Phase 1, subject to the explicit amendments in assumptions.md. Runtime/package compatibility still requires actual verification.

| ADR | Decision |
|---|---|
| [001](001-modular-monolith.md) | Modular monolith, sync FastAPI/SQLAlchemy and focused persistence |
| [002](002-postgresql-transactions.md) | PostgreSQL event-row locking, atomic booking/cancellation |
| [003](003-identity-money-time.md) | UUID identity, exact money, UTC time and preserved history |
| [004](004-authentication-security.md) | JWT, Argon2id, current-role lookup and memory-only token |
| [005](005-frontend.md) | React/TypeScript/Vite/Tailwind with original editorial design |
| [006](006-reproducible-delivery.md) | Containers, locked dependencies, real DB tests and CI |
| [007](007-reserved-seating.md) | Owner-requested optional numbered seats; compatible booking, bounded layout and retained history (feature branch only) |
| [008](008-browser-session-persistence.md) | Owner-approved fixed-expiry browser cookie, CSRF, safe restoration and Bearer compatibility |
| [009](009-single-origin-production.md) | Phase 7 single-origin production image, migration/startup and explicit initial setup |

Each decision states its problem, fit, alternatives, costs, mitigations and reconsideration trigger. Superseding decisions must link both directions and update API/test traceability; do not overwrite historical rationale to imply earlier knowledge.
