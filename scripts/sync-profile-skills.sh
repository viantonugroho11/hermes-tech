#!/bin/sh
# Sync repo skills/ into Hermes profile so /skill-name slash commands work.
set -eu

PROFILE="${HERMES_PROFILE:?HERMES_PROFILE required}"
SRC="${ENGINEERING_SKILLS_SRC:-/home/hermes/.hermes/skills}"
DEST="/opt/data/profiles/${PROFILE}/skills/engineering"

if [ ! -d "$SRC" ]; then
  echo "sync-profile-skills: source not found: $SRC" >&2
  exit 0
fi

mkdir -p "$DEST"

# Copy each skill directory (flat layout in repo skills/)
for skill_dir in "$SRC"/*/; do
  [ -d "$skill_dir" ] || continue
  [ -f "${skill_dir}SKILL.md" ] || continue
  name=$(basename "$skill_dir")
  rm -rf "${DEST}/${name}"
  cp -r "$skill_dir" "${DEST}/${name}"
done

echo "sync-profile-skills: synced $(ls -1 "$DEST" 2>/dev/null | wc -l | tr -d ' ') skills to ${DEST}"
