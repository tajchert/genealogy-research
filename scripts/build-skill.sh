#!/usr/bin/env bash
# Build dist/genealogy-research.skill: a zip with the skill folder at its root,
# ready to upload in Claude Desktop / claude.ai (Settings → Capabilities → Skills).
set -euo pipefail
cd "$(dirname "$0")/.."
name=genealogy-research
mkdir -p dist
rm -f "dist/$name.skill" "dist/$name.zip"
(cd skills && zip -qr -X "../dist/$name.skill" "$name" -x '*.DS_Store' -x '*__pycache__*')
cp "dist/$name.skill" "dist/$name.zip"
echo "Built dist/$name.skill (and .zip copy)"
