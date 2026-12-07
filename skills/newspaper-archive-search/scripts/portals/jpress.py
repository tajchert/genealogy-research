"""JPress (National Library of Israel): historical Jewish press, Polish/Yiddish/Hebrew/German titles.

Manual only (checked Dec 2026): the site answers scripts with a Cloudflare "Attention Required" block, so
there is no scripted access. We do not try to get past it: search() raises WallError with the search URL
for the user's own browser.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "jpress", "name": "JPress (National Library of Israel)", "kinds": ["newspaper"],
    "regions": ["il", "pl", "ua", "by", "lt"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Cloudflare block for scripts; open in your own browser",
    "manual_url": "https://www.nli.org.il/en/newspapers/jpress?query={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: the URL carries the query text only (phrases quoted, first form of each name group).
    JPress's own search-form parameters are undocumented and the site blocks scripts, so they were not
    verified; other features are left to the user's own form / post_filter."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"query": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (Cloudflare block)")
