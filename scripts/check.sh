#!/usr/bin/env bash
# Every offline check in one go (about 30 s): skill files, shared copies, script smoke test, catalogue, unit tests.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 scripts/check-skills.py
./scripts/check-shared.sh
for f in skills/*/scripts/*.py; do python3 "$f" --help > /dev/null || { echo "FAIL $f"; exit 1; }; done
python3 skills/genealogy-research/scripts/record_sources.py --validate
for d in skills/*/tests; do echo "== $d"; python3 -m unittest discover -s "$d"; done
