"""Hungaricana (library.hungaricana.hu, Hungarian Library of Hungaricana / Arcanum partners): Hungarian press,
address books and yearbooks, incl. Upper Hungary (Slovakia), Transylvania, Galicia-adjacent Carpathian regions.

Manual only (checked Dec 2026): every request from a script, including the start page, gets HTTP 403 (a 118-byte
"Forbidden" reply). We do not try to get around it: search() raises WallError with the one-click search URL for the
user's own browser. The URL form (/hu/search/results/?query=) follows the site's search page and could not be tested;
if it fails, use the search box at https://library.hungaricana.hu/. Austro-Hungarian army loss lists 1914-1919 are
also in ANNO (`--portals anno --title Verlustliste`), which is scriptable.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "hungaricana", "name": "Hungaricana Library (Hungary)", "kinds": ["newspaper"],
    "regions": ["hu", "sk", "ro", "rs", "ua", "at"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: HTTP 403 for scripts, even the start page; open in your own browser",
    "manual_url": "https://library.hungaricana.hu/hu/search/results/?query={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """One-click URL with the query text (phrases quoted, first form of each name group); the site's advanced
    parameters could not be checked behind the 403, so every other feature is left to the user."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"query": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (HTTP 403 for scripts)")
