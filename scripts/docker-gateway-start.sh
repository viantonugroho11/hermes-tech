#!/bin/sh
# Start exactly one foreground gateway per engineering container.
set -eu

PROFILE="${HERMES_PROFILE:?HERMES_PROFILE required}"

mark_stopped() {
  state_file="$1"
  [ -f "$state_file" ] || return 0
  python3 -c "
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

case "${HERMES_GATEWAY_NO_SUPERVISE:-}" in
  1|true|yes|TRUE|YES)
  disable_supervised_gateways
  hermes -p "$PROFILE" gateway stop 2>/dev/null || true
  mark_stopped "/opt/data/profiles/${PROFILE}/gateway_state.json"
  mark_stopped "/opt/data/gateway_state.json"
  exec hermes -p "$PROFILE" gateway run --no-supervise --replace
    ;;
  *)
    exec hermes -p "$PROFILE" gateway run --replace
    ;;
esac
