"""BCU Cluj-Napoca digital library (dspace.bcucluj.ro): Transylvanian and Bukovinian periodicals, Romanian,
Hungarian and German (e.g. Unirea, Uj Kelet, Monitorul Bucovinei), full-text search.

Manual only (checked Dec 2026): scripts get HTTP 403 on /simple-search (robots.txt also closes it for `*`), so
search() raises WallError. Seen working in a browser: /simple-search?query=Kowalski, 51 results with issue date
and title, sortable by issue date, up to 100 per page. Phrase and boolean syntax were not tested.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "bcucluj", "name": "BCU Cluj digital library (Romania, Transylvania)", "kinds": ["newspaper"],
    "regions": ["ro"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: full-text search works in a browser only (scripts get HTTP 403)",
    "manual_url": "https://dspace.bcucluj.ro/simple-search?query={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
}


def compile_query(q):
    """The one-click URL carries the words; nothing else of the site's search was tested."""
    words = list(q.all) + list(q.phrases) + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts]
    text = q.raw or " ".join(words + ([q.place] if q.place else []))
    return {"query": text, "params": {"query": text}, "unsupported": sorted(query_features(q), key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote_plus(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].format(q=urllib.parse.quote_plus(query))
    raise WallError(url, "manual portal (scripts are refused)")
