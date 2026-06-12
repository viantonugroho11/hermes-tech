# Release Preparation Workflow

## Overview
Coordinate and execute a software release from code freeze to shipping.

## Participants
- `@devops` — Release management
- `@architect` — Release scope approval
- `@qa` — Release validation
- `@documenter` — Release notes
- `@reviewer` — Final review

## Steps

1. **Release Planning**
   - Define release scope and goals
   - Set release date and milestones
   - Identify dependencies and risks
   - Assign responsibilities

2. **Code Freeze**
   - Feature freeze on release branch
   - Only bug fixes and critical changes
   - All changes require explicit approval

3. **Release Candidate**
   - Create release branch
   - Tag release candidate (v1.2.3-rc.1)
   - Build and deploy to staging
   - Run full test suite

4. **Validation**
   - QA performs regression testing (`@qa`)
   - Run performance benchmarks
   - Security scan dependencies
   - Verify database migrations
   - Test rollback procedure

5. **Release Notes**
   - Document all changes (`@documenter`)
   - List new features, bug fixes, breaking changes
   - Include migration instructions
   - Note known issues and workarounds

6. **Approval**
   - Architecture team approves scope
   - QA signs off on testing
   - Product owner approves release

7. **Release**
   - Tag final version (v1.2.3)
   - Deploy to production
   - Monitor for issues
   - Announce release
