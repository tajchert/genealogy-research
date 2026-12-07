#!/usr/bin/env bash
# Fail if files shared by the side skills have drifted apart. Edit one copy, then copy it to the other.
#   shared: scripts/portal_common.py, tests/harness.py, tests/test_portal_common.py,
#           and every scripts/portals/*.py (and its tests/test_<id>.py) present in both skills.
set -euo pipefail
cd "$(dirname "$0")/.."
A=skills/old-photo-search
B=skills/newspaper-archive-search
files=(scripts/portal_common.py tests/harness.py tests/test_portal_common.py)
for p in "$A"/scripts/portals/*.py; do
  f=scripts/portals/$(basename "$p")
  [ -f "$B/$f" ] || continue
  files+=("$f")
  t=tests/test_$(basename "$p")
  [ -f "$A/$t" ] && [ -f "$B/$t" ] && files+=("$t")
done
rc=0
for f in "${files[@]}"; do
  if [ ! -f "$A/$f" ] || [ ! -f "$B/$f" ]; then
    echo "MISSING $f (must exist in both $A and $B)"; rc=1
  elif ! cmp -s "$A/$f" "$B/$f"; then
    echo "DIFFERS $f:"; diff -u "$A/$f" "$B/$f" | head -20; rc=1
  fi
done
[ $rc -eq 0 ] && echo "shared files identical (${#files[@]})"
exit $rc
