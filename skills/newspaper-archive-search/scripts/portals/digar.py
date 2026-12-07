"""DIGAR (National Library of Estonia, dea.digar.ee): Estonian, German (Baltic) and Russian periodicals 1675-.

Manual only (checked Dec 2026): dea.digar.ee answers curl and headless Chromium with a Cloudflare
"Just a moment..." challenge, so there is no scripted access. We do not try to get past it: search()
raises WallError with the one-click search URL for the user's own browser.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "digar", "name": "DIGAR / dea.digar.ee (Estonia)", "kinds": ["newspaper"],
    "regions": ["ee", "lv", "ru"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Cloudflare challenge for scripts and headless browsers; open in your own browser",
    "manual_url": "https://dea.digar.ee/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: the one-click URL carries the query text (phrases quoted, terms space-joined, first form of
    each name group); its advanced URL parameters could not be checked behind the Cloudflare challenge (and no
    documentation exists), so every other feature is left to the user's own advanced form / post_filter."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (Cloudflare challenge)")
