---
name: redis-patterns
tags: [redis, caching, backend]
---

# Redis Patterns

## Common
- Cache-Aside: check cache → miss → query DB → set cache with TTL
- Distributed Lock: acquire → operate → release (TTL for safety)
- Rate Limiter: sliding window via INCR + EXPIRE
- Session Store: SET with TTL
- Pub/Sub: PUBLISH + SUBSCRIBE for real-time

## Rules
- TTL on all cached data
- Connection pooling
- Monitor cache hit ratio
- Pipeline for batch ops
- Lua scripts for atomic multi-key ops
- Avoid: hot keys, cache stampede, unbounded keys
