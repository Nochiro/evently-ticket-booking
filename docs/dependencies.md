# Dependency baseline and verified Phase 1 versions

Phase 6: no product dependencies changed. Hosted CI is verified for approved
integration `0cef0a2`. On 13 December 2026, owner-authorized OSV queries returned
zero known advisory matches across all 42 locked Python registry packages.
Frontend and browser-tooling npm audits each reported zero vulnerabilities at
every severity, including development dependencies. Only dependency metadata was
sent; no source, credentials or customer data. No upgrades were necessary.
These point-in-time results do not establish absence of all vulnerabilities;
image scanning is not claimed. Historical observations below retain their scope.
See phase-6-report.md for evidence and limitations.

Phase 2 adds the approved candidate pins: PyJWT 2.15.1, argon2-cffi 25.1.0 and email-validator 2.4.0. `uv.lock` also pins their transitive dependencies; container `uv sync --locked` / `uv pip check` pass (40 installed packages). No dependency from the approved stack was replaced. Router remains deferred. Technical references: [fixed-algorithm JWT validation](https://pyjwt.readthedocs.io/en/stable/api.html), [Argon2 profile/measurement guidance](https://argon2-cffi.readthedocs.io/en/stable/parameters.html), and [pytest-cov subprocess collection](https://pytest-cov.readthedocs.io/en/latest/subprocess-support.html). Coverage enables the supported subprocess patch to measure the real CLI tests; no application lines are excluded.

Original research date: 11 December 2026. The candidate tables below are historical; installed Phase 1 versions/lockfiles take precedence. Package versions below were read from publisher metadata at PyPI/npm; no packages were installed and this is **not a resolved or tested lockfile**. Use this as a compatible candidate set for Phase 1. Recheck yanked releases, security advisories, Python wheels, engine ranges and transitive peers during lock generation. Do not accept dependency warnings with force/legacy-peer-deps.

## Runtime

| Component | Candidate | Evidence / rationale |
|---|---|---|
| Python | 3.14.11 | [Official releases](https://www.python.org/downloads/) list this bugfix release; choose supported 3.14 over newly introduced 3.15 to reduce wheel risk. Host Python not found |
| Node.js | 24.24.0 LTS | [Official release index](https://nodejs.org/dist/index.json), 7 Dec 2026, npm 11.21.3. Use isolated/container runtime; do not modify host Node 22.17.1 automatically |
| PostgreSQL | 17.12 | [Version policy](https://www.postgresql.org/support/versioning/) lists supported 17 line through Nov 2029; sufficient transactions/locking. Pin available image digest in Phase 1 |
| Docker / Compose | Installed 29.8.1 / 5.5.1 | Final review reaches Linux Engine 29.8.1/Desktop 4.93.0; disk space is limited. Modern `docker compose` command, Compose Specification (no obsolete version key) |
| uv | 0.13.14 | [PyPI](https://pypi.org/project/uv/0.13.14/); proposed isolated resolver/lock tool, not yet installed |

## Python candidates

Each linked publisher record was queried for version and Python constraints. All listed direct runtime packages permit Python 3.14 according to their metadata; that is not proof that every platform wheel or behavior works.

| Package | Pin candidate | Compatibility note |
|---|---|---|
| [fastapi](https://pypi.org/project/fastapi/0.167.0/) | 0.167.0 | Python >=3.11; requires Pydantic >=2.9 and Starlette >=1.6 |
| [SQLAlchemy](https://pypi.org/project/SQLAlchemy/2.1.10/) | 2.1.10 | Python >=3.11; 2-style ORM/session APIs |
| [alembic](https://pypi.org/project/alembic/1.20.1/) | 1.20.1 | SQLAlchemy >=2; Python >=3.10 |
| [pydantic](https://pypi.org/project/pydantic/2.14.4/) | 2.14.4 | Pins matching pydantic-core; strict boundary schemas |
| [pydantic-settings](https://pypi.org/project/pydantic-settings/2.16.4/) | 2.16.4 | Environment settings validation; Pydantic >=2.7 |
| [psycopg](https://pypi.org/project/psycopg/3.3.10/) | 3.3.10 with binary extra | Sync PostgreSQL driver; confirm binary wheel, otherwise review build prerequisites |
| [PyJWT](https://pypi.org/project/PyJWT/2.15.1/) | 2.15.1 | Fixed-algorithm token validation; no similarly named `jwt` package |
| [argon2-cffi](https://pypi.org/project/argon2-cffi/25.1.0/) | 25.1.0 | Explicit Argon2id; benchmark memory/CPU |
| [uvicorn](https://pypi.org/project/uvicorn/0.56.0/) | 0.56.0 | Python >=3.11; minimal install, add extras only if justified |
| [email-validator](https://pypi.org/project/email-validator/2.4.0/) | 2.4.0 | Needed by Pydantic EmailStr; normalization remains our explicit policy |
| [pytest](https://pypi.org/project/pytest/9.2.0/) / [pytest-cov](https://pypi.org/project/pytest-cov/7.1.0/) | 9.2.0 / 7.1.0 | Actual branch/line coverage later; verify plugin compatibility |
| [httpx](https://pypi.org/project/httpx/0.28.1/) | 0.28.1 candidate | Current 0.29.0 exceeds Starlette 1.10.0 full-extra constraint `<0.29`; use 0.28 line and verify TestClient in Phase 1 |
| [ruff](https://pypi.org/project/ruff/0.17.7/) | 0.17.7 | One formatter/linter, shared local/CI configuration |

Starlette 1.10.0 metadata was also checked: Python >=3.11; full extra includes HTTPX >=0.27,<0.29 and httpx2 >=2. Avoid broad FastAPI `standard` extras merely for convenience; lock only necessary dependencies, validate the actual test-client transport, and record whether httpx2 is required. Do not independently force a transitive Starlette pin against FastAPI compatibility. Resolve versions, perform an import/TestClient smoke check, then test real DB wiring before calling this set verified.

## Frontend candidates

Metadata source for each package: npm registry `https://registry.npmjs.org/<package>/latest`; exact package records will be captured by package-lock in Phase 1. [Vite's guide](https://vite.dev/guide/) documents the runtime requirement; [Tailwind's Vite integration](https://tailwindcss.com/docs/installation/using-vite) is the current 4.x setup, not an older 3.x configuration recipe.

| Package | Pin candidate | Fit / compatibility |
|---|---|---|
| react / react-dom | 19.3.1 / 19.3.1 | Keep matched; DOM peers require React ^19.3.1 |
| typescript | **6.0.3** | Verified stable 6.0 release; current 7.0.2 exceeds typescript-eslint supported `<6.1.0` |
| vite / @vitejs/plugin-react | 8.4.2 / 6.3.1 | Plugin peers include Vite ^8; Node >=22.12 supported |
| tailwindcss / @tailwindcss/vite | 4.3.5 / 4.3.5 | Matched CSS/plugin release; Vite 8 permitted |
| vitest | 5.1.2 | Vite 8 and Node 24 supported; matching coverage plugin only if added |
| @testing-library/react | 16.3.3 | React 19 supported; requires DOM library 10.x |
| @testing-library/dom | 10.4.2 | Explicit peer dependency |
| @testing-library/user-event | 14.6.15 | DOM peer compatible |
| @testing-library/jest-dom | 8.0.0 | Vitest >=5,<6 and DOM >=10,<11 |
| jsdom | 31.2.0 | Node ^22.22.2 or ^24.15.0; **installed Node 22.17.1 fails this requirement** |
| eslint / typescript-eslint | 10.16.0 / 8.75.0 | ESLint 10 permitted; TS must stay below 6.1 |
| react-router | 8.5.4 | Node >=22.22.0, React >=19.2.7; use proposed Node 24 runtime |

Choose matching @types/react/@types/react-dom 19.x, @types/node 24.x, compatible ESLint React hooks/refresh plugins and any browser runner during Phase 1/5 resolution; exact versions have not been researched yet. Vite React plugin lists compiler-related peers; inspect optional-peer metadata before enabling any React compiler. Compiler adoption is not a Phase 0 decision. No browser automation dependency has been installed.

## Acceptance before adoption

Phase 1 browser-check tooling: propose a separate, locally locked Playwright 1.66.0 runner using the already-installed Windows Edge browser. This verifies rendered foundation widths/keyboard/proxy without adding a product dependency or downloading another browser/container image. Trade-off: installed Edge version is observed rather than pinned; CI will initially run container checks only. This is within the authorized browser verification scope; no external skill/application code is imported.

Lock the chosen complete set in an isolated environment. Require successful clean install, `pip check` or equivalent resolver validation, npm peer validation, minimal FastAPI/HTTPX interaction, SQLAlchemy/Psycopg connection to PostgreSQL, TypeScript compile, Vitest DOM render and Vite production build. Review advisories and lockfile licenses. If any check fails, document the version change and reason rather than claiming compatibility from version strings alone. Docker image tags/digests and GitHub Actions commit SHAs remain deliberately unresolved until this gate.

## Verified Phase 1 installation

| Layer | Actual versions |
|---|---|
| Runtimes | Python 3.14.11; Node 24.24.0 / npm 11.21.3; PostgreSQL 17.12; uv 0.13.14 (container only) |
| Backend | FastAPI 0.167.0; SQLAlchemy 2.1.10; Alembic 1.20.1; Pydantic 2.14.4; pydantic-settings 2.16.4; Psycopg/binary 3.3.10; Uvicorn 0.56.0 |
| Backend tests/lint | Pytest 9.2.0; pytest-cov 7.1.0; HTTPX 0.28.1; Ruff 0.17.7 |
| Frontend | React/react-dom 19.3.1; TypeScript 6.0.3; Vite 8.4.2; React plugin 6.3.1; Tailwind/plugin 4.3.5 |
| Frontend tests/lint | Vitest 5.1.2; RTL 16.3.3; DOM 10.4.2; user-event 14.6.15; jest-dom 8.0.0; jsdom 31.2.0; ESLint 10.16.0; typescript-eslint 8.75.0 |
| Types/lint plugins | @types/react 19.3.3; @types/react-dom 19.3.0; @types/node 24.19.5; @eslint/js 10.0.1; react-hooks 7.1.1; react-refresh 0.5.8 |
| Separate browser runner | Playwright 1.66.0; host Node 22.17.1/npm 10.9.2; installed Edge 159.0.4402.55 |

`backend/uv.lock`, `frontend/package-lock.json` and `tools/browser/package-lock.json` lock transitive dependencies. Backend installed 33 packages; frontend installed 234/audited 241 including optional-platform records. `uv pip check` passes; npm reports zero advisories for frontend/browser tooling. No force/legacy-peer-deps used. Auth/router packages in the research tables are deliberately deferred.

Verified immutable image references (also in Dockerfiles/Compose):

- Python `3.14.11-slim-bookworm@sha256:b295aff0442bf828c71e01c8e6f4eab2076635fd84acc31099132efda6baffb7`
- Node `24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8`
- PostgreSQL `17.12-bookworm@sha256:1eff563f6c868b9b433566e9f3cf6e5c79fbd3b95bf70ec7277d376cdbfc50d7`

FastAPI/Starlette 1.10.0 works with HTTPX 0.28.1, but TestClient emits a deprecation warning recommending httpx2. Retain the approved HTTPX foundation; warnings are not suppressed. Alembic's path-separator warning was fixed explicitly. No comprehensive Python CVE/image scan is claimed. [Official Vite guidance](https://vite.dev/guide/) and [existing Edge support](https://playwright.dev/docs/browsers) informed tool selection. CI pins official checkout v6.0.2 at `de0fac2e4500dabe0009e67214ff5f5447ce83dd` (tag/node24 action metadata verified); v6.0.3 raw metadata returned 404 and was not selected. Hosted CI remains unexecuted.
