"""Fotopolska.eu (Polska na fotografii) — object-page search, plain HTTP.

The site's own search box POSTs to /nowa/search.php (found in its wspolne_v1.js, checked Dec 2026) and
gets an HTML fragment, 24 rows per page, no browser needed. Each row is a place, street or building page
that holds a photo gallery (modern and archival photos, often old postcards); the adapter returns those
pages with a thumbnail, so kind is "photo" and extra.type says miejscowość / ulica / obiekt. The search
has no date filter, so `years` is ignored (note in references/automation.md). Photos are © their authors:
link only, never copy images.
"""
import html as _html
import re

from portal_common import Hit

BASE = "https://fotopolska.eu"
PORTAL = {
    "id": "fotopolska", "name": "Fotopolska.eu (places, streets, buildings with photo galleries)",
    "kinds": ["photo"], "regions": ["pl"], "needs": "api", "key_env": None,
    "about": "places, streets, buildings; a hit is the page of a place, not one photo",
    "status": "checked Dec 2026: POST /nowa/search.php returns HTML, no wall, ~1 s; no date filter",
    "manual_url": "https://fotopolska.eu/Wyszukiwarka?slowo={q}&co=all",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
}


def _txt(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse(fragment, query):
    hits = []
    for blk in fragment.split('class="Miniatura lazy"')[1:]:
        thumb = re.search(r'data-src="([^"]+)"', blk)
        link = re.search(r'<a href="([^"]+)"', blk)
        kind = re.search(r'class="r11b">([^<]+)<', blk)
        title = re.search(r'<a href="[^"]+" style="font-weight: normal[^>]*>(.*?)</a>(.*?)</td>', blk, re.S)
        if not (link and title):
            continue
        hits.append(Hit(
            portal="fotopolska", query=query, title=_txt(title.group(1)), url=BASE + link.group(1),
            kind="photo", snippet=_txt(title.group(2)), holder="Fotopolska.eu",
            image_url=BASE + thumb.group(1) if thumb and thumb.group(1).startswith("/") else "",
            rights="© authors, link only", extra={"type": _txt(kind.group(1)) if kind else ""}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    out, seen, start = [], set(), 0
    while len(out) < limit and start < 120:
        frag = http.post_form(f"{BASE}/nowa/search.php", {
            "fraza": query, "co": "all", "start": start, "showBar": "false", "zapiszDoBazy": "false",
            "zrodlo": "inne", "gdzie": ""})
        page = parse(frag, query)
        new = [h for h in page if h.url not in seen]
        if not new:
            break
        for h in new:
            seen.add(h.url)
            out.append(h)
        start += 24
    return out[:limit]
