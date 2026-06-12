---
name: event-driven-design
tags: [event-driven, architecture, messaging]
---

# Event-Driven Design

## Concepts
- Event: past tense, e.g. `OrderPlaced`
- Command: request, e.g. `PlaceOrder`
- Event Store: immutable log
- Event Handler: triggers side effects
- Event Bus: routes events
- Saga: distributed tx with compensations

## Schema
`{id, type, version, timestamp, source, data, metadata: {correlationId, causationId}}`

## Patterns
- Event Sourcing: state from event stream
- CQRS: separate read/write models
- Saga: compensating actions
- Outbox: reliable publish via DB tx
- Dead Letter Queue: failed event handling

## Rules
- Events immutable once published
- Consumers idempotent
- Schema versioning strategy
- Eventual consistency acceptable to business
- Dead letter handling in place
