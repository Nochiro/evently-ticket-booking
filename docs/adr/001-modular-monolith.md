# ADR-001: Modular monolith with synchronous persistence

Status: accepted by owner on 11 December 2026. Requirements: R01, R04, R06–R08, R11. Date: 11 December 2026.

**Problem.** Booking changes event inventory and creates history atomically; one developer must explain and maintain the complete flow under a short deadline.

**Decision and fit.** Use the mandatory FastAPI/Pydantic, SQLAlchemy and Alembic stack, organized into auth/users, events and bookings modules in one API deployment and PostgreSQL database. Synchronous routes and Psycopg sessions keep one ordinary transaction per use case. Routes handle HTTP; services enforce invariants; focused query functions handle storage. Shared clock/config/error types are sufficient abstractions initially. No generic repository interface.

**Alternatives.** Django supplies more built-in auth/admin but changes the approved stack. Raw SQL gives precise control but expands mapping and migration work. Async SQLAlchemy may improve I/O concurrency but adds session/task concerns without demonstrated need. Microservices split ownership but make atomic inventory/history operations distributed.

**Advantages.** Small operational footprint, local transactions, readable tests and simple deployment. Stateless API processes can later share the DB.

**Costs.** Modules share deployment and database; synchronous workers consume threads while waiting for DB locks. ORM identity maps/autobegin can obscure boundaries.

**Mitigations.** Explicit service transaction, short read sessions for principal lookup, fresh mutation sessions, bounded pools/timeouts, no lazy serialization and no network I/O while holding locks. Review module imports instead of erecting generic interfaces. [SQLAlchemy session documentation](https://docs.sqlalchemy.org/en/20/orm/session_basics.html) explains begin/commit/rollback and per-thread session ownership; use the chosen 2.1 release documentation when implementing.

**Reconsider when.** Profiling shows blocking workers dominate latency after SQL/pool tuning, or separate teams/features need independent releases. Changing concurrency style requires equivalent race/rollback tests; splitting services requires a new consistency design.
