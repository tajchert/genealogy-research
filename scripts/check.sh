#!/usr/bin/env bash
# Every offline check (about 5 s): skill files, shared copies, generated tables, stores that contradict each other, script smoke test, catalogue, unit tests.
# The parts don't depend on each other and run at the same time; a failing part prints its whole output.
set -uo pipefail
cd "$(dirname "$0")/.."
logs=$(mktemp -d); trap 'rm -rf "$logs"' EXIT
names=(); pids=()
part() { local n=$1; shift; "$@" > "$logs/$n" 2>&1 & names+=("$n"); pids+=($!); }
smoke() { local f rc=0; for f in skills/*/scripts/*.py; do python3 "$f" --help > /dev/null || { echo "FAIL $f"; rc=1; }; done; return $rc; }

part skill-files python3 scripts/check-skills.py
part shared-copies ./scripts/check-shared.sh
part smoke smoke
part tables python3 scripts/gen-tables.py --check
part stores python3 scripts/check-stores.py
part catalogue python3 skills/genealogy-research/scripts/record_sources.py --validate
for d in skills/*/tests scripts/tests; do part "tests-$(basename "$(dirname "$d")")" python3 -m unittest discover -s "$d"; done

rc=0
for i in "${!pids[@]}"; do
  if wait "${pids[$i]}"; then echo "ok    ${names[$i]}  $(grep -E '^Ran [0-9]+ tests' "$logs/${names[$i]}" || true)"
  else rc=1; echo "FAIL  ${names[$i]}"; cat "$logs/${names[$i]}"; fi
done
exit $rc
