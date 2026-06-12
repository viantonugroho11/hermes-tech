# Database Migration Workflow

## Overview
Plan and execute safe database schema migrations with zero downtime.

## Participants
- `@backend` — Migration implementation
- `@architect` — Migration strategy review
- `@devops` — Production execution
- `@reviewer` — Code review

## Steps

1. **Planning**
   - Review schema changes
   - Assess backward compatibility
   - Choose migration strategy
   - Estimate execution time and risk

2. **Migration Design**
   - Write migration scripts (up and down)
   - Design for reversibility
   - Consider data integrity
   - Plan for large table indexes (CONCURRENTLY)

3. **Review**
   - Review migration for correctness (`@reviewer`)
   - Verify rollback script
   - Check for locking concerns
   - Validate data transformations

4. **Testing**
   - Test migration on staging
   - Verify data integrity after migration
   - Performance test on production-sized dataset
   - Test rollback procedure

5. **Execution**
   - Back up database before migration
   - Apply migration during low traffic
   - Monitor for locks and performance impact
   - Verify post-migration state

6. **Validation**
   - Run data integrity checks
   - Verify application works with new schema
   - Monitor error rates
   - Clean up temporary objects

## Migration Strategies

| Strategy | Downtime | Locking | Use Case |
|----------|----------|---------|----------|
| Expand-Migrate-Contract | Zero | Read locks | Adding columns/tables |
| Online Schema Change | Minimal | Brief | Large table changes |
| Blue/Green DB | Zero | None | Major schema redesign |
| Backward-Compatible | Zero | None | Safer default |
