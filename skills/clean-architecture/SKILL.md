---
name: clean-architecture
tags: [architecture, clean-architecture, ddd]
---

# Clean Architecture

## Layers (outer→inner)
- Frameworks/Drivers: Web, DB, external services
- Interface Adapters: Controllers, presenters, gateways
- Application: Use cases, DTOs
- Domain (core, zero deps): Entities, value objects, repository interfaces

## Rules
- Dependencies point inward only
- Domain has zero external imports
- Use cases reference domain interfaces, not concrete impls
- Changing infra requires zero domain changes
- Each layer independently testable
- Wire deps via DI
