"""NEB (rusneb.ru, Russian State Library project): digitised Russian books, periodicals, dissertations, full-text search.

Manual only (checked Dec 2026): scripts get a 403 page asking to turn off the VPN (geoblock). A geoblock counts as a
wall: no proxy, VPN or header tricks. search() raises WallError with the one-click URL for the user's own browser.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "rusneb", "name": "NEB / rusneb.ru (National Electronic Library)", "kinds": ["newspaper"],
    "regions": ["ru", "by", "ua", "pl"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: 403 'turn off your VPN' geoblock page for scripts; open in your own browser",
    "manual_url": "https://rusneb.ru/search/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: the one-click URL carries the query text (phrases quoted, terms space-joined, first form of
    each name group). The /search/?q= pattern is the site's documented search URL; the geoblock page prevented checking its filters. Every other feature is left to the user's own form and to post_filter."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (geoblock: 403 VPN page)")
