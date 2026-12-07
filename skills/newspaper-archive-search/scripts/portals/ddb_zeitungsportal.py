"""Deutsches Zeitungsportal (Deutsche Digitale Bibliothek) — German-language newspapers 1671-1950, page-level OCR.

The public site (www.deutsche-digitale-bibliothek.de/search/newspaper) sits behind an Anubis "not a bot"
proof-of-work page, so it is NOT automated. The Solr index behind it answers plain HTTP without a key
(api.deutsche-digitale-bibliothek.de/search/index/newspaper-issues/select, found Dec 2026): one hit =
one page with highlighted OCR; fetch_text() returns the whole page OCR (field plainpagefulltext).
An optional DDB_API_KEY is sent as an OAuth consumer key if set. Query syntax: Solr (AND/OR, "phrases",
Kowalsk* wildcards); OCR is Fraktur-era, so also try spelling variants (ſ, ß, v/w, ä/ae).
"""
import os
import re

from portal_common import Hit, clean_html

SOLR = "https://api.deutsche-digitale-bibliothek.de/search/index/newspaper-issues/select"
PORTAL = {
    "id": "ddb_zeitungsportal", "name": "Deutsches Zeitungsportal (DDB)", "kinds": ["newspaper"],
    "regions": ["de", "at", "pl-west", "cz"], "needs": "api", "key_env": "DDB_API_KEY",
    "status": "checked Dec 2026: Solr index open without key (site itself is behind Anubis, not used)",
    "manual_url": "https://www.deutsche-digitale-bibliothek.de/search/newspaper?query={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
}


_SPACE_TOKEN = re.compile(r"<\s*space\s*>", re.I)


def normalise_ocr(text):
    """Undo the portal's letter-spaced OCR: "n < space > d e r < space > B r i e f" -> "n der Brief".

    Runs of single characters (3+ letters) are joined, "< space >" tokens inside them become real spaces;
    stray tokens elsewhere are replaced by a plain space. Normal text is left alone.
    """
    toks = _SPACE_TOKEN.sub(" \x00 ", text or "").split()
    out, run = [], []

    def flush():
        if sum(1 for t in run if t.isalpha()) >= 3:
            out.append(re.sub(r" +", " ", "".join(" " if t == "\x00" else t for t in run)).strip())
        else:
            out.extend(" " if t == "\x00" else t for t in run)
        run.clear()
    for t in toks:
        if len(t) == 1:
            run.append(t)
        else:
            flush()
            out.append(t)
    flush()
    return re.sub(r"\s+", " ", " ".join(out)).strip()


def _solr_q(query, place):
    q = query.strip()
    if place and place.lower() not in q.lower():
        q = f"({q}) AND {place}"
    return f"plainpagefulltext:({q})"


def search(http, query, *, years=None, place=None, limit=20):
    params = [("q", _solr_q(query, place)), ("rows", max(1, min(limit, 100))), ("wt", "json"),
              ("fl", "id,pagenumber,paper_title,provider,publication_date,place_of_distribution,language,zdb_id"),
              ("hl", "true"), ("hl.fl", "plainpagefulltext"), ("hl.snippets", 3), ("hl.fragsize", 250),
              ("hl.simple.pre", "<em>"), ("hl.simple.post", "</em>")]
    if years and (years[0] or years[1]):
        params.append(("fq", f"publication_date:[{years[0] or 1600}-01-01T00:00:00Z TO "
                             f"{years[1] or 2000}-12-31T23:59:59Z]"))
    headers = {}
    if os.environ.get("DDB_API_KEY"):
        headers["Authorization"] = f'OAuth oauth_consumer_key="{os.environ["DDB_API_KEY"]}"'
    data = http.get_json(SOLR, params=params, headers=headers)
    resp, hl = data.get("response", {}), data.get("highlighting", {})
    hits = []
    for d in resp.get("docs", [])[:limit]:
        issue = d["id"].split("-", 1)[0]
        page = d.get("pagenumber")
        if page is None:                       # id looks like <issue>-FILE_0004_DDB_FULLTEXT
            m = re.search(r"FILE_0*(\d+)", d["id"])
            page = int(m.group(1)) if m else ""
        snippet = normalise_ocr(" … ".join(clean_html(s) for s in (hl.get(d["id"], {}).get("plainpagefulltext") or [])))
        place_d = ", ".join(d.get("place_of_distribution") or [])
        hits.append(Hit(
            portal="ddb_zeitungsportal", query=query, kind="newspaper-page", snippet=snippet,
            title=d.get("paper_title", "(untitled)") + (f" ({place_d})" if place_d else ""),
            date=(d.get("publication_date") or "")[:10], page=str(page), holder=d.get("provider", ""),
            signature=d.get("zdb_id", ""),
            url=f"https://www.deutsche-digitale-bibliothek.de/newspaper/item/{issue}"
                + (f"?issuepage={page}" if page else ""),
            extra={"docId": d["id"], "issue": issue, "total": resp.get("numFound")}))
    return hits


def fetch_text(http, hit):
    """Whole-page OCR text (plainpagefulltext) of the hit."""
    doc_id = hit.extra.get("docId")
    if not doc_id:
        return ""
    data = http.get_json(SOLR, params={"q": f'id:"{doc_id}"', "fl": "plainpagefulltext", "rows": 1, "wt": "json"})
    docs = data.get("response", {}).get("docs") or [{}]
    txt = docs[0].get("plainpagefulltext", "")
    return normalise_ocr(txt if isinstance(txt, str) else " ".join(txt))
