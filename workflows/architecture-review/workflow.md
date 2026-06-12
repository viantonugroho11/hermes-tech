# Architecture Review Workflow

## Overview
Review architectural decisions for alignment with business goals and technical standards.

## Participants
- `@architect` — Lead reviewer
- `@reviewer` — Supporting review
- Stakeholders — Domain experts

## Steps

1. **Preparation**
   - Gather architecture documentation
   - Define review scope and criteria
   - Identify key stakeholders
   - Schedule review session

2. **Presentation**
   - Present architecture proposal
   - Explain design decisions and trade-offs
   - Show how requirements are met

3. **Review Criteria**
   - Does it meet functional requirements?
   - Does it meet non-functional requirements (scalability, performance, security)?
   - Are technology choices justified?
   - Is the design maintainable?
   - Are cross-cutting concerns addressed?
   - Is the team aligned on the approach?

4. **Decision**
   - Approve: Proceed with implementation
   - Approve with conditions: Address specific concerns
   - Rework: Significant changes needed
   - Reject: Approach is fundamentally flawed

5. **Documentation**
   - Record ADR with decision and rationale
   - Document review outcomes
   - Assign follow-up actions

## Review Triggers

- New service or major feature
- Significant technology change
- Performance or scalability concerns
- Security-sensitive functionality
- Cross-team or cross-system changes
