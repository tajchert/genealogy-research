#!/usr/bin/env python3
"""Registry of Polish digital libraries: reads assets/libraries.json.

  load()                       every row (a list of dicts), sorted by id
  select(spec, ...)            rows for a run: spec "all"/None, or a comma list (or a list) of library ids
  get(id)                      one row; follows "merged" rows to their successor
  is_usable(row)               can the scripts query it (status ok, slow or moved = its url is the new address; robots.txt
                               closed neither to all nor to AI agents). A dLibra library with status wall counts too:
                               these walls come and go, so it is asked, and left alone when the wall shows
  why_unusable(row)            short reason for the user, "" when usable

Naming a library by id returns its row even when it is not usable, so the caller can show the reason and the link.
Not run directly; `python3 registry.py --help` prints this text.
"""
import argparse
import difflib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from portal_common import fold  # noqa: E402

PATH = os.path.join(os.path.dirname(HERE), "assets", "libraries.json")
USABLE = ("ok", "slow", "moved")       # moved: "url" already holds the new, working address
_REASONS = {"wall": "bot wall", "login": "login needed", "robots_closed": "robots.txt closes the site",
            "tls_error": "TLS certificate error", "merged": "merged into another library",
            "dead": "dead"}
_ROBOTS = {"closed": _REASONS["robots_closed"], "names_ai": "robots.txt excludes AI agents"}
_cache = {}


def load(path=None):
    """All rows. Raises FileNotFoundError / ValueError when the file is missing or broken."""
    path = path or PATH
    key = (path, os.path.getmtime(path))
    if key not in _cache:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rows = data["libraries"] if isinstance(data, dict) else data
        _cache.clear()
        _cache[key] = sorted(rows, key=lambda r: r["id"])
    return [dict(r) for r in _cache[key]]


def _asked(row):
    return row.get("status") in USABLE or (row.get("status") == "wall" and (row.get("platform") or "").startswith("dlibra"))


def is_usable(row):
    return _asked(row) and row.get("robots") not in _ROBOTS


def why_unusable(row):
    if _asked(row):
        return _ROBOTS.get(row.get("robots"), "")
    return _REASONS.get(row.get("status"), str(row.get("status") or "unknown status"))


def _follow(row, by_id):
    seen = set()
    while row.get("status") == "merged" and row.get("successor") in by_id and row["id"] not in seen:
        seen.add(row["id"])
        row = by_id[row["successor"]]
    return row


def _unknown(ids, rows):
    """'plock (did you mean plocka_bc?)' for every id the registry does not have."""
    def close(want):
        words = [w[:5] for w in re.split(r"[\W_]+", fold(want)) if len(w) > 3]

        def score(r):
            text = fold(f"{r['id']} {r.get('name') or ''}")
            alike = difflib.SequenceMatcher(None, fold(want), fold(r["id"])).ratio()
            return max(alike, sum(w in text for w in words) / len(words) if words else 0), alike, r["id"]
        best = sorted((score(r) for r in rows if r.get("status") not in ("dead", "merged")), reverse=True)[:3]
        good = [i for s, _, i in best if s >= 0.7]
        return f"{want} (did you mean {' or '.join(good)}?)" if good else want
    return ", ".join(map(close, ids))


def get(lib_id):
    by_id = {r["id"]: r for r in load()}
    if lib_id not in by_id:
        raise ValueError(f"unknown library id: {_unknown([lib_id], by_id.values())}")
    return _follow(by_id[lib_id], by_id)


def _as_list(v):
    if v is None:
        return []
    return [x.strip() for x in v.split(",") if x.strip()] if isinstance(v, str) else list(v)


def select(spec=None, *, platform=None, region=None, content=None, min_genealogy=0, usable=True):
    """Rows matching every given filter. platform, region and content take one value, a comma list or a list
    (any of them matches); region ignores case and Polish letters ("lodzkie" = "łódzkie")."""
    rows = load()
    ids = [] if spec in (None, "", "all") else _as_list(spec)
    if ids and ids != ["all"]:
        by_id = {r["id"]: r for r in rows}
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise ValueError(f"unknown library id(s): {_unknown(missing, rows)}")
        rows = list({r["id"]: r for r in (_follow(by_id[i], by_id) for i in ids)}.values())
        usable, min_genealogy = False, 0
    plats, regs, cont = _as_list(platform), {fold(x) for x in _as_list(region)}, set(_as_list(content))
    return [r for r in rows
            if (not usable or is_usable(r))
            and (not plats or r.get("platform") in plats)
            and (not regs or fold(r.get("region") or "") in regs)
            and (not cont or cont & set(r.get("content") or []))
            and (r.get("genealogy") or 0) >= min_genealogy]


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
