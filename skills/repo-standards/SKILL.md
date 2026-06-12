---
name: repo-standards
description: Repository layout, testing, deployment, and documentation standards
tags: [standards, quality, deployment]
---

# Repository Standards

## Layout

```
cmd/ internal/ pkg/ api/ configs/ deployments/ docs/ scripts/ test/ tools/
```

## Code

- Tests for production code; documented public APIs
- Errors handled; secrets in env/vault only; pinned dependencies

## Deployment

- Health checks, Prometheus metrics, JSON logs
- Rollback capability; IaC only; CI/CD for all changes

## Documentation

- README per service; OpenAPI for REST APIs
- ADRs for significant decisions; runbooks for ops
