"""JPress (National Library of Israel): historical Jewish press, Polish/Yiddish/Hebrew/German titles.

Manual only (checked Dec 2026): the site answers scripts with a Cloudflare "Attention Required" block, so
there is no scripted access. We do not try to get past it: search() raises WallError with the search URL
for the user's own browser.
"""
import urllib.parse

from portal_common import WallError

PORTAL = {
    "id": "jpress", "name": "JPress (National Library of Israel)", "kinds": ["newspaper"],
    "regions": ["il", "pl", "ua", "by", "lt"], "needs": "manual", "key_env": None,
    "status": "checked Dec 2026: Cloudflare block for scripts; open in your own browser",
    "manual_url": "https://www.nli.org.il/en/newspapers/jpress?query={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    raise WallError(PORTAL["manual_url"].format(q=urllib.parse.quote(query)), "manual portal (Cloudflare block)")
