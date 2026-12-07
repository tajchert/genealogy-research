"""DIGAR (National Library of Estonia, dea.digar.ee): Estonian, German (Baltic) and Russian periodicals 1675-.

Manual only (checked Dec 2026): dea.digar.ee answers curl and headless Chromium with a Cloudflare
"Just a moment..." challenge, so there is no scripted access. We do not try to get past it: search()
raises WallError with the one-click search URL for the user's own browser.
"""
import urllib.parse

from portal_common import WallError

PORTAL = {
    "id": "digar", "name": "DIGAR / dea.digar.ee (Estonia)", "kinds": ["newspaper"],
    "regions": ["ee", "lv", "ru"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Cloudflare challenge for scripts and headless browsers; open in your own browser",
    "manual_url": "https://dea.digar.ee/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    raise WallError(PORTAL["manual_url"].format(q=urllib.parse.quote(query)), "manual portal (Cloudflare challenge)")
