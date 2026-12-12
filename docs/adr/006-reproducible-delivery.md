# ADR-006: Container-first environment and locked dependency set

Status: accepted by owner on 11 December 2026. Requirements: R01, R11, R14; CI baseline. Date: 11 December 2026.

**Problem.** This native Windows host lacks Python on PATH and installed Node is below some current package requirements. Docker was stopped during initial inspection; final review now reaches the Linux engine, but reports only about 0.36 GB free on C:. Tests must reproduce PostgreSQL behavior and clean-checkout setup.

**Decision and fit.** Phase 1 will use reviewed Python 3.14 and Node 24 container images, PostgreSQL 17.12 and Compose. Pin exact patch tags/digests after availability verification. Propose uv for Python resolution/`uv.lock`, and npm with `package-lock.json`/`npm ci` for the frontend. Install uv only within the isolated toolchain when Phase 1 is authorized; no global tool changes. Use real PostgreSQL for API, migrations, rollback and races; CI matches the DB major. See [dependency matrix](../dependencies.md).

**Alternatives.** Native venv plus pip-tools and native Node is viable and smaller than containers for frequent edits, but requires owner-managed runtimes. Plain unpinned pip/npm creates drift. SQLite simplifies setup but cannot validate the required DB semantics and is disallowed. Testcontainers would add another harness atop an already required Compose environment; defer it. A newer PostgreSQL major is valid but brings no needed feature here.

**Advantages.** One documented environment, committed resolution, explicit migrations, persistent development data and isolated tests. CI makes missing checks visible.

**Costs and mitigations.** Images consume disk/memory; host had about 4.14 GB free at initial check, so resource capacity is a Phase 1 preflight item. Windows bind mounts can slow file watching. Keep dependency directories in container volumes; never share host node_modules with Linux. If switching to WSL later, prefer Linux workspace storage rather than `/mnt/c` for heavy install/watch work; do not move the workspace automatically. uv is another tool; pin it and document standard Python semantics so the owner can explain it.

**Reconsider when.** Docker cannot run within available resources, or a dependency cannot resolve/build on chosen runtimes. Owner may approve isolated native tooling while retaining real PostgreSQL and CI. Update this ADR and verify the whole compatibility set rather than suppressing peer-dependency errors.

Phase 1 evidence: relocated storage/engine verified; approved images pinned by digest and dependencies locked/installed. Historical host/disk concerns are resolved for this phase. Separate dev/test PostgreSQL and non-root app images run. Browser checks use a separate locked Playwright runner with existing Edge, avoiding another browser image/download. See ../test-report.md for results/limits.
