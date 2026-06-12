# Project Workspaces

Each subdirectory in this folder is a Hermes project workspace — also used as **Cursor delegation target** for Bitbucket private repos.

```
projects/
├── order-tyche/          # git clone → /workspace/order-tyche in Docker
├── service-b/
└── monorepo/
```

## Bitbucket clone (for Cursor local mode)

```bash
make workspace-init
make workspace-clone REPO=order-tyche BITBUCKET_WORKSPACE=your-workspace
```

Set `WORKSPACE_HOST_PATH=../projects` in `docker/.env` so containers mount this folder as `/workspace`.

## Creating a New Project

```bash
mkdir -p projects/my-service/.hermes
```

## Project Context

Each project can have its own `.hermes/` directory for project-level Hermes configuration:

```
my-service/
├── src/
├── tests/
├── .hermes/
│   ├── AGENTS.md        # Project-specific instructions
│   ├── plugins/         # Project-specific plugins
│   └── memory/          # Project-specific memory
└── README.md
```
