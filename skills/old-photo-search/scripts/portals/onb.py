"""ÖNB Bildarchiv Austria — manual only.

checked Dec 2026: bildarchivaustria.at redirects to a PictureMaxx session app (JavaScript, per-session
tokens, no stable search URL or open API). Not automated; the adapter returns no hits and the runner
shows the one-click link instead. Useful for Habsburg-era photographs (Galicia, Bukovina, Austrian Silesia).
"""
PORTAL = {
    "id": "onb", "name": "ÖNB Bildarchiv Austria (PictureMaxx)", "kinds": ["photo"],
    "regions": ["at", "pl", "cz", "ua"], "needs": "manual", "key_env": None,
    "about": "Austrian National Library pictures",
    "status": "checked Dec 2026: JS/session app, no stable URL or API; user only",
    "manual_url": "https://onb.wg.picturemaxx.com/",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    return []
