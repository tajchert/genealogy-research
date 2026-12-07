"""Delpher (Koninklijke Bibliotheek, NL) — Dutch newspapers 1618-1995, article-level OCR search.

Open SRU endpoint (jsru.kb.nl), no key: one hit = one OCR'd article with paper, date, page. fetch_text()
resolves the article's `...:ocr` identifier to plain text. Fast (~1 s). Checked Dec 2026.
Query syntax: CQL words ANDed, "quoted phrases", trailing wildcard (Kowalsk*); no OR in our adapter.
"""
import re
import xml.etree.ElementTree as ET

from portal_common import Hit

SRU = "https://jsru.kb.nl/sru/sru"
PORTAL = {
    "id": "delpher", "name": "Delpher (KB, NL)", "kinds": ["newspaper"], "regions": ["nl", "be", "world"],
    "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open SRU (jsru.kb.nl), article-level OCR hits, ~1 s per call",
    "manual_url": "https://www.delpher.nl/nl/kranten/results?query={q}&coll=ddd",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}
NS = {"srw": "http://www.loc.gov/zing/srw/", "dc": "http://purl.org/dc/elements/1.1/",
      "ddd": "http://www.kb.nl/ddd"}


def _cql(query, years, place):
    q = query if '"' in query or "*" in query or " " not in query else f'"{query}"'
    parts = [q]
    if place and place.lower() not in query.lower():
        parts.append(place)
    cql = " AND ".join(parts)
    if years and (years[0] or years[1]):
        # `dc.date within "..."` silently returns 0; year comparisons work (inclusive, year granularity)
        cql += f" AND dc.date>={years[0] or 1618} AND dc.date<={years[1] or 1995}"
    return cql


def search(http, query, *, years=None, place=None, limit=20):
    text = http.get_text(SRU, params={
        "version": "1.2", "operation": "searchRetrieve", "x-collection": "DDD_artikel",
        "recordSchema": "ddd", "maximumRecords": max(1, min(limit, 50)), "query": _cql(query, years, place)})
    root = ET.fromstring(text)
    total = (root.findtext("srw:numberOfRecords", "", NS) or "").strip()
    hits = []
    for rec in root.findall(".//srw:recordData", NS)[:limit]:
        g = lambda tag: (rec.findtext(tag, "", NS) or "").strip()  # noqa: E731
        ident = g("dc:identifier")                       # http://resolver.kb.nl/resolve?urn=ddd:...:ocr
        urn = re.search(r"urn=(ddd:[^&]+?)(?::ocr)?$", ident)
        article = urn.group(1) if urn else ""
        date = g("dc:date")[:10].replace("/", "-")
        paper = g("ddd:papertitle")
        page = g("ddd:page")
        hits.append(Hit(
            portal="delpher", query=query, kind="article",
            title=f"{g('dc:title') or '(no title)'} — {paper}".strip(" —"),
            url=f"https://www.delpher.nl/nl/kranten/view?coll=ddd&identifier={article}" if article else ident,
            date=date, page=page,holder=g("dc:source"), rights=g("ddd:rights"),
            signature=g("ddd:metadataKey"),
            extra={"ocr_url": ident, "paper": paper, "place": g("ddd:spatialCreation"), "total": total}))
    return hits


def fetch_text(http, hit):
    """OCR of the whole article (the `:ocr` resolver URL returns <text><title/><p>…</p></text>)."""
    url = hit.extra.get("ocr_url")
    if not url:
        return ""
    body = http.get_text(url.replace("http://", "https://", 1))
    try:
        root = ET.fromstring(body)
        return "\n\n".join(" ".join("".join(p.itertext()).split()) for p in root.iter("p"))
    except ET.ParseError:
        return re.sub(r"<[^>]+>", " ", body)
