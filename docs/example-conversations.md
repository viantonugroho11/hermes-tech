# Example Conversations

## Example 1: Direct Mention Routing

**User:**
```
@backend create a user authentication API with JWT tokens
```

**Planner** skips — explicit `@backend` mention.
**Backend profile** receives the task.

**Backend** (via Telegram): "I'll create a user authentication API. Here's my plan:
1. Design the user model and database schema
2. Implement registration and login endpoints
3. Set up JWT token generation and validation
4. Add password hashing and security measures
5. Create middleware for protected routes
6. Write tests and documentation

I'll start implementing now..."

---

## Example 2: Multi-Role Collaboration

**User:**
```
@frontend @backend implement a login feature
```

**Planner** skips — explicit mentions.
**Frontend + Backend** receive the task.

**Backend**: "I'll create the backend auth endpoints: POST /api/auth/login, POST /api/auth/register, POST /api/auth/refresh."

**Frontend**: "I'll create the login UI: LoginForm component, AuthContext for state management, protected route wrapper, and form validation."

**Reviewer** (auto-assigned): "I'll review both PRs when ready."

---

## Example 3: Auto-Planning (No Mentions)

**User:**
```
Create a repayment engine using Golang and Kafka
```

**Planner** analyzes: "This needs architecture design, backend implementation, and review."
**Planner delegates** to:
- `@architect` — Design the repayment engine architecture
- `@backend` — Implement the Golang Kafka consumer
- `@reviewer` — Review the implementation

**Architect**: "I'll design the architecture. Key components:
- Order Service → produces repayment events
- Repayment Engine (Go) → consumes Kafka events
- Ledger Service → records transactions
- Event schema: RepaymentInitiated, RepaymentProcessed, RepaymentFailed"

---

## Example 4: Bug Investigation

**User:**
```
@researcher @backend investigate why order processing is failing in production
```

**Researcher**: "I'll analyze the logs and traces... Found it. The payment gateway timeout configuration is too low (2s), causing orders to fail under load. The 95th percentile response time is 3.5s."

**Backend**: "I'll fix the timeout configuration and add retry logic. PR incoming."

---

## Example 5: Infrastructure Task

**User:**
```
@devops set up monitoring for the production cluster
```

**DevOps**: "I'll set up the observability stack:
1. Deploy Prometheus for metrics collection
2. Deploy Grafana with pre-configured dashboards
3. Set up Loki for log aggregation
4. Configure Alertmanager for notifications
5. Define SLOs and alerting rules"

---

## Example 6: Full Feature Lifecycle

**User:**
```
Build a user dashboard for analytics
```

**Planner** analyzes and delegates:

**Architect**: "Design proposal:
- Frontend: React with Recharts for visualization
- Backend: Go service with aggregated analytics endpoint
- Data: Materialized views in PostgreSQL with hourly refresh
- Cache: Redis for frequently accessed metrics"

**Backend**: "Backend implementation:
- GET /api/v1/analytics/dashboard — aggregated metrics
- GET /api/v1/analytics/revenue — revenue time series
- GET /api/v1/analytics/users — user growth data
- Worker for materialized view refresh"

**Frontend**: "Frontend implementation:
- DashboardLayout with metric cards
- RevenueChart component with date range filter
- UserGrowthChart with trend indicators
- Export to CSV functionality"

**QA**: "Validating the dashboard:
- Test API response format and performance
- Verify chart rendering at various viewports
- Test with empty data state
- Load test with concurrent users"

**Reviewer**: "Reviewing backend API design and frontend component structure..."

**Documenter**: "API documentation and user guide created."

---

## Example 7: Ollama Local Models

**User:**
```
@frontend using qwen3-coder, create a React component library
```

**Frontend** (using local qwen3-coder model): "I'll create a component library with:
- Button, Input, Select, Modal, Toast components
- TypeScript with strict types
- Storybook documentation
- Unit tests with Vitest"

---

## Example 8: Incident Response

**User:**
```
SEV1: API returns 500 errors for all requests
```

**Planner** detects severity and delegates:

**DevOps**: "Checking deployment status... Last deploy was 10 minutes ago. Rolling back to previous version."

**Backend**: "Reviewing the latest change... Found the issue — the database connection pool config had a typo. Fixing."

**Researcher**: "Root cause analysis complete: Connection string was missing the database name parameter, causing all connections to fail. Added validation to prevent this in CI."

---

## Example 9: Technical Research

**User:**
```
@researcher compare PostgreSQL vs CockroachDB for our multi-region deployment
```

**Researcher**: "Research report:
### PostgreSQL
- Mature, feature-rich
- Manual sharding for multi-region
- Lower operational complexity
- Better for single-region with read replicas

### CockroachDB
- Native multi-region support
- Automatic sharding and rebalancing
- Higher latency per query
- Better for write-heavy multi-region workloads

### Recommendation
Start with PostgreSQL + read replicas. If cross-region write scaling becomes a bottleneck, evaluate CockroachDB migration."

---

## Example 10: Full Platform Interaction

**User (in Telegram group):**
```
@documenter write API docs for the new payment service
```

**Documenter**: "I'll document the Payment Service API:
- OpenAPI 3.1 spec generated
- Authentication flows documented
- All endpoints with request/response examples
- Webhook event types documented
- Error codes reference created

Review here: [link to docs]"
