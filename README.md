# Hermes Engineering Platform

A multi-agent software engineering platform built on [Hermes Agent](https://hermes-agent.nousresearch.com).

## Architecture

```
Telegram
    |
Hermes Gateway
    |
Hermes Runtime
    |
+-------------------------------+
| Engineering Agent Profiles    |
|                               |
| architect  frontend  backend  |
| devops     qa       researcher|
| documenter          reviewer  |
+-------------------------------+
```

## Quick Start

```bash
# Install Hermes Agent
curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash

# Clone this repository
git clone <repo-url>
cd hermes-engineering-platform

# Create engineering profiles
hermes profile create architect --clone
hermes profile create frontend --clone
hermes profile create backend --clone
hermes profile create devops --clone
hermes profile create qa --clone
hermes profile create researcher --clone
hermes profile create documenter --clone
hermes profile create reviewer --clone
hermes profile create tech-lead --clone

# Configure each profile
hermes -p architect setup
hermes -p frontend setup
hermes -p backend setup
# ... configure remaining profiles

# Deploy skills
cp -r skills/* ~/.hermes/skills/
cp -r skills/* ~/.hermes/profiles/*/skills/

# Start the Telegram gateway
hermes gateway start
```

## Usage

Send tasks via Telegram with role mentions:

- `@backend create user authentication API`
- `@frontend @backend implement login feature`
- `@architect review the current system design`

Or let the Hermes planner auto-assign:

- `Create a repayment engine using Golang and Kafka`
- `Build a React dashboard for user analytics`

## Profiles

| Profile | Role | Focus |
|---------|------|-------|
| `architect` | System Architect | Design, tech decisions, architecture review |
| `frontend` | Frontend Engineer | UI/UX, frontend architecture |
| `backend` | Backend Engineer | APIs, business logic, data |
| `devops` | DevOps Engineer | Infrastructure, CI/CD, deployment |
| `qa` | QA Engineer | Testing, quality gates |
| `researcher` | Research Engineer | Technical research, prototyping |
| `documenter` | Document Writer | Documentation, guides |
| `reviewer` | Reviewer | Code/security review |
| `tech-lead` | Tech Lead | Roadmap, estimation, delegation |

## Planner

Auto-routing and quality gates are defined in [`configs/planner.yaml`](configs/planner.yaml) (PLAN → EXECUTE → REVIEW → FINALIZE).

## Engineering Skills

Invoke with `/skill-name`. Procedures live in skills; facts in MEMORY.md.

- `engineering-orchestration` — multi-step PLAN → REVIEW workflow
- `feature-development`, `incident-response`, `bitbucket-pr-workflow`
- `memory-maintenance`, `repo-conventions`, `repo-standards`
- `semantic-memory` — PGVector search (`make memory-search`)
- `clean-architecture` — Clean Architecture patterns
- `ddd` — Domain-Driven Design
- `krakend-generator` — KrakenD API gateway configs
- `kafka-consumer` — Kafka consumer development
- `postgres-optimization` — PostgreSQL performance tuning
- `redis-patterns` — Redis caching patterns
- `event-driven-design` — Event-driven architecture
- `api-design` — REST/GraphQL API design
- `openapi-generator` — OpenAPI spec generation
- `tdd` — Test-Driven Development
- `code-review` — Code review checklist and process
- `cursor-delegate`, `cursor-code-review`, `cursor-coding` — Hermes orchestrates; Cursor Agent executes review and coding
- `security-review` — Security audit process
- `helm-generator` — Helm chart generation
- `kubernetes-deployment` — K8s deployment patterns
- `observability-stack` — Monitoring and observability
- `prometheus-metrics` — Prometheus metric design
- `grafana-dashboard` — Grafana dashboard creation
- `system-design`, `architecture-review`, `event-storming` — Architecture skills
- `react-architecture`, `nextjs`, `accessibility` — Frontend skills
- `test-design`, `automation-testing`, `performance-testing` — QA skills
- `roadmap-planning`, `risk-analysis`, `project-estimation` — Tech lead skills

## Workflows

Workflows in `workflows/` point to canonical **skills** (e.g. `/feature-development`, `/incident-response`).

## Deployment

See [docker/](./docker) for Docker deployment and [docs/vps-deployment.md](./docs/vps-deployment.md) for VPS setup.

## Cursor delegation (Hermes → Cursor Agent)

```bash
make cursor-delegate-setup          # install @cursor/sdk
export CURSOR_API_KEY=cursor_...    # from cursor.com/dashboard/cloud-agents
node scripts/cursor-delegate/delegate.mjs review --prompt "..." --cwd /path/to/repo
```

Invoke via Telegram: `@reviewer review PR #42` or `@backend implement login API` — profiles delegate to Cursor per `/cursor-code-review` and `/cursor-coding`.

### Bitbucket private repos

Cursor **local mode** only — clone repo ke `projects/`, mount sebagai `/workspace`:

```bash
# docker/.env
WORKSPACE_HOST_PATH=../projects
SSH_HOST_PATH=/Users/you/.ssh
BITBUCKET_WORKSPACE=your-workspace

make workspace-init
make workspace-clone REPO=order-tyche BITBUCKET_WORKSPACE=your-workspace
# Cursor --cwd → /workspace/order-tyche inside container
```

Detail: skill `/cursor-delegate` → **Bitbucket private repo**.

### Semantic Memory (PGVector)

```bash
make telemetry-setup          # copy docker/telemetry.env.example
make memory-up                # start postgres-memory on port 5433
make memory-index             # embed memory/ into PGVector
make memory-search Q="ADR kafka"
```

### Observability (Langfuse + OTel + Grafana)

```bash
make observability-up         # Langfuse :3000, Grafana :3001, Prometheus :9090
make run-full                 # agents + memory + observability stack
```

- **Langfuse UI:** http://localhost:3000 — create project, copy keys to `docker/telemetry.env`
- **Grafana:** http://localhost:3001 (admin/admin)
- **OTel collector:** grpc :4317, http :4318

## License

MIT
