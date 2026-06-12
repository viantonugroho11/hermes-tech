#!/bin/sh
# Copy host SSH keys (read-only mount) into paths the hermes user can use for git.
set -eu

SRC="${SSH_MOUNT:-/mnt/host-ssh}"
PROFILE="${HERMES_PROFILE:-}"

install_ssh_dir() {
  dest="$1"
  [ -d "$SRC" ] || return 0

  has_key=false
  for k in id_rsa id_ed25519 id_ecdsa; do
    if [ -f "$SRC/$k" ]; then
      has_key=true
      break
    fi
  done
  $has_key || return 0

  mkdir -p "$dest"
  for f in id_rsa id_ed25519 id_ecdsa config known_hosts; do
    [ -f "$SRC/$f" ] && cp -f "$SRC/$f" "$dest/$f"
  done
  chmod 700 "$dest"
  chmod 600 "$dest"/id_* 2>/dev/null || true
  [ -f "$dest/config" ] && chmod 600 "$dest/config" || true

  if [ ! -f "$dest/known_hosts" ] || ! grep -q bitbucket.org "$dest/known_hosts" 2>/dev/null; then
    ssh-keyscan -t rsa,ecdsa,ed25519 bitbucket.org >> "$dest/known_hosts" 2>/dev/null || true
    chmod 644 "$dest/known_hosts" 2>/dev/null || true
  fi

  if [ "$(id -u)" = "0" ]; then
    chown -R hermes:hermes "$dest"
  fi

  echo "setup-host-ssh: installed keys → ${dest}"
}

install_ssh_dir /opt/data/.ssh

if [ -n "$PROFILE" ]; then
  install_ssh_dir "/opt/data/profiles/${PROFILE}/home/.ssh"
fi
