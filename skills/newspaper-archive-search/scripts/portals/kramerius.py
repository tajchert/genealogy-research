"""Kramerius (Czech Digital Library, National Library of the Czech Republic): periodicals, OCR full text.

Open Kramerius 5 Solr API (checked Dec 2026), the library behind ndk.cz / kramerius5.nkp.cz:
  GET /search/api/v5.0/search?q=text_ocr:"..."&fq=fedora.model:page&fq=model_path:periodical*&hl=true&hl.fl=text_ocr
One hit = one scanned page with OCR highlights; fetch_text() = full OCR of that page
(GET /search/api/v5.0/item/<PID>/streams/TEXT_OCR). Only publicly accessible pages are searched
(dostupnost:public); other Kramerius instances (MZK, regional libraries) return 301/403 to scripts: manual.
Query syntax: Solr: "quoted phrase", words ANDed, * and ? wildcards.
Habsburg-era Czech papers often carry Galician/Polish news (German/Czech OCR, Fraktur errors).

Advanced search (compile_query = Solr, like ddb_zeitungsportal; proved live Dec 2026, numFound of
text_ocr:(...) on public periodical pages): Wróbel 1 021; "Jan Wróbel" 2 < "Jan Wróbel"~5 17 < Jan AND Wróbel
271; Jan OR Wróbel 1 023 372; Wróbel AND NOT Jan 750; (Wróbel OR Wróblewski) AND Praha 135; Wróbl* 1 848;
Wróbel~1 3 458; fq datum (ISO day): 1909 -> 18, 1909-08 -> 6, 1909-08-20 -> 3; root_title:"Národní listy" -> 23,
"Lidové noviny" -> 9 (only that paper); sort=datum asc / desc -> 1833 first / 2019 first. Not supported:
language, place of publication, region (page documents have no such field).
"""
import re
import urllib.parse

from portal_common import Hit, clean_html, date_bounds, fold

BASE = "https://kramerius5.nkp.cz"
API = BASE + "/search/api/v5.0"
PORTAL = {
    "id": "kramerius", "name": "Kramerius (Czech Digital Library, NKP)", "kinds": ["newspaper"],
    "regions": ["cz", "pl", "at", "sk"], "needs": "api", "key_env": None,
    "about": "Czech periodicals, public pages",
    "status": "checked Dec 2026: open Solr JSON API, OCR highlights, 0.5-3 s; page OCR via streams/TEXT_OCR",
    "manual_url": "https://ndk.cz/search?q={q}&availability=public",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "sort"},
}
FIXED_FQ = ["fedora.model:page", "dostupnost:public", "model_path:periodical*"]
_SPECIAL = re.compile(r'([+\-&|!(){}\[\]^"~:\\/])')
_PID = re.compile(r"^uuid:[0-9a-f-]{36}$", re.I)
FL = "PID,dc.title,root_title,root_pid,datum_str,rok,parent_pid,model_path"


def _term(t, fuzzy=False):
    t = t.strip()
    if " " in t:
        return '"' + t.replace('"', "") + '"'
    t = _SPECIAL.sub(r"\\\1", t)
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_query(q):
    """Query -> Solr params: q=text_ocr:(Lucene), fq = public periodical pages + datum range (ISO day) +
    root_title / root_pid, sort datum asc|desc. Not applied: language, pub_place, region."""
    uns, cl = set(), [_term(t, q.fuzzy) for t in q.all] + ['"' + p.replace('"', "") + '"' for p in q.phrases]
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
    params = [("q", f"text_ocr:({text})")] + [("fq", f) for f in FIXED_FQ]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("fq", f"datum:[{lo + 'T00:00:00Z' if lo else '*'} TO {hi + 'T23:59:59Z' if hi else '*'}]"))
    if q.titles:
        params.append(("fq", " OR ".join(
            f'root_pid:"{t.strip()}"' if _PID.match(t.strip()) else f'root_title:"{t.replace(chr(34), "").strip()}"'
            for t in q.titles)))
    if q.sort in ("date_asc", "date_desc"):
        params.append(("sort", "datum " + q.sort[5:]))
    for f, v in (("language", q.language), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(f)
    url = "https://ndk.cz/search?" + urllib.parse.urlencode({"q": text, "availability": "public"})
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _solr_query(query, place):
    q = re.sub(r"[:\\\[\]{}^~]", " ", query).strip()
    if place and place.lower() not in q.lower():
        q = f"{q} {place}"
    # quoted phrases stay phrases; the rest is ANDed
    parts = re.findall(r'"[^"]+"|\S+', q)
    return "text_ocr:(" + " AND ".join(p for p in parts if p.upper() not in ("AND",)) + ")"


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:       # advanced Query: send exactly what compile_query says
        c = compile_query(q)
        native, query = c["params"], c["query"]
    else:
        fq = list(FIXED_FQ)
        if years and (years[0] or years[1]):
            fq.append(f"rok:[{years[0] or '*'} TO {years[1] or '*'}]")
        native = [("q", _solr_query(query, place))] + [("fq", f) for f in fq]
    params = [native[0], ("rows", limit), ("wt", "json"), ("fl", FL),
              ("hl", "true"), ("hl.fl", "text_ocr"), ("hl.snippets", 2), ("hl.fragsize", 200)]
    params += native[1:]
    data = http.get_json(f"{API}/search", params=params)
    resp, hl = data["response"], data.get("highlighting", {})
    hits = []
    for d in resp["docs"][:limit]:
        pid = d["PID"]
        snippet = " … ".join(clean_html(x) for x in (hl.get(pid, {}).get("text_ocr") or [])[:2])
        hits.append(Hit(
            portal="kramerius", query=query, title=f"{d.get('root_title', '')} {d.get('datum_str', '')}".strip(),
            url=f"https://ndk.cz/view/{pid}", date=d.get("datum_str", ""), kind="newspaper-page", snippet=snippet,
            image_url=f"{API}/item/{pid}/preview", iiif_manifest=f"{BASE}/search/iiif/{pid}/info.json",
            holder="Národní knihovna ČR (NDK)", signature=d.get("root_pid", ""), page=str(d.get("dc.title", "")),
            extra={"pid": pid, "total": resp.get("numFound"), "root_pid": d.get("root_pid")}))
    return hits


def fetch_text(http, hit):
    pid = hit.extra.get("pid")
    return http.get_text(f"{API}/item/{pid}/streams/TEXT_OCR") if pid else ""
