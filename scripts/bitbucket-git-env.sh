#!/bin/sh
# Source before git operations: . /opt/hermes/bitbucket-git-env.sh
# Sets GIT_SSH_COMMAND when host SSH keys are available.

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

_ssh_dir="$(resolve_ssh_dir)" || return 0
_identity="$(resolve_identity "$_ssh_dir")" || return 0
export GIT_SSH_COMMAND="ssh -i ${_identity} -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o IdentitiesOnly=yes -o UserKnownHostsFile=${_ssh_dir}/known_hosts"
