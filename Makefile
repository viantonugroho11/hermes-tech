COMPOSE_DIR = docker
COMPOSE_FILE = $(COMPOSE_DIR)/docker-compose.yaml
COMPOSE_MEMORY = $(COMPOSE_DIR)/docker-compose.memory.yaml
COMPOSE_OBS = $(COMPOSE_DIR)/docker-compose.observability.yaml
COMPOSE_TELEMETRY = $(COMPOSE_DIR)/docker-compose.telemetry.yaml
PROFILE = --profile engineering
COMPOSE = docker compose -f $(COMPOSE_FILE)
COMPOSE_ALL = docker compose -f $(COMPOSE_FILE) -f $(COMPOSE_MEMORY) -f $(COMPOSE_TELEMETRY)

.PHONY: run stop restart logs ps memory-up memory-down memory-index memory-search observability-up observability-down run-full docker-build cursor-delegate-setup workspace-init workspace-clone workspace-clone-all slack-playwright-install slack-playwright-run

docker-build:
	$(COMPOSE) $(PROFILE) build

run: docker-build
	$(COMPOSE) $(PROFILE) up -d

run-full:
	$(COMPOSE_ALL) $(PROFILE) -f $(COMPOSE_OBS) up -d

stop:
	$(COMPOSE) $(PROFILE) down

restart: stop run

logs:
	$(COMPOSE) $(PROFILE) logs -f

ps:
	$(COMPOSE) $(PROFILE) ps

memory-up:
	docker compose -f $(COMPOSE_FILE) -f $(COMPOSE_MEMORY) up -d postgres-memory

memory-down:
	docker compose -f $(COMPOSE_FILE) -f $(COMPOSE_MEMORY) down

memory-index:
	docker compose -f $(COMPOSE_FILE) -f $(COMPOSE_MEMORY) run --rm memory-indexer

memory-search:
	@test -n "$(Q)" || (echo 'Usage: make memory-search Q="your query"' && exit 1)
	@cd $(COMPOSE_DIR) && set -a && [ -f telemetry.env ] && . ./telemetry.env; set +a; \
	MEMORY_DATABASE_URL=$${MEMORY_DATABASE_URL:-postgresql://hermes:hermes_memory_dev@localhost:5433/hermes_memory} \
	python3 ../scripts/search_memory.py "$(Q)" --json

observability-up:
	docker compose -f $(COMPOSE_OBS) up -d

observability-down:
	docker compose -f $(COMPOSE_OBS) down

telemetry-setup:
	@test -f $(COMPOSE_DIR)/telemetry.env || cp $(COMPOSE_DIR)/telemetry.env.example $(COMPOSE_DIR)/telemetry.env
	@echo "Edit docker/telemetry.env with your keys"

cursor-delegate-setup:
	cd scripts/cursor-delegate && npm install
	@echo "Cursor delegate ready. Set CURSOR_API_KEY in .env"

workspace-init:
	@mkdir -p projects
	@echo "Workspace ready at projects/ (mounted as /workspace in containers)"

workspace-clone:
	@test -n "$(REPO)" || (echo 'Usage: make workspace-clone REPO=repo-name [WORKSPACE=projects]' && exit 1)
	@test -n "$(BITBUCKET_WORKSPACE)" || (echo 'Set BITBUCKET_WORKSPACE in docker/.env or export it' && exit 1)
	@mkdir -p $(or $(WORKSPACE),projects)
	@if [ -d "$(or $(WORKSPACE),projects)/$(REPO)/.git" ]; then \
		echo "Already cloned: $(or $(WORKSPACE),projects)/$(REPO)"; \
		cd "$(or $(WORKSPACE),projects)/$(REPO)" && git pull; \
	else \
		if ssh -o BatchMode=yes -T git@bitbucket.org 2>&1 | grep -qi authenticated; then \
			git clone "git@bitbucket.org:$(BITBUCKET_WORKSPACE)/$(REPO).git" "$(or $(WORKSPACE),projects)/$(REPO)"; \
		elif [ -n "$$BITBUCKET_USERNAME" ] && [ -n "$$BITBUCKET_APP_PASSWORD" ]; then \
			git -c 'credential.helper=!f() { echo username=$$BITBUCKET_USERNAME; echo password=$$BITBUCKET_APP_PASSWORD; }; f' \
				clone "https://bitbucket.org/$(BITBUCKET_WORKSPACE)/$(REPO).git" "$(or $(WORKSPACE),projects)/$(REPO)"; \
		else \
			echo 'Need SSH key or BITBUCKET_USERNAME + BITBUCKET_APP_PASSWORD in docker/.env' && exit 1; \
		fi; \
	fi
	@echo "Clone at $(or $(WORKSPACE),projects)/$(REPO) → container path /workspace/$(REPO)"

workspace-clone-all:
	@test -n "$(BITBUCKET_REPOS)" || (echo 'Set BITBUCKET_REPOS in docker/.env' && exit 1)
	@for r in $$(echo "$(BITBUCKET_REPOS)" | tr ',' ' '); do \
		$(MAKE) workspace-clone REPO=$$r WORKSPACE=$(or $(WORKSPACE),projects); \
	done

SLACK_PW_DIR = services/slack-playwright

slack-playwright-install:
	cd $(SLACK_PW_DIR) && python3 -m venv .venv && . .venv/bin/activate && pip install -e . && playwright install chromium
	@test -f $(SLACK_PW_DIR)/.env || cp $(SLACK_PW_DIR)/.env.example $(SLACK_PW_DIR)/.env
	@echo "Edit $(SLACK_PW_DIR)/.env — set SLACK_OWNER_USER_ID and SLACK_CHANNEL_URL"

slack-playwright-run:
	@test -f $(SLACK_PW_DIR)/.env || (echo 'Run: make slack-playwright-install' && exit 1)
	cd $(SLACK_PW_DIR) && . .venv/bin/activate && python -m slack_playwright.main --env .env
