"""Hemeroteca Municipal de Lisboa: digitised Portuguese periodicals. Scripts get a Cloudflare check (403), checked Dec 2026.
Not verified in a browser; no full-text search is known.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "hemeroteca_lisboa",
    "name": "Hemeroteca Digital de Lisboa (Portugal)",
    "kinds": ["newspaper"],
    "regions": ['pt'],
    "needs": "manual",
    "key_env": None,
    "status": "checked Dec 2026: Cloudflare check for scripts; browse titles and years by hand",
    "manual_url": "https://hemerotecadigital.cm-lisboa.pt/",
    "syntax": {"or": "", "wildcard": "", "phrase": '"{}"', "max_terms": 6},
    "capabilities": set(),
}


def compile_query(q):
    text = q.raw or " ".join([f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
                             + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts]
                             + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].replace("{q}", urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].replace("{q}", urllib.parse.quote(query))
    raise WallError(url, "manual portal (Cloudflare check); browse by title and year")
