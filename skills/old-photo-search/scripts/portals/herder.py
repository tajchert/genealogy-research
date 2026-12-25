"""Herder-Institut Bildkatalog (Marburg) — photos, postcards, plans and prints of East Central Europe.

Plain server-rendered HTML (checked Dec 2026, no key, no wall, ~0.3 s): the catalogue's own search box posts
`searchfield_parameter`; the same parameter works on GET with `newperspective=list` and `offsetpage=N`
(40 records per page), so no session or browser is needed. Strongest on Danzig, East and West Prussia, Silesia,
Pomerania, Posen, the Baltic lands and Bohemia/Moravia; German place names and historic German terms work best
(Mazovia and Lublin land have only a few records). The full-text search is loose: stemming and fuzzy matching
mean a rare name such as "Siedlce" also returns "Siedlung", "Zedlitz" etc., so read the Motiv before trusting a
hit. Syntax from the site's help: `+must -mustnot word* "exact phrase"`.
Bot protection: the site runs Anubis, which challenges clients that claim to be a browser ("Mozilla/…" User-Agent,
like the shared Http default) and lets plain tool user agents through (checked Dec 2026). This adapter therefore
identifies itself honestly as a tool (UA below, no browser token). It never solves or works around a challenge:
if a "Making sure you're not a bot" page still comes back, WallError hands the user the manual link.
The catalogue has no date filter in the URL: `years` is applied to the "Entstehung" field (records without a
parseable year are kept). Images are © Herder-Institut or the collection owner: link, do not copy.
"""
import html as _html
import re

from portal_common import Hit, WallError

BASE = "https://bildkatalog.herder-institut.de/bildkatalog"
PAGE = 40
TOOL_UA = "genealogy-research-skill/1.0 (polite research tool; no browser)"
PORTAL = {
    "id": "herder", "name": "Herder-Institut Bildkatalog (East Central Europe, photos/postcards/plans)",
    "kinds": ["photo"], "regions": ["pl", "de", "cz", "lt", "lv", "ee", "ru"], "needs": "api", "robots": "closed", "key_env": None,
    "about": "Danzig, Prussia, Silesia, Pomerania, Posen, Baltic, Bohemia",
    "status": "robots.txt closes the site (checked Dec 2026): manual unless --robots ignore. checked Dec 2026: plain HTML GET, ~0.3 s, 40 per page; fuzzy full text; no date filter",
    "manual_url": "https://bildkatalog.herder-institut.de/bildkatalog/index/index?searchfield_parameter={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 3},
}


def _txt(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _years_of(date):
    return [int(x) for x in re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", date or "")]


def _in_years(date, years):
    if not years or not (years[0] or years[1]):
        return True
    ys = _years_of(date)
    return not ys or (min(ys) <= (years[1] or 9999) and max(ys) >= (years[0] or 0))


def _get(http, path, params=None):
    url = f"{BASE}/{path}"
    page = http.get_text(url, params=params, headers={"User-Agent": TOOL_UA})
    if "not a bot" in page[:3000] or "within.website" in page[:3000]:
        raise WallError(url, "Anubis proof-of-work challenge")
    return page


def total(page):
    m = re.search(r'id="allHits">(\d+)<', page)
    return int(m.group(1)) if m else 0


def parse(page, query):
    hits = []
    for blk in page.split('class="image_container"')[1:]:
        link = re.search(r'href="([^"]*index/pic\?[^"]*id=([0-9a-f]+))"', blk)
        if not link:
            continue
        rows = dict(re.findall(r"<tr><td[^>]*>([^<]+)</td><td[^>]*>(.*?)</td></tr>", blk, re.S))
        rows = {k.strip(): _txt(v) for k, v in rows.items()}
        thumb = re.search(r'<img src="([^"]+)"', blk)
        inv = rows.get("Inventarnummer", "")
        medium = rows.get("Quelle / Medium", "")
        kind = "postcard" if "postkarte" in medium.lower() else "photo" if re.search(
            r"foto|dia|negativ", medium, re.I) else "other"
        hits.append(Hit(
            portal="herder", query=query, title=rows.get("Motiv") or inv,
            url=f"{BASE}/index/pic?id={link.group(2)}",
            date=rows.get("Entstehung / Veröffentl.", ""), kind=kind, snippet=medium,
            image_url=_html.unescape(thumb.group(1)) if thumb else "", holder="Herder-Institut, Marburg"
            + (f" ({rows['Sammlung']})" if rows.get("Sammlung") else ""),
            signature=inv, rights="© Herder-Institut / collection owner; link only",
            extra={"collection": rows.get("Sammlung", ""), "medium": medium,
                   "permalink": f"{BASE}/iv/{inv}" if inv else ""}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    out, seen, page_no = [], set(), 0
    while len(out) < limit and page_no < 6:
        page = _get(http, "index/index", {
            "searchfield_parameter": query, "newperspective": "list", "offsetpage": page_no})
        hits = parse(page, query)
        new = [h for h in hits if h.url not in seen]
        if not new:
            break
        for h in new:
            seen.add(h.url)
            if _in_years(h.date, years):
                out.append(h)
        if (page_no + 1) * PAGE >= total(page):
            break
        page_no += 1
    return out[:limit]


def fetch_text(http, hit):
    """Data sheet of one record: caption as written on the original, places, rights."""
    page = _get(http, hit.url[len(BASE) + 1:])
    body = page[page.find('class="container content"'):]
    parts = re.split(r"<tr>\s*<td[^>]*>\s*<strong>([^<]+)</?strong>\s*</td>", body)
    lines = []
    for key, val in zip(parts[1::2], parts[2::2]):
        val = _txt(val.split("</table>")[0] if "Objekt" in key or "Orte" in key else val.split("</tr>")[0])
        if val:
            lines.append(f"{key.strip()}: {val}")
    return "\n".join(lines)
