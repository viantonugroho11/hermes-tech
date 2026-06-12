# Architecture Overview

## System Architecture

```
Telegram (User Interface)
    |
    | @mentions / natural language
    v
Hermes Gateway (Single Bot Token)
    |
    | Message routing
    v
Hermes Planner (Hermes-native)
    |
    |--- Direct mention: Route to mentioned profile(s)
    |--- No mention: Analyze task, select profiles
    |--- Multi-mention: Route to all mentioned profiles
    |
    v
+----------------------------------------------------+
|        Hermes Engineering Agent Profiles           |
|                                                     |
|  architect  frontend  backend  devops  qa          |
|  researcher documenter  reviewer  tech-lead         |
|                                                     |
|  Each profile = isolated HERMES_HOME               |
|  Each profile = own config, memory, sessions       |
+----------------------------------------------------+
    |
    | Hermes-native delegation (delegate_task)
    v
+----------------------------------------------------+
|              Execution Layer                        |
|                                                     |
|  - Hermes skills (skills/ directory)               |
|  - MCP servers (GitHub, DB, Docker, K8s)           |
|  - Terminal (local/Docker/SSH)                     |
|  - File system                                     |
|  - Web search                                      |
+----------------------------------------------------+
```

## Message Routing Flow

### Direct Mentions
```
User: "@backend create login API"

1. Gateway receives message
2. Gateway detects @backend mention
3. Gateway routes to backend profile's session
4. Backend agent processes the task
5. Response delivered back to Telegram
```

### Auto-Planning
```
User: "Create a Go microservice for payments"

1. Gateway receives message (no @mentions)
2. Planner analyzes: architecture + backend + review
3. Planner delegates to architect, backend, reviewer
4. Each profile works in parallel via Hermes delegation
5. Results aggregated and delivered
```

### Multi-Role Collaboration
```
User: "@frontend @backend implement login feature"

1. Gateway detects @frontend and @backend mentions
2. Both profiles receive the task simultaneously
3. Each works independently
4. Results delivered separately or combined
```

## Profile Isolation

Each engineering profile runs with:

- Isolated `HERMES_HOME` directory
- Separate `config.yaml` (model, provider, toolsets)
- Separate `.env` (API keys, tokens)
- Separate `SOUL.md` (personality, role prompt)
- Separate session database
- Separate memory store
- Separate skill directory
- Separate gateway process (if using different bot tokens)

## Delegation Architecture

```
Planner
    |
    |-- Architect (design)
    |   |-- Reviewer (review design)
    |
    |-- Backend (implement)       <- parallel
    |   |-- Reviewer (review code)
    |
    |-- Frontend (implement)      <- parallel
    |   |-- Reviewer (review code)
    |
    |-- QA (test)                 <- after backend + frontend
    |
    |-- Documenter (document)     <- after backend + frontend
    |
    |-- DevOps (deploy)           <- after review + QA pass
```

## Technology Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Runtime | Hermes Agent | Battle-tested, Hermes-native capabilities |
| Profiles | Hermes profile system | Isolated state, config, memory per role |
| Delegation | delegate_task | Hermes-native subagent spawning |
| Skills | Hermes SKILL.md format | Progressive disclosure, reuse |
| Gateway | Hermes Gateway | Multi-platform, mention routing |
| MCP | Hermes MCP client | Extend capabilities without custom tools |
| Models | Per-profile model config | Optimize cost and quality per role |
| Local LLMs | Ollama | Self-hosted, private, cost-effective |
