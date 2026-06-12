---
name: terraform
tags: [devops, iac]
profiles: []
token_tier: standard
---

# Terraform

## Practices
- Modules for reuse; remote state
- Plan before apply; lock state
- Pin provider versions
- Separate envs (workspace or dir)

## Safety
- No secrets in .tf; use vault/vars
