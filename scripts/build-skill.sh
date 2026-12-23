#!/usr/bin/env bash
# Build dist/<skill>.skill for every folder in skills/: a zip with the skill folder at its root,
# ready to upload in Claude Desktop / claude.ai (Settings → Capabilities → Skills).
# Pass skill names to build only those: ./scripts/build-skill.sh old-photo-search
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p dist
if [ "$#" -gt 0 ]; then names=("$@"); else names=(); for d in skills/*/; do names+=("$(basename "$d")"); done; fi
for name in "${names[@]}"; do
  [ -f "skills/$name/SKILL.md" ] || { echo "No skill: $name" >&2; exit 1; }
  rm -f "dist/$name.skill" "dist/$name.zip"
  (cd skills && zip -qr -X "../dist/$name.skill" "$name" -x '*.DS_Store' -x '*__pycache__*' -x "$name/tests/*" -x '*.portal_cache*' -x "$name/texts/*")
  cp "dist/$name.skill" "dist/$name.zip"
  echo "Built dist/$name.skill (and .zip copy)"
done
