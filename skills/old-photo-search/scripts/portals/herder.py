"""Herder-Institut Bildkatalog (Marburg) — photos, postcards, plans and prints of East Central Europe. MANUAL ONLY.

Manual since Dec 2026: robots.txt closes the whole site (`Disallow: /` for `*`) and also names Claude's user
agents, so no automated client may use it. search() makes no request: it raises WallError with the one-click
catalogue URL for the user's own browser.

What the user will find there: strongest on Danzig, East and West Prussia, Silesia, Pomerania, Posen, the Baltic
lands and Bohemia/Moravia; German place names and historic German terms work best (Mazovia and Lublin land have
only a few records). The full-text search is loose: stemming and fuzzy matching mean a rare name such as "Siedlce"
also returns "Siedlung", "Zedlitz" etc., so read the Motiv before trusting a hit. Syntax from the site's help:
`+must -mustnot word* "exact phrase"`. No date filter: read the "Entstehung" field. Images are © Herder-Institut
or the collection owner: link, do not copy.
"""
import urllib.parse

from portal_common import WallError

BASE = "https://bildkatalog.herder-institut.de/bildkatalog"
PORTAL = {
    "id": "herder", "name": "Herder-Institut Bildkatalog (East Central Europe, photos/postcards/plans)",
    "kinds": ["photo"], "regions": ["pl", "de", "cz", "lt", "lv", "ee", "ru"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: robots.txt closes the site to automated clients — user link only",
    "manual_url": "https://bildkatalog.herder-institut.de/bildkatalog/index/index?searchfield_parameter={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    raise WallError(PORTAL["manual_url"].format(q=urllib.parse.quote(query)),
                    "manual portal (robots.txt closes bildkatalog.herder-institut.de to automated clients)")
