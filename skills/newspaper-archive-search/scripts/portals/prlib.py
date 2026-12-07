"""Presidential Library (prlib.ru, St Petersburg): digitised Russian books, periodicals, maps, adres-kalendari.

Manual only (checked Dec 2026): every /search request is redirected to /challenge-ru.html ("Проверка безопасности",
a JavaScript browser check) before any result is served. We do not run it or try to get past it: search() raises
WallError with the search URL for the user's own browser. The home page itself loads (200, ~4 s).
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "prlib", "name": "Presidential Library (prlib.ru)", "kinds": ["newspaper"],
    "regions": ["ru", "by", "ua", "pl"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: search sits behind a JS 'security check' page (challenge-ru.html); open in your own browser",
    "manual_url": "https://www.prlib.ru/search?key={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: the one-click URL carries the query text (phrases quoted, terms space-joined, first form of
    each name group). The /search?key= pattern comes from the site's own form field and could not be verified behind the check page. Every other feature is left to the user's own form and to post_filter."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"key": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (browser security check)")
