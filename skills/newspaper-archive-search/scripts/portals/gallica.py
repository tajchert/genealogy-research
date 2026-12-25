"""Gallica (BnF) — French and francophone press, SRU search on issue level; OCR via texteBrut.

STATUS (checked Dec 2026): gallica.bnf.fr answered every automated request from the machine this was
written on with a Cloudflare "Sorry, you have been blocked" page, so the adapter stops with WallError and
hands the user the one-click URL; nothing is bypassed. The SRU parsing follows the documented response
(oai_dc records: dc:title, dc:date, dc:identifier = ark URL) and is covered by an offline test on a
hand-written fixture only. If your connection is let through, search and fetch_text work as written.
fetch_text() downloads the issue's plain OCR (`<ark>.texteBrut`) and the runner prints the context.
Query: CQL, `gallica all "Jan Kowalski"`; use "quoted phrases".

Advanced search (compile_query; NOT PROVEN LIVE - walled, built from the BnF SRU documentation, Dec 2026):
`gallica all "w"` = word, `gallica adj "a b"` = phrase, and / or / not with parentheses, `dc.type all "fascicule"`
(issues), `dc.language all "fre"` (ISO 639-2), `dc.title all "..."` (paper), `gallicapublication_date>="YYYY/MM/DD"`
(day precision), `sortby dc.date/sort.ascending|descending`. Wildcards and fuzzy are not in the SRU; proximity,
place of publication and region are not applied.
"""
import re
import urllib.parse
import xml.etree.ElementTree as ET

from portal_common import LANG3, Hit, WallError, date_bounds, detect_wall, fold

SRU = "https://gallica.bnf.fr/SRU"
PORTAL = {
    "id": "gallica", "name": "Gallica (BnF)", "kinds": ["newspaper"], "regions": ["fr", "be", "world"],
    "needs": "api", "key_env": None,
    "about": "French press, issue level",
    "walled": True,
    "status": "checked Dec 2026: Cloudflare block for scripts -> WallError + manual URL; SRU parser untested live",
    "manual_url": "https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&query=(gallica%20all%20{q})%20and%20dc.type%20all%20%22fascicule%22",
    "syntax": {"or": "or", "wildcard": None, "phrase": True, "max_terms": 4},
    # declared from the documentation only (walled, not proven live)
    "capabilities": {"phrase", "boolean", "group", "not", "date_day", "date_year", "title", "language", "sort"},
    "proven_live": False,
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


def _gt(t):
    t = t.strip().replace('"', "")
    return f'gallica all "{t}"'


def compile_query(q):
    """Query -> CQL for gallica.bnf.fr/SRU: `gallica all "w"` per term, `gallica adj "phrase"`, and/or/not,
    dc.type all "fascicule" (issues), dc.language, dc.title, gallicapublication_date day range, sortby.
    Wildcards, fuzzy, proximity, place of publication and region are not applied. Not proven live (walled)."""
    uns = set()
    parts = [_gt(t) for t in q.all] + [f'gallica adj "{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        parts.append("(" + " or ".join(_gt(t) for t in g) + ")" if len(g) > 1 else _gt(g[0]))
    for terms, _ in q.near:
        parts += [_gt(t) for t in terms]
        uns.add("near")
    if q.place and fold(q.place) not in fold(" ".join(parts)):
        parts.append(_gt(q.place))
    if any(re.search(r"[*?]", t) for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    text = q.raw or " and ".join(parts) or 'gallica all "*"'
    if not q.raw:
        text += "".join(f" not {_gt(t)}" for t in q.exclude)
    flt = ['dc.type all "fascicule"']
    lo, hi = date_bounds(q)
    if lo:
        flt.append(f'gallicapublication_date>="{lo.replace("-", "/")}"')
    if hi:
        flt.append(f'gallicapublication_date<="{hi.replace("-", "/")}"')
    if q.titles:
        ts = ['dc.title all "' + t.replace('"', "") + '"' for t in q.titles]
        flt.append("(" + " or ".join(ts) + ")" if len(ts) > 1 else ts[0])
    if q.language:
        flt.append(f'dc.language all "{LANG3.get(q.language.lower(), q.language.lower())}"')
    for feat, v in (("fuzzy", q.fuzzy), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    cql = " and ".join([f"({text})"] + flt)
    if q.sort in ("date_asc", "date_desc"):
        cql += " sortby dc.date/sort." + ("ascending" if q.sort == "date_asc" else "descending")
    url = "https://gallica.bnf.fr/services/engine/search/sru?" + urllib.parse.urlencode(
        {"operation": "searchRetrieve", "query": cql})
    return {"query": text, "params": {"query": cql}, "unsupported": sorted(uns), "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        cql, query = c["params"]["query"], c["query"]
    else:
        cql = _cql(query, years, place)
    text = http.get_text(SRU, params={"operation": "searchRetrieve", "version": "1.2", "query": cql,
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
