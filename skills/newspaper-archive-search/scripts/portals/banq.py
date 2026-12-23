"""BAnQ numerique (Bibliotheque et Archives nationales du Quebec): Quebec newspapers and periodicals.

Manual only (checked Dec 2026): the home page answers, but search and detail pages show a Radware bot page to
scripts. We do not try to get past it: search() raises WallError with the one-click URL for the user's own
browser. The search URL has not been seen working from here.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "banq", "name": "BAnQ numerique (Quebec)", "kinds": ["newspaper"], "regions": ["ca"],
    "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Radware bot page for scripts; open in your own browser; "
              "manual URL not seen working",
    "manual_url": "https://numerique.banq.qc.ca/patrimoine/recherche?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """The one-click URL carries only the words (phrases quoted, first form of each OR group)."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [f'"{g[0]}"' if " " in g[0] else g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (Radware bot page)")
