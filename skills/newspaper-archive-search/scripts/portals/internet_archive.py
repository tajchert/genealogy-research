"""Internet Archive — full-text (OCR) search inside the `newspapers` collection and other scanned texts.

Good for Polish-American / Polish diaspora papers (e.g. Odsiecz, Dziennik Chicagoski runs, Ameryka-Echo
scans) and any digitised periodical volume. Open API, no key: the search-inside service behind
archive.org's "Search full text" (services/search/beta/page_production, found Dec 2026).
One hit = one page (hit.page = page index in the scan; OCR highlight in `snippet`). fetch_text()
downloads the item's `*_djvu.txt` (can be MBs; cached) and returns the text around the matched phrase.
Query syntax: words ANDed, "phrases"; quotes recommended for names. Polish diacritics: OCR often drops them.
"""
import re
import urllib.parse

from portal_common import Hit

API = "https://archive.org/services/search/beta/page_production/"
PORTAL = {
    "id": "internet_archive", "name": "Internet Archive (full-text newspapers)", "kinds": ["newspaper"],
    "regions": ["us", "ca", "diaspora", "world"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON full-text search, ~1-3 s; djvu.txt per volume",
    "manual_url": "https://archive.org/search?query={q}&sin=TXT&and%5B%5D=collection%3A%22newspapers%22",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}


def search(http, query, *, years=None, place=None, limit=20, collection="newspapers"):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    if years and (years[0] or years[1]):
        q += f" AND year:[{years[0] or 1500} TO {years[1] or 2100}]"
    data = http.get_json(API, params={
        "service_backend": "fts", "user_query": q, "page_type": "collection_details",
        "page_target": collection, "hits_per_page": max(1, min(limit, 100)), "page": 1,
        "aggregations": "false"})
    body = data.get("response", {}).get("body", {}).get("hits", {})
    hits = []
    for h in (body.get("hits") or [])[:limit]:
        f = h.get("fields", {})
        ident = f.get("identifier", "")
        pg = f.get("page_num")
        text = " … ".join(h.get("highlight", {}).get("text", [])[:3])
        snippet = re.sub(r"\{\{\{(.*?)\}\}\}", r"**\1**", text)
        date = (f.get("date") or "")[:10] or (str(f.get("year")) if f.get("year") else "")
        url = f"https://archive.org/details/{ident}"
        if pg is not None:
            url += f"/page/n{pg}/mode/2up?q={urllib.parse.quote(query)}"
        hits.append(Hit(
            portal="internet_archive", query=query, kind="newspaper-page", title=f.get("title", ident),
            date=date, url=url, snippet=snippet, page=str(pg) if pg is not None else "",
            holder=", ".join(f.get("creator") or []) if isinstance(f.get("creator"), list) else f.get("creator", ""),
            signature=ident,
            extra={"identifier": ident, "basename": f.get("file_basename"), "filename": f.get("filename"),
                   "total": body.get("total")}))
    return hits


def _windows(text, needles, width=1500, max_win=3):
    spans = []
    for n in needles:
        for m in re.finditer(re.escape(n), text, re.I):
            a, b = max(0, m.start() - width), min(len(text), m.end() + width)
            if not any(a < y and b > x for x, y in spans):
                spans.append((a, b))
            if len(spans) >= max_win:
                break
        if len(spans) >= max_win:
            break
    return [text[a:b] for a, b in sorted(spans)]


def fetch_text(http, hit):
    """OCR text around the matched words, taken from the item's full text file (<basename>_djvu.txt)."""
    ident, base = hit.extra.get("identifier"), hit.extra.get("basename")
    if not (ident and base):
        return ""
    url = f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(base)}_djvu.txt"
    text = http.get_text(url)
    needles = re.findall(r"\*\*(.+?)\*\*", hit.snippet) or [w for w in re.findall(r"\w{4,}", hit.query)]
    wins = _windows(text, list(dict.fromkeys(needles)))
    return "\n\n[…]\n\n".join(wins) if wins else text[:4000]
