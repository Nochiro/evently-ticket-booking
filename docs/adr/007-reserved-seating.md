# ADR-007: Optional numbered seating on the existing transaction

13 December 2026. Owner-requested Phase 5B enhancement H01; not an assessment requirement. Confined to `feature/reserved-seating`; approved Phase 5 main remains the fallback.

General admission remains the default with unchanged `tickets`/`seats` bodies and limits. New events may choose `seating_mode: reserved` and `seating_layout: {rows, columns}`; initial `available_seats` must equal rows × columns. Rows use A…Z, AA… labels; columns start at 1. Mode/column count are immutable after creation to preserve historical identity. Existing metadata/schedule/history rules remain.

Reserved maps are bounded to 2,000 seats (initial rows 1–50, columns 1–40). This explicit resource/UI bound applies only to the enhancement, not general-admission quantity limits. Add-seats appends positions with the original column width, permitting a partial last row; exceeding 2,000 returns SEATING_LIMIT. No seat removal/capacity decrease.

Booking optionally accepts `seat_ids`. Omission on reserved events deterministically assigns the first available positions in row order, without an adjacency promise. Explicit IDs must be unique, belong to this event and match tickets; on general admission they fail 422. Null/empty/malformed selections fail validation. Taken selections return 409 SEATS_UNAVAILABLE, identifying only safe generated labels. Authenticated GET /api/events/{id}/seats exposes public seat availability, never owners. Booking responses add immutable seat IDs/labels; old/general-admission history returns seats: [].

Reuse event-first serialization and the existing single booking/cancellation transaction. A partial unique index allows one active association per seat. Composite FKs tie seat and booking to the same event. Cancellation locks event then booking and deactivates only its own associations, retaining history. Seat/counter changes commit or roll back together. Cross-table count/status accounting remains a protocol invariant with independent SQL assertions, not a claimed SQL CHECK.

Browser selection is not a reservation. Refresh on open, focus and conflicts; no polling/holds/queues/payments/WebSockets. Unknown outcomes link to My Bookings and are never replayed. Event-level serialization bounds throughput but preserves proven ordering. Persistent associations preserve cancellation history. A bounded keyboard-accessible grid avoids new dependencies and arbitrary venue-layout/pricing machinery. No merge/push/deploy without owner review.
