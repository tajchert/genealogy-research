"""Deutsches Zeitungsportal (Deutsche Digitale Bibliothek) — German-language newspapers 1671-1950, page-level OCR.

The public site (www.deutsche-digitale-bibliothek.de/search/newspaper) sits behind an Anubis "not a bot"
proof-of-work page, so it is NOT automated. The Solr index behind it answers plain HTTP without a key
(api.deutsche-digitale-bibliothek.de/search/index/newspaper-issues/select, found Dec 2026): one hit =
one page with highlighted OCR; fetch_text() returns the whole page OCR (field plainpagefulltext).
An optional DDB_API_KEY is sent as an OAuth consumer key if set. Query syntax: Solr (AND/OR, "phrases",
Kowalsk* wildcards); OCR is Fraktur-era, so also try spelling variants (ſ, ß, v/w, ä/ae).

Advanced search (compile_query) = the Solr reference: full Lucene syntax in q, filters as fq. Proved live
Dec 2026 (numFound): Wrobel 8 808; Wrobel AND Kattowitz 548; Wrobel OR Wroblewski 12 879; Wrobel AND NOT
Kattowitz 8 260; (Wrobel OR Wroblewski) AND Kattowitz 711; "Wilhelm Wrobel" 46 < "Wilhelm Wrobel"~5 109
< Wilhelm AND Wrobel 4 444; Wrob* 28 044; Wrobel~1 21 950; fq publication_date 1925-03 -> 7, 1925-03-06
-> 1 (day precision); zdb_id:"2941861-6" -> 176 and paper_title:("Dortmunder Zeitung") -> 176 (only
that paper); place_of_distribution:"Dortmund" -> 502; language:pol -> 5, language:ger -> 8 775.
Not supported: sort (publication_date is a spatial field: "Sorting not supported"), region.
"""
import os
import re
import urllib.parse

from portal_common import LANG3, Hit, clean_html, date_bounds, fold

SOLR = "https://api.deutsche-digitale-bibliothek.de/search/index/newspaper-issues/select"
PORTAL = {
    "id": "ddb_zeitungsportal", "name": "Deutsches Zeitungsportal (DDB)", "kinds": ["newspaper"],
    "regions": ["de", "at", "pl-west", "cz"], "needs": "api", "key_env": "DDB_API_KEY",
    "about": "German-language press, page level with highlights",
    "status": "checked Dec 2026: Solr index open without key (site itself is behind Anubis, not used)",
    "manual_url": "https://www.deutsche-digitale-bibliothek.de/search/newspaper?query={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title", "pub_place", "language"},
}
FL = "id,pagenumber,paper_title,provider,publication_date,place_of_distribution,language,zdb_id"
_SOLR_SPECIAL = re.compile(r'([+\-&|!(){}\[\]^"~:\\/])')
_ZDB_ID = re.compile(r"^\d{5,9}-[\dxX]$")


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


def _term(t, fuzzy=False):
    """One Lucene term: special characters escaped (* and ? stay wildcards), "phrase" if it has spaces,
    ~1 edit distance when fuzzy (not on wildcards, phrases or short words)."""
    t = t.strip()
    if " " in t:
        return '"' + t.replace('"', "") + '"'
    t = _SOLR_SPECIAL.sub(r"\\\1", t)
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def _quoted(s):
    return '"' + s.replace('"', "").strip() + '"'


def compile_query(q):
    """Query -> Solr params: q=plainpagefulltext:(Lucene) and fq filters (dates, titles/ZDB ids, place of
    distribution, ISO 639-2 language). Everything but sort and region is applied by the server."""
    uns, cl = set(), []
    cl += [_term(t, q.fuzzy) for t in q.all]
    cl += [_quoted(p) for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_term(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _term(g[0], q.fuzzy))
    for terms, dist in q.near:
        if any(re.search(r"[*?]", t) for t in terms):     # no wildcards inside a Lucene phrase
            cl.append("(" + " AND ".join(_term(t) for t in terms) + ")")
            uns.add("near")
        else:
            cl.append(_quoted(" ".join(terms)) + f"~{int(dist)}")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_term(q.place))
    text = q.raw or (" AND ".join(cl) or "*") + "".join(f" AND NOT {_term(t)}" for t in q.exclude)
    params = [("q", f"plainpagefulltext:({text})")]
    lo, hi = date_bounds(q)
    if lo or hi:
        params.append(("fq", f"publication_date:[{lo + 'T00:00:00Z' if lo else '*'} TO "
                             f"{hi + 'T23:59:59Z' if hi else '*'}]"))
    if q.titles:
        params.append(("fq", " OR ".join(f'zdb_id:"{t.strip()}"' if _ZDB_ID.match(t.strip())
                                         else f"paper_title:({_quoted(t)})" for t in q.titles)))
    if q.pub_place:
        params.append(("fq", f"place_of_distribution:{_quoted(q.pub_place)}"))
    if q.language:
        code = q.language.lower()
        params.append(("fq", f"language:{LANG3.get(code, code)}"))
    if q.region:
        uns.add("region")
    if q.sort and q.sort != "relevance":
        uns.add("sort")
    url = "https://www.deutsche-digitale-bibliothek.de/search/newspaper?" + urllib.parse.urlencode({"query": text})
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _solr_q(query, place):
    q = query.strip()
    if place and place.lower() not in q.lower():
        q = f"({q}) AND {place}"
    return f"plainpagefulltext:({q})"


def search(http, query, *, years=None, place=None, limit=20, q=None):
    native = compile_query(q)["params"] if q is not None else [("q", _solr_q(query, place))]
    params = [native[0], ("rows", max(1, min(limit, 100))), ("wt", "json"), ("fl", FL),
              ("hl", "true"), ("hl.fl", "plainpagefulltext"), ("hl.snippets", 3), ("hl.fragsize", 250),
              ("hl.simple.pre", "<em>"), ("hl.simple.post", "</em>")] + native[1:]
    if q is not None:
        query = compile_query(q)["query"]
    elif years and (years[0] or years[1]):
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
