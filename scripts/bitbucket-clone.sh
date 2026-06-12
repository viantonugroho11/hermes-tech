#!/bin/sh
# Clone or update a Bitbucket private repo. Prefers SSH; HTTPS uses credential helper (no URL embedding).
set -eu

REPO="${1:?Usage: bitbucket-clone.sh <repo-name> [dest-dir]}"
WS="${BITBUCKET_WORKSPACE:?BITBUCKET_WORKSPACE required}"
BASE="${WORKSPACE_PATH:-/workspace}"
DEST="${2:-${BASE}/${REPO}}"

resolve_ssh_dir() {
  for d in \
    "${HERMES_SSH_DIR:-}" \
    "/opt/data/.ssh" \
    "${HOME:-}/.ssh" \
    "/opt/data/profiles/${HERMES_PROFILE:-}/home/.ssh"
  do
    [ -n "$d" ] || continue
    [ -d "$d" ] || continue
    for k in id_rsa id_ed25519 id_ecdsa; do
      if [ -f "$d/$k" ]; then
        echo "$d"
        return 0
      fi
    done
  done
  return 1
}

resolve_identity() {
  ssh_dir="$1"
  for k in id_ed25519 id_rsa id_ecdsa; do
    if [ -f "${ssh_dir}/${k}" ]; then
      echo "${ssh_dir}/${k}"
      return 0
    fi
  done
  return 1
}

build_ssh_command() {
  ssh_dir="$1"
  identity="$2"
  echo "ssh -i ${identity} -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o IdentitiesOnly=yes -o UserKnownHostsFile=${ssh_dir}/known_hosts"
}

https_git_config() {
  if [ -z "${BITBUCKET_USERNAME:-}" ] || [ -z "${BITBUCKET_APP_PASSWORD:-}" ]; then
    return 1
  fi
  printf '%s' "-c credential.helper=!f() { echo username=${BITBUCKET_USERNAME}; echo password=${BITBUCKET_APP_PASSWORD}; }; f"
}

try_ssh() {
  ssh_dir="$(resolve_ssh_dir)" || return 1
  identity="$(resolve_identity "$ssh_dir")" || return 1
  git_ssh="$(build_ssh_command "$ssh_dir" "$identity")"
  eval "$git_ssh -T git@bitbucket.org" 2>&1 | grep -qi 'authenticated'
}

clone_ssh() {
  ssh_dir="$(resolve_ssh_dir)"
  identity="$(resolve_identity "$ssh_dir")"
  git_ssh="$(build_ssh_command "$ssh_dir" "$identity")"
  echo "bitbucket-clone: SSH → git@bitbucket.org:${WS}/${REPO}.git"
  GIT_SSH_COMMAND="$git_ssh" git clone "git@bitbucket.org:${WS}/${REPO}.git" "$DEST"
}

pull_ssh() {
  ssh_dir="$(resolve_ssh_dir)"
  identity="$(resolve_identity "$ssh_dir")"
  git_ssh="$(build_ssh_command "$ssh_dir" "$identity")"
  GIT_SSH_COMMAND="$git_ssh" git -C "$DEST" pull --ff-only
}

clone_https() {
  cfg="$(https_git_config)" || return 1
  echo "bitbucket-clone: HTTPS (credential helper) → ${WS}/${REPO}"
  # Never put email/token in the URL — @ and = break parsing.
  eval "git ${cfg} clone \"https://bitbucket.org/${WS}/${REPO}.git\" \"$DEST\""
}

pull_https() {
  cfg="$(https_git_config)" || return 1
  eval "git ${cfg} -C \"$DEST\" pull --ff-only"
}

if [ -d "${DEST}/.git" ]; then
  echo "bitbucket-clone: already exists, pulling — ${DEST}"
  if try_ssh; then
    pull_ssh
  elif pull_https; then
    :
  else
    echo "bitbucket-clone: pull failed — no SSH key or BITBUCKET credentials" >&2
    exit 1
  fi
  echo "bitbucket-clone: ready at ${DEST}"
  exit 0
fi

mkdir -p "$(dirname "$DEST")"

if try_ssh; then
  clone_ssh
elif clone_https; then
  :
else
  echo "bitbucket-clone: no auth — run setup-host-ssh.sh (mount host ~/.ssh) or set BITBUCKET_USERNAME + BITBUCKET_APP_PASSWORD" >&2
  exit 1
fi

echo "bitbucket-clone: ready at ${DEST}"
