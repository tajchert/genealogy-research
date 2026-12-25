#!/usr/bin/env bash
# Fail if files shared by the side skills have drifted apart. Edit one copy, then copy it to the others.
#   shared by every side skill: scripts/portal_common.py, tests/harness.py, tests/test_portal_common.py;
#   shared where present: any scripts/portals/*.py (and its tests/test_<id>.py) that two or more skills have.
set -euo pipefail
cd "$(dirname "$0")/.."
SKILLS=(skills/newspaper-archive-search skills/old-photo-search skills/digital-library-search)
rc=0; n=0
same() {  # same <file> <required: 1|0>: compare every copy with the first one found
  local ref="" s
  for s in "${SKILLS[@]}"; do
    if [ ! -f "$s/$1" ]; then
      if [ "$2" = 1 ]; then echo "MISSING $s/$1"; rc=1; fi
      continue
    fi
    if [ -z "$ref" ]; then ref="$s/$1"; continue; fi
    n=$((n + 1))
    if ! cmp -s "$ref" "$s/$1"; then echo "DIFFERS $1:"; diff -u "$ref" "$s/$1" | head -20 || true; rc=1; fi
  done
}
for f in scripts/portal_common.py tests/harness.py tests/test_portal_common.py; do same "$f" 1; done
for f in $(for s in "${SKILLS[@]}"; do (cd "$s" && ls scripts/portals/*.py 2>/dev/null || true); done | sort -u); do
  same "$f" 0
  same "tests/test_$(basename "$f")" 0
done
[ $rc -eq 0 ] && echo "shared files identical ($n copies compared)"
exit $rc
