#!/bin/sh
# Prevent s6 from auto-starting profile gateways when CMD uses --no-supervise.
# 01a runs BEFORE 02-reconcile-profiles; 03a runs AFTER reconcile.
set -eu

HERMES_HOME="${HERMES_HOME:-/opt/data}"
MARKER="/tmp/hermes-gateway-no-supervise"

case "${HERMES_GATEWAY_NO_SUPERVISE:-}" in
  1|true|yes|TRUE|YES) ;;
  *)
    exit 0
    ;;
esac

script_name="$(basename "$0")"

mark_stopped() {
  state_file="$1"
  [ -f "$state_file" ] || return 0
  /opt/hermes/.venv/bin/python3 -c "
import json, sys
p = sys.argv[1]
try:
    with open(p) as f:
        j = json.load(f)
except Exception:
    j = {}
j['gateway_state'] = 'stopped'
j['exit_reason'] = 'HERMES_GATEWAY_NO_SUPERVISE'
with open(p, 'w') as f:
    json.dump(j, f, indent=2)
    f.write('\n')
" "$state_file" 2>/dev/null || rm -f "$state_file"
}

disable_supervised_gateways() {
  for svc in /run/service/gateway-*; do
    [ -d "$svc" ] || continue
    s6-svc -d "$svc" 2>/dev/null || true
  done
}

mkdir -p "${HERMES_HOME}/profiles"
chown -R hermes:hermes "${HERMES_HOME}" 2>/dev/null || true

case "$script_name" in
  01a-gateway-no-supervise)
    mark_stopped "${HERMES_HOME}/gateway_state.json"
    for profile_dir in "${HERMES_HOME}/profiles"/*/; do
      [ -d "$profile_dir" ] || continue
      mark_stopped "${profile_dir}gateway_state.json"
    done
    touch "$MARKER"
    echo "cont-init: marked gateway states stopped (before reconcile)"
    ;;
  03a-gateway-no-supervise)
    [ -f "$MARKER" ] || exit 0
    disable_supervised_gateways
    echo "cont-init: disabled supervised gateway services (after reconcile)"
    ;;
  *)
    echo "cont-init: unknown hook $script_name" >&2
    exit 1
    ;;
esac
