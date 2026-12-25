"""Offline test harness for portal adapters (identical in both skills; check-shared.sh enforces it).

Fixtures are saved real responses: tests/fixtures/<portal>/<request-hash>.json. Record them with the
runner, using exactly the arguments your test will pass to search() / fetch_text():

  photo_search.py --place Siedlce --years 1900-1939 --limit 3 --portals <id> --record tests/fixtures
  newspaper_search.py --query '"Jana Kowalskiego"' --place Siedlce --years 1900-1939 --limit 3 \
      --portals <id> --fetch-text 1 --record tests/fixtures

(the runner calls search(http, query, years=(1900, 1939), place=..., limit=3, mode="photo"|"newspaper")).
Then in a test:

  from harness import offline_http, portal
  hits = portal("polona").search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3,
                                 mode="photo")

A request without a fixture raises portal_common.OfflineMiss, so a test never touches the network.
Keep fixtures small (--limit 3) and never commit personal data.
Run: python3 -m unittest discover -s skills/<skill>/tests
"""
import os
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(TESTS), "scripts")
FIXTURES = os.path.join(TESTS, "fixtures")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import portal_common as pc  # noqa: E402


def offline_http(fixtures_dir=FIXTURES):
    return pc.Http(offline=True, fixtures_dir=fixtures_dir, min_interval=0, backoff=(0, 0, 0))


def portal(pid):
    mods = pc.load_portals(None)
    if pid not in mods:
        raise KeyError(f"portal {pid} not found in {SCRIPTS}/portals (have: {', '.join(mods)})")
    return mods[pid]
