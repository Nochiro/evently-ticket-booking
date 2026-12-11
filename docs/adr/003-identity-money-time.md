# ADR-003: Exact money, UTC, UUIDs and retained booking history

Status: accepted by owner on 11 December 2026. Requirements: R05, R07, R08. Date: 11 December 2026.

**Problem.** Totals must survive price changes, time boundaries must be reproducible, and deletion must not erase booking evidence.

**Decision and fit.** UUID IDs throughout; normalized unique email/code; aware UTC timestamps; INR NUMERIC(10,2) unit price and NUMERIC(20,2) total, Python Decimal and fixed decimal strings over HTTP. Store unit price and total at booking; retain cancelled records; RESTRICT user/event deletion. Freeze event schedule edits while confirmed bookings exist. Event descriptive metadata remains current rather than fully snapshotted.

**Alternatives.** Integer identities are smaller but sequential; both are valid. Integer paise also avoids rounding but requires careful unit conversion; Decimal maps directly to PostgreSQL NUMERIC. Float money is unsuitable for exact equality. Soft-deleting everything adds visibility policies; full event versioning preserves all historical descriptions but is unnecessary scope now. Local naive datetimes are ambiguous.

**Advantages.** Exact auditable totals, clear boundary tests, no orphaned history, consistent references. UUIDs reduce easy enumeration but are never authorization.

**Costs and mitigations.** UUID indexes are larger; keep indexes focused. JSON clients cannot safely calculate extreme totals with Number; render exact strings and use integer paise/BigInt for previews, with server total authoritative. Timezone conversion needs explicit UI labels. Event metadata may change on old receipts; document that only price/quantity/status are historical snapshots. Two decimal places and INR are product assumptions, not universal currency rules.

**Reconsider when.** Multi-currency pricing, legal receipt retention, rescheduling notifications or substantially larger datasets create a concrete need. Define migration/backfill and compatibility before changing serialized money or history semantics.
