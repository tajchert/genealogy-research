"""USHMM Collections (United States Holocaust Memorial Museum) — photographs. MANUAL ONLY.

Manual since Dec 2026: robots.txt allows automated clients only under /search/catalog/ (single records), not the
search pages, so search() makes no request: it raises WallError with the one-click search URL for the user's own
browser.

What the user will find there: Blacklight search; records mix photographs, documents, oral histories and
archival collections, so tell the user to keep only the ones typed Photograph. Facet URLs (?f[...]=) are refused
with HTTP 418 by the site's firewall even in a browser: use the plain query. Many images are rights-restricted:
link and credit only.
"""
import urllib.parse

from portal_common import WallError

BASE = "https://collections.ushmm.org"
PORTAL = {
    "id": "ushmm", "name": "USHMM Collections (Holocaust-era photographs)", "kinds": ["photo"],
    "regions": ["pl", "eu", "world"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: robots.txt closes the search pages to automated clients — user link only",
    "manual_url": "https://collections.ushmm.org/search/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}


def search(http, query, *, years=None, place=None, limit=20):
    raise WallError(PORTAL["manual_url"].format(q=urllib.parse.quote(query)),
                    "manual portal (robots.txt closes collections.ushmm.org search pages to automated clients)")
