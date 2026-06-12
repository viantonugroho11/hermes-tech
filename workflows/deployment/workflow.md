# Deployment Workflow

## Overview
Safe, repeatable deployment process for production releases.

## Participants
- `@devops` — Deployment execution
- `@backend` — Backend release
- `@frontend` — Frontend release
- `@qa` — Smoke testing

## Steps

1. **Pre-Deployment**
   - Verify CI/CD pipeline is green
   - Confirm all reviews approved
   - Check environment health
   - Review database migration plan if applicable
   - Notify team of upcoming deployment

2. **Staging Deployment**
   - Deploy to staging environment
   - Run smoke tests
   - Run integration and E2E tests
   - Verify database migrations
   - Performance test if significant changes

3. **Production Deployment**
   - Apply database migrations first (if safe)
   - Deploy using chosen strategy:
     - RollingUpdate for stateless services
     - Blue/Green for critical services
     - Canary for high-risk changes
   - Monitor deployment progress
   - Verify health checks pass

4. **Post-Deployment**
   - Run smoke tests against production
   - Monitor metrics and errors for 30 minutes
   - Verify alerting is working
   - Announce deployment completion

5. **Rollback Plan**
   - If error rate increases > 1%: rollback immediately
   - If latency increases > 20%: investigate, rollback if needed
   - Keep previous version available for rollback
   - Database rollback plan if schema changed

## Deployment Strategies

| Strategy | Risk | Time | Use Case |
|----------|------|------|----------|
| RollingUpdate | Low | Slow | Stateless services |
| Blue/Green | Very low | Fast | Critical services |
| Canary | Minimal | Gradual | High-risk changes |
| Recreate | High | Instant | Dev/demo only |
