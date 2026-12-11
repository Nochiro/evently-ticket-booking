# Evently — Event Ticket Booking System

An original Incubyte TDD assessment project, planned as a FastAPI/PostgreSQL API and React/TypeScript/Tailwind application.

**Current status: Phase 0 foundation documents only.** No backend, frontend, database migrations, Compose configuration, CI workflow, application tests or deployment exists yet. No first commit has been made. This is a planning baseline for owner review, not a claim of a working product.

The supplied submission deadline is **13 December 2026 at 22:00 IST**. Final Phase 0 review read the complete supplied assessment (4 pages) and FAQ (2 pages) in private `docs/reference/`. Core requirements and all eleven routes are verified. The FAQ states 13 December, 10 PM; year/timezone come from the owner. Engineering policies beyond those requirements remain proposals.

## Start here

- [Master specification](PROJECT_SPEC.md) — approved by the current request; retained unchanged despite its older proposed-status header.
- [Phase 0 report](docs/phase-0-report.md) — results, limitations, Git state and review gate.
- [Decisions requiring review](docs/assumptions.md) and [implementation phases](docs/implementation-plan.md).
- [Architecture/schema](docs/architecture.md), [ADRs](docs/adr/README.md), [API contract](docs/api-contract.md), [requirements/test matrix](docs/requirements-traceability.md).
- [Design contract](DESIGN.md), [testing strategy](docs/testing-strategy.md), [security](docs/security.md), [scaling strategy](docs/scaling-strategy.md).
- [Environment inspection](docs/environment.md), [dependency candidates](docs/dependencies.md), [persistent agent instructions](AGENTS.md).

## Intended behavior

Authenticated users discover upcoming events, filter by name/venue/category/date/price, book a positive whole quantity, see their own bookings and cancel before start. Administrators create/update/delete events and add seats. PostgreSQL transactions prevent overbooking, preserve booked prices and restore cancelled inventory once. All eleven required routes are specified; none is implemented yet. No payments/refunds, email notifications or seat maps are claimed.

## Setup and verification status

Phase 1 will add reproducible Compose services, locked dependencies, Alembic migrations and a real PostgreSQL test environment. There is currently no startup/test command to run an application. Do not run scaffolding commands from a template or expect npm install/pytest to work in this documentation-only repository.

Observed host: native Windows, Node 22.17.1/npm 10.9.2; Docker 29.8.1/Compose 5.5.1. The Linux engine is now reachable; Python and psql remain absent from PATH. Docker can host both without global installations, but the final review found only about 0.36 GB free on C:, so capacity needs attention before image builds. Proposed container runtime: Python 3.14.11, Node 24.24.0, PostgreSQL 17.12, subject to Phase 1 lock/install/image verification. No global tools were installed and no containers were started by this review.

Future setup section must include tested clean-checkout commands for backend/frontend/database, environment placeholders, migration/seed/admin provisioning, ports, lint/types/tests/build, and safe test-data cleanup. Screenshots, demo instructions, API/OpenAPI examples and actual test/coverage report will be added only when produced from the working application. Live deployment is optional P1 and not implemented.

## Engineering workflow

Each behavior starts with a requirement-linked failing test executed for the intended reason, then a RED commit, minimal implementation/GREEN commit, and actual refactor if beneficial. No manufactured TDD history. Database behavior uses real PostgreSQL, independent connections for races and rollback assertions. Final branch must pass required checks. P0 precedes optional enhancements. No copied assessment/application code or history imports.

## My AI Usage

**Tools actually used in this phase:** Codex inspected the supplied request/specification and local environment, researched official documentation and package metadata, designed the architecture/API/test plan and authored the Phase 0 documents including this README and DESIGN.md. Codex also performed document consistency checks. The built-in OpenAI Docs skill was used to investigate session preservation; the two external design repositories were read as advisory documentation only, not installed or executed. No subagents or external design skill installations were used.

**Earlier planning:** The owner explicitly confirmed ChatGPT planning contribution in the Phase 1 request. Original ChatGPT exports remain outstanding; contribution confirmation is not a complete history.

**Human contribution and decisions:** the owner supplied the specification, required stack, phase boundaries, visual direction and review/commit constraints. New business policies and detailed dependency choices are proposals awaiting owner review; no claim is made that the owner has reviewed, tested or manually written these generated documents. The owner should be able to explain the transaction invariant, lock order, JWT trade-offs and contract before implementing further phases.

**Benefits and limitations:** AI helped organize requirements, verify the supplied sources, find environment/dependency conflicts and surface underspecified behavior. Review found and corrected an omitted explicit per-event Book control and an overly permissive AI-history fallback. AI cannot guarantee dependency compatibility without installation, prove database correctness without tests, predict hidden tests or replace the owner's understanding. No application tests/coverage/performance were produced in Phase 0. Registry metadata compatibility is only a candidate baseline.

**History and attribution:** [prompts/README.md](prompts/README.md) gives the exact native-JSONL archival procedure; [session inventory](prompts/session-inventory.md) tracks missing artifacts. This session's original saved log is verified, but post-final capture/submission review and earlier planning exports remain outstanding. A saved prompt or specification is not a full AI history. Preserve originals without summarizing/converting, subject only to the permitted credential/PII/local-path redactions. Every AI-assisted commit needs truthful co-author trailers with the required two empty lines; only Codex is confirmed for current document generation. No first commit, remote or publication exists yet.

## Review and submission

Review the assumptions/API/ADRs, confirm original assessment requirements and earlier AI provenance, complete conversation archives, then authorize the first foundation commit and Phase 1 separately or together. Public GitHub/bundle choice and any deployment remain the owner's decisions. Do not publish assessment PDFs, secrets or unrelated conversations. The final submission must contain actual setup/screenshots/test evidence and complete AI records; current planning documents alone do not satisfy it.
