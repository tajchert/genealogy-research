"""Chronicling America (Library of Congress) — US newspapers 1770-1963, page-level OCR (loc.gov JSON API).

Polish-American press is in here too (e.g. Dziennik Chicagoski, Kuryer Polski, Ameryka-Echo runs).
STATUS (checked Dec 2026): from the machine this was written on, www.loc.gov and chroniclingamerica.loc.gov
answered every automated request (curl, Python, headless Chromium) with a Cloudflare "Just a moment..."
challenge, so the adapter stops with WallError and hands the user the one-click search URL. The
parsing below follows the documented loc.gov collection JSON (`fo=json`, results[] with title / date /
url / description / image_url) and is covered by an offline test on a hand-written fixture only. If the
site lets your connection through, search and fetch_text work as written; if not, nothing is bypassed.
"""
import re
import urllib.parse

from portal_common import Hit, WallError, clean_html, detect_wall

API = "https://www.loc.gov/collections/chronicling-america/"
PORTAL = {
    "id": "chronam", "name": "Chronicling America (LoC)", "kinds": ["newspaper"], "regions": ["us"],
    "needs": "api", "key_env": None,
    "status": "checked Dec 2026: Cloudflare challenge on loc.gov for scripts/headless browser -> WallError + manual URL",
    "manual_url": "https://www.loc.gov/collections/chronicling-america/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}


def _first(v):
    return (v[0] if isinstance(v, list) and v else v) or ""


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    params = {"q": q, "fo": "json", "c": max(1, min(limit, 100)), "at": "results,pagination"}
    if years and (years[0] or years[1]):
        params["dates"] = f"{years[0] or 1770}/{years[1] or 1963}"
    data = http.get_json(API, params=params)
    if not isinstance(data, dict):
        raise WallError(API + "?" + urllib.parse.urlencode(params))
    total = (data.get("pagination") or {}).get("total")
    hits = []
    for r in (data.get("results") or [])[:limit]:
        url = r.get("url") or r.get("id") or ""
        m = re.search(r"/(?:resource|lccn)/(sn\d+)/(\d{4}-\d{2}-\d{2})/ed-(\d+)/(?:seq-(\d+)|\?sp=(\d+))?", url)
        lccn, date, ed, seq = (m.group(1), m.group(2), m.group(3), m.group(4) or m.group(5)) if m else ("", "", "", "")
        desc = r.get("description") or r.get("snippet") or ""
        hits.append(Hit(
            portal="chronam", query=query, kind="newspaper-page", title=_first(r.get("title")) or "(untitled)",
            date=r.get("date") or date, url=url, snippet=clean_html(" ".join(desc) if isinstance(desc, list) else desc),
            image_url=_first(r.get("image_url")), page=seq or "", holder="Library of Congress",
            signature=lccn, rights="public domain",
            extra={"lccn": lccn, "edition": ed, "seq": seq, "date": date, "total": total}))
    return hits


def fetch_text(http, hit):
    """Page OCR via the long-standing ChronAm text URL (redirects to loc.gov)."""
    x = hit.extra
    if not (x.get("lccn") and x.get("date") and x.get("seq")):
        return ""
    url = (f"https://chroniclingamerica.loc.gov/lccn/{x['lccn']}/{x['date']}/ed-{x.get('edition') or 1}"
           f"/seq-{x['seq']}/ocr.txt")
    text = http.get_text(url)
    if detect_wall(text, {}):
        raise WallError(url)
    return text
