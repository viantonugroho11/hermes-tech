#!/bin/sh
# Write compose env vars into Hermes profile .env so agents/tools can use them.
set -eu

PROFILE="${HERMES_PROFILE:?HERMES_PROFILE required}"
ENV_FILE="/opt/data/profiles/${PROFILE}/.env"

mkdir -p "$(dirname "$ENV_FILE")"
touch "$ENV_FILE"

append_var() {
  name="$1"
  eval "value=\${$name:-}"
  [ -n "$value" ] || return 0
  if [ -f "$ENV_FILE" ]; then
    grep -v "^${name}=" "$ENV_FILE" > "${ENV_FILE}.tmp" 2>/dev/null || : > "${ENV_FILE}.tmp"
    mv "${ENV_FILE}.tmp" "$ENV_FILE"
  fi
  printf '%s=%s\n' "$name" "$value" >> "$ENV_FILE"
}

for name in \
  OPENAI_API_KEY DEEPSEEK_API_KEY TELEGRAM_BOT_TOKEN TELEGRAM_ALLOWED_USERS \
  ATLASSIAN_EMAIL ATLASSIAN_BASE_URL ATLASSIAN_API_TOKEN \
  BITBUCKET_WORKSPACE BITBUCKET_REPOS BITBUCKET_URL \
  BITBUCKET_USERNAME BITBUCKET_APP_PASSWORD \
  GITHUB_TOKEN GIT_USER_NAME GIT_USER_EMAIL \
  CURSOR_API_KEY CURSOR_DELEGATE_SCRIPT WORKSPACE_PATH HERMES_SSH_DIR; do
  append_var "$name"
done

# BITBUCKET_URL_2 … BITBUCKET_URL_10 (optional extra repos)
i=2
while [ "$i" -le 10 ]; do
  append_var "BITBUCKET_URL_$i"
  i=$((i + 1))
done

echo "inject-profile-env: updated ${ENV_FILE}"
