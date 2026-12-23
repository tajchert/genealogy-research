"""British Newspaper Archive: the main British and Irish newspaper collection (paid; also inside Findmypast).

Manual only (checked Dec 2026): scripts get a "Security Check" page, so the search URL was not seen working.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "gb_bna", "name": "British Newspaper Archive (paid)", "kinds": ["newspaper"],
    "regions": ["gb", "ie"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: security check for scripts; reading pages needs a paid account",
    "manual_url": "https://www.britishnewspaperarchive.co.uk/search/results?basicsearch={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: only the text goes into the one-click URL (first form of each name group); set dates and
    other filters in the site's own form."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [f'"{g[0]}"' if " " in g[0] else g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts]
        + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text, safe=""))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        url = compile_query(q)["url"]
    else:
        text = query if not place or place.lower() in query.lower() else f"{query} {place}"
        url = PORTAL["manual_url"].format(q=urllib.parse.quote(text, safe=""))
    raise WallError(url, "manual portal (paid site with a security check)")
