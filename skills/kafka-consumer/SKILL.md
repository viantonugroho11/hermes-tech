---
name: kafka-consumer
tags: [kafka, consumer, event-driven]
---

# Kafka Consumer

## Flow
1. Define message schema (protobuf/Avro/JSON)
2. Configure consumer group, topic, partitioning
3. Deserialize with schema validation
4. Idempotent processing (same message may deliver twice)
5. Commit offset after success
6. Retry (3x, exponential backoff) → Dead Letter Topic → Alert

## Rules
- Process within configurable timeout
- Monitor consumer lag
- Graceful shutdown
- Schema registry for evolution
- Consumer group rebalance listeners
