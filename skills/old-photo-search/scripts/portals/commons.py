"""Wikimedia Commons — photo adapter, shared by both skills (keep copies identical).

Open MediaWiki API (needs a descriptive User-Agent, which Http sends). Strategy for a place:
  1. Wikidata place -> Commons category (P373): wbsearchentities picks the first item that has one.
  2. With `years`: files in the category's "<cat> in the 1910s" decade sub-categories (incategory:),
     otherwise deepcat:"<cat>" (all sub-categories, mostly modern photos).
  3. Plain full-text file search for the query itself.
Results are merged and de-duplicated; files whose date is parseable and outside `years` are dropped.
"""
import re
import urllib.parse

from portal_common import Hit, clean_html

API = "https://commons.wikimedia.org/w/api.php"
WD = "https://www.wikidata.org/w/api.php"
PORTAL = {
    "id": "commons", "name": "Wikimedia Commons (+ Wikidata place category)", "kinds": ["photo"],
    "regions": ["world"], "needs": "api", "key_env": None,
    "about": "place category, then text search; many Bundesarchiv files",
    "status": "checked Dec 2026: open MediaWiki API, ~1 s per call, no key",
    "manual_url": "https://commons.wikimedia.org/w/index.php?search={q}&ns6=1",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
}
META = "DateTimeOriginal|ImageDescription|LicenseShortName|Artist|Credit"


def commons_category(http, place):
    """Wikidata item for `place` -> its Commons category name (P373), or ""."""
    if not place:
        return ""
    found = http.get_json(WD, params={"action": "wbsearchentities", "search": place, "language": "en",
                                      "uselang": "en", "type": "item", "limit": 5, "format": "json"})
    ids = [x["id"] for x in found.get("search", [])]
    if not ids:
        return ""
    ents = http.get_json(WD, params={"action": "wbgetentities", "ids": "|".join(ids), "props": "claims",
                                     "format": "json"}).get("entities", {})
    for i in ids:  # search order = relevance
        for c in (ents.get(i, {}).get("claims", {}).get("P373") or []):
            v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
            if v:
                return v
    return ""


def _files(http, srsearch, n):
    data = http.get_json(API, params={
        "action": "query", "generator": "search", "gsrsearch": srsearch, "gsrnamespace": 6, "gsrlimit": n,
        "prop": "imageinfo", "iiprop": "url|extmetadata", "iiextmetadatafilter": META, "iiurlwidth": 600,
        "format": "json"})
    pages = (data.get("query") or {}).get("pages") or {}
    return sorted(pages.values(), key=lambda p: p.get("index", 0))


def _year(s):
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s or "")
    return int(m.group(1)) if m else None


def _in_range(date, years):
    if not years or not (years[0] or years[1]):
        return True
    y = _year(date)
    return y is None or ((years[0] or 0) <= y <= (years[1] or 9999))


def _hit(page, query, src):
    ii = (page.get("imageinfo") or [{}])[0]
    m = ii.get("extmetadata") or {}

    def val(k):
        return clean_html((m.get(k) or {}).get("value", ""))

    title = re.sub(r"^File:", "", page["title"])
    return Hit(
        portal="commons", query=query, title=re.sub(r"\.\w{3,4}$", "", title),
        url=ii.get("descriptionurl") or "https://commons.wikimedia.org/wiki/"
        + urllib.parse.quote(page["title"].replace(" ", "_")),
        date=val("DateTimeOriginal"), kind="photo", snippet=val("ImageDescription"),
        image_url=ii.get("thumburl") or ii.get("url", ""), holder=val("Artist") or val("Credit"),
        rights=val("LicenseShortName"), extra={"original": ii.get("url", ""), "via": src})


def search(http, query, *, years=None, place=None, limit=20):
    out, seen = [], set()

    def add(pages, src):
        for p in pages:
            h = _hit(p, query, src)
            if h.url not in seen and _in_range(h.date, years):
                seen.add(h.url)
                out.append(h)

    cat = commons_category(http, place or query)
    if cat:
        if years and years[0] and years[1] and years[1] - years[0] <= 60:
            decades = range(years[0] // 10 * 10, years[1] // 10 * 10 + 1, 10)
            cats = "|".join(f"{cat} in the {d}s" for d in decades)
            add(_files(http, f'incategory:"{cats}"', min(limit * 2, 50)), f"category {cat} by decade")
        else:
            add(_files(http, f'deepcat:"{cat}"', min(limit * 3, 50)), f"deepcat {cat}")
    add(_files(http, query + " filetype:bitmap", min(limit * 3, 50)), "text search")
    return out[:limit]
