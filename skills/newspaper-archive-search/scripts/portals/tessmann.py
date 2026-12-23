"""Dr. Friedrich Tessmann library, Bolzano: South Tyrolean newspapers. Scripts get a Bunny Shield check (403), and robots.txt bars Claude-SearchBot, checked Dec 2026.
The search page address comes from a web search and was not opened.
"""
import urllib.parse

from portal_common import FEATURES, WallError, query_features

PORTAL = {
    "id": "tessmann",
    "name": "Tessmann digital (South Tyrol newspapers)",
    "kinds": ["newspaper"],
    "regions": ['it', 'at'],
    "needs": "manual",
    "key_env": None,
    "status": "checked Dec 2026: robots.txt bars Claude-SearchBot and scripts get a bot check; user opens it by hand",
    "manual_url": "https://digital.tessmann.it/tessmannDigital/Zeitungsarchiv/Suche",
    "syntax": {"or": "", "wildcard": "", "phrase": '"{}"', "max_terms": 6},
    "capabilities": set(),
}


def compile_query(q):
    text = q.raw or " ".join([f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
                             + [g[0] for g in q.any if g] + [t for ts, _ in q.near for t in ts]
                             + ([q.place] if q.place else []))
    uns = query_features(q) - {"phrase"}
    return {"query": text, "params": {"q": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].replace("{q}", urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    url = compile_query(q)["url"] if q is not None else PORTAL["manual_url"].replace("{q}", urllib.parse.quote(query))
    raise WallError(url, "manual portal (bot check); type the query on the page")
