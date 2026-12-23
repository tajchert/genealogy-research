"""National and University Library in Zagreb (NSK): digitised Croatian newspapers (digitalna.nsk.hr, the older
"Stare hrvatske novine" at dnc.nsk.hr).

Manual only (checked Dec 2026): digitalna.nsk.hr answers scripts and the browser with a Cloudflare "Just a
moment..." bot check, and dnc.nsk.hr did not connect at all. We do not try to get past it: search() raises
WallError with the home page; the address of a search there was NOT seen, so type the words yourself.
Scripted substitutes with Croatian material: pretraziva (Serbia) and dlib_si (Slovenia).
"""
from portal_common import FEATURES, WallError, query_features

URL = "https://digitalna.nsk.hr/"
PORTAL = {
    "id": "nsk_hr", "name": "NSK Zagreb digital library (Croatia)", "kinds": ["newspaper"],
    "regions": ["hr", "ba"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Cloudflare bot check; open in your own browser and type the search",
    "manual_url": URL,
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
}


def compile_query(q):
    """Words to type by hand; no feature of the site's search could be checked, so all are reported."""
    words = list(q.all) + list(q.phrases) + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts]
    text = q.raw or " ".join(words + ([q.place] if q.place else []))
    return {"query": text, "params": {}, "unsupported": sorted(query_features(q), key=FEATURES.index), "url": URL}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    raise WallError(URL, "manual portal (Cloudflare bot check); type the words in the site's search box")
