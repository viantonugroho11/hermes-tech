# Bug Investigation Workflow

## Overview
Process for diagnosing, fixing, and validating bug fixes.

## Participants
- `@researcher` — Root cause analysis
- `@backend` — Backend fix
- `@frontend` — Frontend fix
- `@qa` — Validation
- `@reviewer` — Code review

## Steps

1. **Reproduction**
   - Gather reproduction steps and environment details
   - Attempt to reproduce locally
   - Document the exact conditions

2. **Diagnosis**
   - Analyze logs, metrics, and traces (`@researcher`)
   - Narrow down to specific component
   - Identify root cause
   - Determine impact scope

3. **Fix Planning**
   - Design minimal fix with least risk
   - Consider side effects
   - Write test that reproduces the bug

4. **Implementation**
   - Implement the fix (`@backend` or `@frontend`)
   - Ensure test passes with the fix
   - Verify no regressions

5. **Review**
   - Code review (`@reviewer`)
   - Verify fix addresses root cause

6. **Validation**
   - QA validates the fix (`@qa`)
   - Run full test suite
   - Verify in staging environment

7. **Deployment**
   - Deploy fix (hotfix process if critical)
   - Monitor for side effects
   - Update incident timeline if applicable

## Delegation Strategy

```yaml
planner:
  delegates:
    - role: researcher
      task: "Analyze logs and traces to identify root cause"
    - role: backend (or frontend)
      task: "Implement the bug fix"
    - role: qa
      task: "Validate fix and run regression tests"
    - role: reviewer
      task: "Review the fix"
```

## Priority Classification

| Priority | Response Time | Fix Timeline |
|----------|---------------|--------------|
| Critical | Immediate | Within hours |
| High | Within 1 hour | Within 24 hours |
| Medium | Within 1 day | Next release |
| Low | Within 1 week | Scheduled |
