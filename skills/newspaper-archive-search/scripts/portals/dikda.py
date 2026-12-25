"""DIKDA, digital library of the Slovak National Library (dikda.snk.sk): Kramerius 7, OCR full text of Slovak
periodicals (also Hungarian, German and Serbian ones printed there).

Open Kramerius client API, no key or login for public-domain pages (checked Dec 2026), under 1 s:
  GET /search/api/client/v7.0/search?q=text_ocr:(...)&fq=model:page
       &fq=accessibility:public&fq=own_model_path:periodical*
  page text: GET /search/api/client/v7.0/items/<pid>/ocr/text
Most of the library is in copyright: text_ocr:Kovacs finds 129 849 pages, 2 544 of them public. Only public pages
are returned; the count of the rest is reported as a note (the library's reading rooms / registered users).

Proved live by numFound on public periodical pages: Kováč = Kovac 772 (diacritics folded); "Ján Kováč" 21 <
"Ján Kováč"~5 67 < Ján AND Kováč 302; OR 21 864; AND NOT 470; (A OR B) AND C 28; Kováč* 2 642; Kovač? 967;
Kováč~1 784; nonsense 0; date.min 1900-1918 124, September 1925 2; root.title:"Zornička" 4;
languages.facet:slo 768 / ger 19; sort=date.min asc 1845 / desc 1983. Traps: hl.fragsize answers HTTP 400;
monthly issues carry the first day of the month as date.min. Not supported: place of publication, region.
"""
import re
import urllib.parse

from portal_common import LANG3, FetchError, Hit, clean_html, date_bounds, fold

BASE = "https://dikda.snk.sk"
API = BASE + "/search/api/client/v7.0"
PORTAL = {
    "id": "dikda", "name": "DIKDA (Slovak National Library)", "kinds": ["newspaper"],
    "regions": ["sk", "hu", "cz", "rs"], "needs": "api", "key_env": None,
    "about": "Slovak press",
    "status": "checked Dec 2026: open Kramerius API, public-domain pages only, OCR highlights and page text, <1 s",
    "manual_url": BASE + "/search?q={q}&accessibility=public",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "language", "sort"},
}
FQ = ["model:page", "own_model_path:periodical*"]
_SPECIAL = re.compile(r'([+\-&|!(){}\[\]^"~:\\/])')
_LANG = {"sk": "slo", "cs": "cze", "de": "ger", "hu": "hun", "sr": "srp", "pl": "pol"}


def _term(t, fuzzy=False):
    t = t.strip()
    if " " in t:
        return '"' + t.replace('"', "") + '"'
    t = _SPECIAL.sub(r"\\\1", t)
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> Solr q=text_ocr:(Lucene) plus fq (date.min range, root.title, languages.facet) and sort."""
    uns = set()
    cl = [_term(t, q.fuzzy) for t in q.all] + ['"' + p.replace('"', "") + '"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_term(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _term(g[0], q.fuzzy))
    for terms, dist in q.near:
        if any(re.search(r"[*?]", t) for t in terms):
            cl.append("(" + " AND ".join(_term(t) for t in terms) + ")")
            uns.add("near")
        else:
            cl.append('"' + " ".join(terms).replace('"', "") + '"' + f"~{int(dist)}")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_term(q.place))
    text = q.raw or (" AND ".join(cl) or "*") + "".join(f" AND NOT {_term(t)}" for t in q.exclude)
    params = [("q", f"text_ocr:({text})")] + [("fq", f) for f in FQ]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("fq", f"date.min:[{lo + 'T00:00:00Z' if lo else '*'} TO {hi + 'T23:59:59Z' if hi else '*'}]"))
    if q.titles:
        params.append(("fq", " OR ".join(f'root.title:"{t.replace(chr(34), "").strip()}"' for t in q.titles)))
    if q.language:
        code = _LANG.get(q.language.lower()) or LANG3.get(q.language.lower())
        if code:
            params.append(("fq", f"languages.facet:{code}"))
        else:
            uns.add("language")
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sort", "date.min " + q.sort[5:]))
    for feat, v in (("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    url = BASE + "/search?" + urllib.parse.urlencode({"q": text, "accessibility": "public"})
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _iso(d):
    """date.str (dd.mm.yyyy, mm.yyyy, yyyy or a range) -> ISO at the precision the site gives."""
    s = d.get("date.str", "").strip()
    m = re.fullmatch(r"(?:(?:(\d{1,2})\.)?(\d{1,2})\.)?(\d{4})", s)
    if not m:
        return (d.get("date.min") or "")[:4]
    day, month, year = m.groups()
    return "-".join([year] + [f"{int(x):02d}" for x in (month, day) if x])


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        native, query = c["params"], c["query"]
    else:
        words = re.sub(r"[:\\\[\]{}^~()]", " ", query).strip()
        if place and place.lower() not in words.lower():
            words += f" {_term(place)}"
        parts = [p for p in re.findall(r'"[^"]+"|[^\s"]+', words) if p != "AND"]
        native = [("q", "text_ocr:(" + " AND ".join(parts) + ")")] + [("fq", f) for f in FQ]
        if years and (years[0] or years[1]):
            native.append(("fq", f"date_range_start.year:[{years[0] or '*'} TO {years[1] or '*'}]"))
    params = [native[0], ("fq", "accessibility:public")] + native[1:]
    params += [("rows", limit), ("wt", "json"), ("hl", "true"), ("hl.fl", "text_ocr"), ("hl.snippets", 2)]
    data = http.get_json(f"{API}/search", params=params)
    hidden = http.get_json(f"{API}/search", params=native + [("rows", 0), ("wt", "json")])
    try:
        resp, hl = data["response"], data.get("highlighting") or {}
        total, every = resp["numFound"], hidden["response"]["numFound"]
    except (KeyError, TypeError):
        raise FetchError(f"{API}/search", "unexpected response (no numFound)")
    if every > total:
        http.note(f"DIKDA: {every - total} more matching pages are not public (in copyright)")
    hits = []
    try:
        for d in resp["docs"][:limit]:
            pid = d["pid"]
            marks = next((v for k, v in hl.items() if k.endswith(pid)), {})
            snippet = " … ".join(clean_html(x) for x in (marks.get("text_ocr") or [])[:2])
            name, date = d.get("root.title", ""), _iso(d)
            hits.append(Hit(
                portal="dikda", query=query, kind="newspaper-page", date=date,
                title=f"{name} {d.get('date.str', '')}".strip(),
                url=f"{BASE}/view/{pid}", snippet=snippet, page=str(d.get("page.number", "")),
                image_url=f"{API}/items/{pid}/image/thumb", holder="Slovenská národná knižnica",
                signature=d.get("root.pid", ""), extra={"pid": pid, "total": total}))
    except (KeyError, TypeError, AttributeError):
        raise FetchError(f"{API}/search", "unexpected response (changed result format)")
    return hits


def fetch_text(http, hit):
    pid = hit.extra.get("pid")
    return http.get_text(f"{API}/items/{pid}/ocr/text").lstrip("\ufeff") if pid else ""
