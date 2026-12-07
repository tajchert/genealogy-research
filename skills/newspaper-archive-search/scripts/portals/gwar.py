"""GWAR (gwar.mil.ru): Russian Ministry of Defence archive databases (soldiers' award, loss and personnel records of 20th-century wars; contents not verified from here).

Manual only (checked Dec 2026): the TLS handshake stalls from outside Russia, i.e. a geoblock. A geoblock counts as
a wall: no proxy, VPN or header tricks. search() raises WallError with the one-click URL for the user's own browser.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "gwar", "name": "GWAR / gwar.mil.ru (Ministry of Defence archive database)", "kinds": ["newspaper"],
    "regions": ["ru", "pl", "by", "ua"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: TLS handshake stalls from outside Russia (geoblock); open in your own browser",
    "manual_url": "https://gwar.mil.ru/heroes/?last_name={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def compile_query(q):
    """Manual portal: the one-click URL carries the query text (phrases quoted, terms space-joined, first form of
    each name group). The heroes?last_name= pattern is from the site's public form and could not be verified (the host does not answer). Every other feature is left to the user's own form and to post_filter."""
    text = q.raw or " ".join(
        [f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
        + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"last_name": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote(query))
    raise WallError(url, "manual portal (geoblock: no TLS handshake)")
