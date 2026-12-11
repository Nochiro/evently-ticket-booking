# Scaling strategy with evidence gates

Status: design only. No load results, capacity claims, replicas, cache or monitoring deployment exists.

Begin with one stateless API and PostgreSQL. Correct booking requires the primary database and short event-row transactions. Throughput for a hot event is bounded by its serialized mutation path; adding API workers cannot remove that limit and can increase lock waits. Catalogue and booking workloads have different bottlenecks.

| Observation | First action | Conditional later change / cost |
|---|---|---|
| Slow catalogue queries | Inspect actual EXPLAIN/ANALYZE, row counts, filters and indexes; bound data via reviewed pagination if needed | Functional/category/trigram indexes only for observed patterns; writes/storage cost |
| DB connections exhausted | Bound pool size + overflow across all workers/instances; shorten transactions | Connection pooler if measured need; verify transaction/session behavior |
| CPU/worker saturation with low DB pressure | Profile auth hashing/serialization and request handling; tune resources | Multiple stateless API instances behind a load balancer; shared signing config, bounded total connections |
| Hot-event lock waits | Measure lock duration, transaction work and 409 vs 503 outcomes | Conditional atomic UPDATE strategy per ADR-002; same invariants and tests |
| Read-heavy repeated catalogue | Optimize query shape before caching | Redis with TTL/invalidation and staleness policy; never authority for booking or cancellation |
| Slow noncritical external work | Keep it outside booking transaction | Worker/outbox plus idempotent consumer if reliable notifications are actually added |
| Read volume exceeds primary budget | Analyze consistency requirements | Read replica for stale-tolerant browsing only; primary revalidates every mutation |

P1 load-test plan: authorized local/test deployment only; record hardware/runtime/DB/image versions, dataset, pool/workers, request mix, duration and concurrency. Capture repeated-run throughput, p50/p95/p99, status distribution and DB invariants; expected sold-out 409 is not equivalent to server error. Do not publish fabricated performance graphs or equate a laptop result with production capacity.

P1 structured logs/request IDs/metrics should omit secrets and high-cardinality user/event labels. Prometheus/Grafana are conditional, not necessary for initial correctness. A small measured test/report is more useful than unused infrastructure.

Redis, Kafka, Kubernetes and microservices are P2. Kafka requires actual durable event streaming needs and delivery/replay semantics; Kubernetes requires an orchestration problem; microservices require independent ownership/scaling that outweighs distributed transaction costs. Each needs a new ADR, owner approval, operational plan and regression evidence. Nothing in this document authorizes installing or deploying them.
