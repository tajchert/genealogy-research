"""Bundesarchiv Bilddatenbank (bild.bundesarchiv.de) — German photographs incl. Wehrmacht/ADN/Weimar era.

Plain HTTP GET /dba/de/search/?query=...&yearfrom=..&yearto=.. (checked Dec 2026, no key, ~1-3 s, 660 KB
page). Results are rendered from JSON embedded in each <a data-image-info="..."> tag (24 per page), so
no browser is needed. Many photos are also on Wikimedia Commons ("Bundesarchiv Bild ..." files, CC BY-SA;
see the commons adapter); this one reaches the rest. Coverage of Poland: 1939-45 Wehrmacht propaganda
photos of Polish towns (Bild 101 I) and Weimar/ADN material. Image rights: see "Kostenfrei" in extra.
"""
import html as _html
import json
import re
import urllib.parse

from portal_common import Hit

BASE = "https://bild.bundesarchiv.de"
PORTAL = {
    "id": "bundesarchiv_bild", "name": "Bundesarchiv Bilddatenbank", "kinds": ["photo"],
    "regions": ["de", "pl", "eu"], "needs": "api", "key_env": None,
    "about": "Weimar and 1939-45 Wehrmacht material",
    "status": "checked Dec 2026: plain HTML with embedded JSON, no wall, ~2 s; German-language queries work best",
    "manual_url": "https://bild.bundesarchiv.de/dba/de/search/?query={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}


def _txt(s):
    s = re.sub(r"<br\s*/?>", " ", s or "", flags=re.I)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def parse(page, query):
    hits = []
    for raw in re.findall(r'<a data-image-info="([^"]+)"', page):
        try:
            d = json.loads(_html.unescape(raw))
        except ValueError:
            continue
        sig = d.get("DC5Signatur") or ""
        place = ", ".join(x.get("content", "") for x in (d.get("geowelt") or []) + (d.get("geode") or []))
        photographer = ", ".join(x.get("content", "") for x in d.get("fotografen") or [])
        orig = _txt(d.get("DC5OrigTitel"))
        hits.append(Hit(
            portal="bundesarchiv_bild", query=query, title=_txt(d.get("headline")) or sig or "(untitled)",
            url=f"{BASE}/dba/de/search/?query={urllib.parse.quote(sig or d.get('id', ''))}",
            date=d.get("DC5Datvoll") or d.get("date", ""), kind="photo",
            snippet=" · ".join(x for x in (orig[:200], place) if x), image_url=d.get("imageurl", ""),
            holder="Bundesarchiv" + (f" / {photographer}" if photographer else ""), signature=sig,
            rights="free (Kostenfrei)" if (d.get("DC5Kostenfrei") or "").upper() == "JA" else "see Bundesarchiv terms",
            extra={"id": d.get("id"), "place": place,
                   "bestand": ", ".join(x.get("content", "") for x in d.get("bestand") or [])}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    params = {"query": query, "limit": 24}
    if years and years[0]:
        params["yearfrom"] = years[0]
    if years and years[1]:
        params["yearto"] = years[1]
    page = http.get_text(f"{BASE}/dba/de/search/", params=params)
    return parse(page, query)[:limit]
