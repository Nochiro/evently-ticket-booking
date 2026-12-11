# ADR-002: Event-row locking for inventory correctness

Status: accepted by owner on 11 December 2026. Requirements: R06–R08, database/concurrency P0 commitments. Date: 11 December 2026.

**Problem.** Last-seat requests, cancellations and administrator mutations must preserve inventory across independent processes. A Python lock cannot protect another API instance.

**Decision.** Use PostgreSQL READ COMMITTED and `SELECT ... FOR UPDATE` on the event row for every mutation affecting an event. Event ID is immutable. Lock order is event first, booking second; if a future use case touches multiple events/bookings, acquire each group in sorted UUID order. Do not acquire the booking lock first during cancellation.

## Transaction algorithms

**Book:** authenticate outside the mutation transaction; open fresh session/transaction; lock the event; load fresh values under the lock; read decision time; verify strictly future and sufficient seats; decrement availability; insert confirmed booking with current price snapshot, exact total and booking time; flush; commit; only then return 201. Any insert/flush/commit failure rolls back all writes.

**Cancel:** perform an owner-filtered, unlocked lookup to learn immutable event_id (missing/non-owned -> 404); begin the mutation transaction in a fresh session; lock event; lock the booking and recheck user/event/status; obtain decision time; require confirmed and future; mark cancelled, set cancelled_at and restore exactly its tickets; commit together. Another cancellation waits, then sees cancelled and returns 409. The initial lookup confers no authority; locked revalidation is mandatory. Booking reassignment is not supported.

**Admin:** update, add-seats and delete lock the event first. PUT validates unique code and schedule policy against fresh booking state, and never modifies seats. Add-seats checks capacity overflow then increments capacity and availability. Delete checks for *any* booking history under lock; FKs RESTRICT are the final guard. Concurrent booking either commits first (delete conflicts) or sees deletion (404). Price update vs booking is ordered by the event lock; each successful booking snapshots whichever committed price it observes. Metadata updates are serialized last-writer-wins; optimistic edit versioning is not in P0 and must be added explicitly if needed.

**Time:** production clock adapter reads PostgreSQL `clock_timestamp()` *after* acquiring required locks. Do not use transaction-start `now()` for booking eligibility because a request may wait past start. Tests replace the clock interface with a fixed aware UTC value. Time checks occur at the operation's decision point; a valid operation may commit shortly after the start instant. Catalogue time also comes from DB for consistent instances. Document this semantics (A09); a stronger commit-before-start rule would need different acceptance criteria.

## Constraints and failure handling

Row checks enforce integer/money bounds and valid status/timestamp combinations; unique constraints settle duplicate emails/codes; FKs prevent orphans. Cross-table invariant is `available_seats = total_capacity - SUM(confirmed tickets)` and is maintained by these transactions, not claimed to be a SQL CHECK. Direct operational writes must follow the same protocol.

Roll back the entire transaction on any failure. Map recognized unique constraint violations to 409 without exposing SQL. Configure bounded lock/statement waits in Phase 1 (initial proposal 3s lock / 5s statement; tune from tests). A confirmed rollback due to lock timeout/deadlock returns sanitized 503. Do not auto-replay mutations in P0; a lost connection during commit may have an ambiguous outcome. Never report "not booked" on an unknown outcome or automatically retry it. Client checks My Bookings before a deliberate retry. P1 idempotency may improve this later. Log safe error categories only.

## Alternatives and trade-offs

- Conditional `UPDATE ... WHERE available_seats >= tickets AND event_datetime > clock_timestamp() RETURNING ...` also serializes updates and can reduce round trips. Booking insert still needs the same transaction. Distinguishing missing/started/insufficient cases and coordinating cancellation/admin policies is less direct. It is a credible later optimization.
- Optimistic versions require conflict retries and version checks on every writer. SERIALIZABLE can catch broader anomalies but requires safe retries, including handling ambiguous commits. Neither removes the need to define time and ownership policies.
- Per-process locks/in-memory counters cannot enforce multi-instance correctness. Redis locks add failure modes without displacing DB transactions; excluded.

Row locks make hot events serialize and can exhaust worker/pool capacity. Keep transactions short; acquire in one order; bound waits; measure contention. Consistent ordering lowers deadlock risk but is not a promise that all deadlocks are impossible. PostgreSQL describes lock blocking and deadlock behavior in its [explicit-locking documentation](https://www.postgresql.org/docs/17/explicit-locking.html).

## Correctness evidence planned

Use separate physical PostgreSQL connections and distinct API instances where specified, committed fixtures, a start barrier and a lock-holder handshake. Do not wrap race tests in a shared outer transaction or rely solely on sleep. Verify last-seat (one 201/one 409), 100 requests/10 seats (10 successes and 90 business conflicts if there are no infrastructure errors), double cancellation, mixed cancel/book/add, delete/booking and price/booking races. Accept only outcomes corresponding to a serial order; assert aggregate invariant, snapshots, status and FK integrity from a new connection after all workers finish.

Inject faults after decrement and before booking insert, and after cancellation status update but before restoration/commit. Verify both row state and inventory return to their originals. Hold the event lock across a fixed-time transition to prove post-wait eligibility revalidation. Test separate service instances sharing the same database; local locks must be unnecessary.

**Reconsider when.** Measured hot-event lock waits dominate throughput, policy requires stronger deadline semantics, or asynchronous external actions are introduced. Any replacement must preserve these tests and define ambiguous-commit/retry behavior.
