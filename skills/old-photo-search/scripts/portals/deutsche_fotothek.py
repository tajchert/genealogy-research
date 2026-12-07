"""Deutsche Fotothek (SLUB Dresden) — photographs, mostly Saxony/Germany, some Silesia/Central Europe. MANUAL ONLY.

Manual since Dec 2026: robots.txt closes the whole site (`Disallow: /` for `*`) to automated clients.
search() makes no request: it raises WallError with the one-click free-text URL for the user's own browser.

What the user will find there: GET /gallery/freitext/<terms> lists 25 items per page, each with a thumbnail and a
one-line "creator: title, date". No date filter on the free-text page (read the date in the item text). Use
German terms and old German place names. Images are mostly CC BY-SA / public domain: see the record page.
"""
import urllib.parse

from portal_common import WallError

BASE = "https://www.deutschefotothek.de"
PORTAL = {
    "id": "deutsche_fotothek", "name": "Deutsche Fotothek (SLUB Dresden)", "kinds": ["photo"],
    "regions": ["de", "cz", "pl"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: robots.txt closes the site to automated clients — user link only",
    "manual_url": "https://www.deutschefotothek.de/gallery/freitext/{q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    url = PORTAL["manual_url"].format(q=urllib.parse.quote(query.replace(" ", "+"), safe="+*"))
    raise WallError(url, "manual portal (robots.txt closes deutschefotothek.de to automated clients)")
