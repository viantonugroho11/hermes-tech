---
name: semantic-memory
tags: [memory, rag, pgvector]
profiles: [architect, backend, frontend, devops, qa, reviewer, tech-lead, documenter]
token_tier: light
---

# Semantic Memory (PGVector)

## When to Use

Before designing or implementing, search team memory for ADRs, standards, conventions, and past episodes.

## Search

```bash
python scripts/search_memory.py "your query" --json
# or: make memory-search Q="kafka partitioning strategy"
```

## Index (after updating memory/)

```bash
make memory-index
```

## Filters

- `--doc-type adr|standard|convention|episode`
- `--team-id default`
- `--top-k 5`

## Rules

- Prefer retrieved ADRs over generic advice
- Cite `source_path` when using memory content
- Write new ADRs to `memory/decisions/` then re-index
