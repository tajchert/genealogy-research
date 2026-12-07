"""Kramerius (Czech Digital Library, National Library of the Czech Republic): periodicals, OCR full text.

Open Kramerius 5 Solr API (checked Dec 2026), the library behind ndk.cz / kramerius5.nkp.cz:
  GET /search/api/v5.0/search?q=text_ocr:"..."&fq=fedora.model:page&fq=model_path:periodical*&hl=true&hl.fl=text_ocr
One hit = one scanned page with OCR highlights; fetch_text() = full OCR of that page
(GET /search/api/v5.0/item/<PID>/streams/TEXT_OCR). Only publicly accessible pages are searched
(dostupnost:public); other Kramerius instances (MZK, regional libraries) return 301/403 to scripts: manual.
Query syntax: Solr: "quoted phrase", words ANDed, * and ? wildcards.
Habsburg-era Czech papers often carry Galician/Polish news (German/Czech OCR, Fraktur errors).
"""
import re

from portal_common import Hit, clean_html

BASE = "https://kramerius5.nkp.cz"
API = BASE + "/search/api/v5.0"
PORTAL = {
    "id": "kramerius", "name": "Kramerius (Czech Digital Library, NKP)", "kinds": ["newspaper"],
    "regions": ["cz", "pl", "at", "sk"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open Solr JSON API, OCR highlights, 0.5-3 s; page OCR via streams/TEXT_OCR",
    "manual_url": "https://ndk.cz/search?q={q}&availability=public",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 4},
}
FL = "PID,dc.title,root_title,root_pid,datum_str,rok,parent_pid,model_path"


def _solr_query(query, place):
    q = re.sub(r"[:\\\[\]{}^~]", " ", query).strip()
    if place and place.lower() not in q.lower():
        q = f"{q} {place}"
    # quoted phrases stay phrases; the rest is ANDed
    parts = re.findall(r'"[^"]+"|\S+', q)
    return "text_ocr:(" + " AND ".join(p for p in parts if p.upper() not in ("AND",)) + ")"


def search(http, query, *, years=None, place=None, limit=20):
    fq = ["fedora.model:page", "dostupnost:public", "model_path:periodical*"]
    if years and (years[0] or years[1]):
        fq.append(f"rok:[{years[0] or '*'} TO {years[1] or '*'}]")
    params = [("q", _solr_query(query, place)), ("rows", limit), ("wt", "json"), ("fl", FL),
              ("hl", "true"), ("hl.fl", "text_ocr"), ("hl.snippets", 2), ("hl.fragsize", 200)]
    params += [("fq", f) for f in fq]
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
