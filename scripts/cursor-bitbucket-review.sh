#!/bin/sh
# End-to-end Bitbucket PR review: clone (SSH) → PR meta → checkout branch → Cursor delegate.
set -eu

PR_URL="${1:?Usage: cursor-bitbucket-review.sh <bitbucket-pr-url>}"
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
WS_PATH="${WORKSPACE_PATH:-/workspace}"
DELEGATE="${CURSOR_DELEGATE_SCRIPT:-/opt/cursor-delegate/delegate.mjs}"
META_FILE="/tmp/bitbucket-pr-meta.json"

node "$SCRIPT_DIR/bitbucket-pr-info.mjs" "$PR_URL" > "$META_FILE"

REPO=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$META_FILE')).repo)")
BRANCH=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$META_FILE')).source_branch)")
TITLE=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$META_FILE')).title)")
PR_ID=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$META_FILE')).pr_id)")
DEST=$(node -e "console.log(JSON.parse(require('fs').readFileSync('$META_FILE')).destination_branch)")

REPO_DIR="${WS_PATH}/${REPO}"
echo "cursor-bitbucket-review: PR #${PR_ID} ${REPO} (${BRANCH} → ${DEST})"

sh "$SCRIPT_DIR/bitbucket-clone.sh" "$REPO"

cd "$REPO_DIR"
# shellcheck disable=SC1091
. "$SCRIPT_DIR/bitbucket-git-env.sh" 2>/dev/null || true
git fetch origin
git checkout "$BRANCH" 2>/dev/null || git checkout -b "$BRANCH" "origin/${BRANCH}"

PROMPT="Review Bitbucket PR #${PR_ID}: ${TITLE}
URL: ${PR_URL}
Branch: ${BRANCH} vs ${DEST}
Focus: correctness, security, performance, tests, conventions.
Output: ## Review Overview, ## Critical/Warnings/Suggestions, ## Verdict: APPROVE|CHANGES_REQUESTED|REJECT"

node "$DELEGATE" review --prompt "$PROMPT" --cwd "$REPO_DIR"
