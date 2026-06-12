---
name: distributed-systems
tags: [architecture, distributed]
profiles: []
token_tier: standard
---

# Distributed Systems

## Patterns
- Saga, outbox, idempotency keys
- CQRS where read/write diverge
- Partitioning and backpressure
- Circuit breaker, retry with jitter

## Rules
- Design for partial failure
- Prefer eventual consistency with clear UX
- Avoid distributed transactions without strong need
