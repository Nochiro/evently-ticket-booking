# ADR-005: Original React application with a documented design system

Status: accepted by owner on 11 December 2026. Requirements: R09–R10. Date: 11 December 2026.

**Problem.** Every assessment operation needs a usable responsive interface that expresses trustworthy booking state and has its own identity.

**Decision and fit.** React, strict TypeScript, Vite and Tailwind are the required stack. A small router, typed fetch client and feature-local state suffice initially. Auth context holds principal/token; API responses own inventory truth. DESIGN.md defines Evently's paper/ink/coral editorial language, date columns and ticket receipts. Test interactions with Vitest/React Testing Library and a real browser smoke path.

**Alternatives.** A full-stack SSR framework is unnecessary for an authenticated assessment SPA. A dashboard template or copied component application would weaken originality and add irrelevant functionality. Global stores/query libraries can help at scale but add abstractions before state-sharing needs are known. Pure CSS could work but Tailwind is mandatory; use semantic design tokens rather than ad hoc utility colors.

**Advantages.** Clear types, fast local feedback, consistent visual rules and direct workflow tests. Components share tokens but page compositions remain distinct.

**Costs and mitigations.** Utility markup can become dense; extract real repeated components only. Native dialog/focus behavior needs testing. Fetch cancellation and stale responses require explicit handling. Disable duplicate actions, do not optimistically confirm bookings and explain uncertain network outcomes. TypeScript does not validate server data at runtime; test the API contract and handle malformed responses safely.

**Reconsider when.** Repeated remote-state bugs justify a query cache, multiple consumers need a store, or public SEO becomes a real requirement. Keep the mandatory API and ownership checks independent of UI architecture.
