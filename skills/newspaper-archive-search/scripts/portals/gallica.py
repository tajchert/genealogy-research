"""Gallica (BnF) — French and francophone press, SRU search on issue level; OCR via texteBrut.

STATUS (checked Dec 2026): gallica.bnf.fr answered every automated request from the machine this was
written on with a Cloudflare "Sorry, you have been blocked" page, so the adapter stops with WallError and
hands the user the one-click URL; nothing is bypassed. The SRU parsing follows the documented response
(oai_dc records: dc:title, dc:date, dc:identifier = ark URL) and is covered by an offline test on a
hand-written fixture only. If your connection is let through, search and fetch_text work as written.
fetch_text() downloads the issue's plain OCR (`<ark>.texteBrut`) and the runner prints the context.
Query: CQL, `gallica all "Jan Kowalski"`; use "quoted phrases".
"""
import re
import xml.etree.ElementTree as ET

from portal_common import Hit, WallError, detect_wall

SRU = "https://gallica.bnf.fr/SRU"
PORTAL = {
    "id": "gallica", "name": "Gallica (BnF)", "kinds": ["newspaper"], "regions": ["fr", "be", "world"],
    "needs": "api", "key_env": None,
    "status": "checked Dec 2026: Cloudflare block for scripts -> WallError + manual URL; SRU parser untested live",
    "manual_url": "https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&query=(gallica%20all%20{q})%20and%20dc.type%20all%20%22fascicule%22",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}
NS = {"srw": "http://www.loc.gov/zing/srw/", "dc": "http://purl.org/dc/elements/1.1/",
      "oai": "http://www.openarchives.org/OAI/2.0/oai_dc/"}


def _cql(query, years, place):
    words = query.strip().strip('"')
    if place and place.lower() not in words.lower():
        words += f" {place}"
    cql = f'(gallica all "{words}") and dc.type all "fascicule"'
    if years and (years[0] or years[1]):
        cql += f' and gallicapublication_date>="{years[0] or 1600}/01/01" and gallicapublication_date<="{years[1] or 2000}/12/31"'
    return cql


def search(http, query, *, years=None, place=None, limit=20):
    text = http.get_text(SRU, params={"operation": "searchRetrieve", "version": "1.2",
                                      "query": _cql(query, years, place),
                                      "maximumRecords": max(1, min(limit, 50))})
    if detect_wall(text, {}):
        raise WallError(SRU)
    root = ET.fromstring(text)
    total = (root.findtext("srw:numberOfRecords", "", NS) or "").strip()
    hits = []
    for rec in root.findall(".//srw:recordData", NS)[:limit]:
        def vals(tag):
            return [(e.text or "").strip() for e in rec.iter("{http://purl.org/dc/elements/1.1/}" + tag)]
        ids = [i for i in vals("identifier") if "ark:/" in i]
        ark = re.search(r"(ark:/12148/[\w]+)", ids[0]).group(1) if ids else ""
        titles = vals("title")
        hits.append(Hit(
            portal="gallica", query=query, kind="issue", title=titles[0] if titles else "(untitled)",
            date=(vals("date") or [""])[0], url=f"https://gallica.bnf.fr/{ark}" if ark else (ids or [""])[0],
            snippet=" · ".join(vals("publisher") + vals("description"))[:300], holder="BnF / Gallica",
            signature=ark, rights=(vals("rights") or [""])[0],
            extra={"ark": ark, "total": total}))
    return hits


def fetch_text(http, hit):
    """Plain OCR of the whole issue (can be long); the runner prints the context around the name."""
    ark = hit.extra.get("ark")
    if not ark:
        return ""
    url = f"https://gallica.bnf.fr/{ark}.texteBrut"
    text = http.get_text(url)
    if detect_wall(text, {}):
        raise WallError(url)
    return re.sub(r"<[^>]+>", " ", text)
