#!/usr/bin/env python3
"""Run old-photo searches on the portals that allow automation and print one merged, numbered hit list.

Each portal adapter (scripts/portals/*.py) runs in its own thread, politely paced (>=1 s per host),
with retries on slow portals (timeout 90 s, 3 retries with backoff). Bot walls are never bypassed:
the portal stops and you get a one-click URL for the user. Portals that need a browser are skipped
unless Playwright is installed (pip install playwright && python -m playwright install chromium).

Examples:
  photo_search.py --place "Siedlce" --years 1900-1939
  photo_search.py --place "Siedlce" --alt "Седлец,Sedlez" --portals polona --md hits.md --json hits.jsonl
  photo_search.py --query "Siedlce ratusz" --findings findings.json
  photo_search.py --list
  photo_search.py --place Siedlce --offline          # replay test fixtures, no network

Output: per-portal status lines (`polona: 24 hits`, `nac: WALL → open <url>`,
`anno: error after 4 tries (slow) → <url>`, `fotopolska: skipped (needs browser)`), then the table.
Photos and postcards are listed first; maps, plans and documents (kind `other`) come after.
--patient waits longer for slow portals (per-request timeout and slow-library grace 300 s).
Exit code 0 if any portal ran, 1 if none could. Standard library only.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import portal_common as pc  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--place", help="place name (modern form)")
    ap.add_argument("--alt", default="", help="comma list of other name forms (German, Russian, Yiddish…)")
    ap.add_argument("--query", help="free-text query (used instead of the place forms)")
    ap.add_argument("--max-queries", type=int, default=3, help="max queries per portal (default 3)")
    pc.add_common_args(ap)
    a = ap.parse_args(argv)
    portals = pc.select_portals("photo", a.portals)
    if a.list:
        pc.print_portal_list(portals)
        return 0
    if not (a.place or a.query):
        ap.error("give --place or --query")
    years = pc.parse_years(a.years)
    forms = [a.query] if a.query else [a.place] + [x.strip() for x in a.alt.split(",") if x.strip()]
    forms = list(dict.fromkeys(forms))[: a.max_queries]

    with pc.make_http(a) as http:
        hits, statuses = pc.run_portals(http, portals, lambda mod: forms, years=years, place=a.place,
                                        limit=a.limit, mode="photo")
    hits = pc.sort_photos_first(hits)     # photos and postcards before maps, plans and documents
    ran = [s for s in statuses.values() if s["state"] in ("ok", "none")]
    print()
    print(pc.write_outputs(hits, a.json, a.md) if hits else "No hits.")
    if a.findings:
        params = f"years {a.years or 'any'}; place {a.place or '-'}; limit {a.limit}"
        pc.append_findings(a.findings, pc.findings_log_entries(
            statuses, params, "photo_search.py", question=f"photos of {a.place or a.query}"))
        print(f"Logged {sum(len(s['queries']) for s in statuses.values())} queries to {a.findings}")
    return 0 if ran else 1


if __name__ == "__main__":
    sys.exit(main())
