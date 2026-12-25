"""Deutsche Fotothek (SLUB Dresden) — photographs, mostly Saxony/Germany, some Silesia/Central Europe.

GET /gallery/freitext/<terms> returns server-rendered HTML (25 items per page; checked Dec 2026, no key,
no wall, ~1-2 s). Each item has a thumbnail and a one-line "creator: title, date". No date filter on the
free-text page, so `years` is applied to the date shown in the item text. Use German terms and old German
place names. Images are mostly CC BY-SA / public domain: see the record page.
"""
import html as _html
import re
import urllib.parse

from portal_common import Hit

BASE = "https://www.deutschefotothek.de"
PORTAL = {
    "id": "deutsche_fotothek", "name": "Deutsche Fotothek (SLUB Dresden)", "kinds": ["photo"],
    "regions": ["de", "cz", "pl"], "needs": "api", "robots": "closed", "key_env": None,
    "about": "Saxon photo library",
    "status": "robots.txt closes the site (checked Dec 2026): manual unless --robots ignore. checked Dec 2026: server-rendered HTML, no wall, ~2 s; German terms",
    "manual_url": "https://www.deutschefotothek.de/gallery/freitext/{q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 3},
}


def _txt(s):
    s = _html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def _in_years(text, years):
    if not years or not (years[0] or years[1]):
        return True
    ys = [int(x) for x in re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", text or "")]
    return not ys or (min(ys) <= (years[1] or 9999) and max(ys) >= (years[0] or 0))


def parse(page, query):
    hits = []
    for blk in page.split('data-resultlist-item="')[1:]:
        link = re.search(r'<p class="description">\s*<a href="([^"]+)"', blk) or re.search(
            r'<a href="(https://www\.deutschefotothek\.de/documents/obj/[^"]+)"', blk)
        desc = re.search(r'<p class="description">(.*?)</p>', blk, re.S)
        thumb = re.search(r'<img[^>]+src="([^"]+)"', blk)
        if not (link and desc):
            continue
        text = _txt(desc.group(1))
        parts = [p.strip() for p in re.sub(r"\s+:\s+", ": ", text).split(": ", 1)]
        creator, rest = (parts[0], parts[1]) if len(parts) == 2 else ("", text)
        date = (re.findall(r"\b(?:1[0-9]{3}|20[0-9]{2})(?:\s*[-–/]\s*(?:1[0-9]{3}|20[0-9]{2}))?\b", rest) or [""])[-1]
        hits.append(Hit(
            portal="deutsche_fotothek", query=query, title=rest, url=link.group(1).split("?")[0],
            date=date, kind="photo", image_url=thumb.group(1) if thumb else "",
            holder="Deutsche Fotothek" + (f" / {creator}" if creator else ""),
            rights="see record page", extra={"creator": creator}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    page = http.get_text(f"{BASE}/gallery/freitext/" + urllib.parse.quote(query.replace(" ", "+"), safe="+*"))
    return [h for h in parse(page, query) if _in_years(h.title, years)][:limit]
