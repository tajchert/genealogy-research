"""Digipress (Bayerische Staatsbibliothek, digipress.digitale-sammlungen.de): historic German-language press.

Full-text search over ~1 800 titles (Bavarian, German, Austrian, Polish-German and many foreign papers), 1500-1950,
OCR snippets with highlighted words per hit. One hit = one issue (kind "issue") with the page hits as snippets.
Plain server-rendered HTML, no key, no wall (~0.9 s per page of results, ~0.8 MB), checked Dec 2026.

  GET /search/extended?content=<query>&place=&fromDay&fromMonth&fromYear&untilDay&untilMonth&untilYear
                      &sort=relevance|chroasc|chrodesc|alphaasc|alphadesc&rows=N&start=<page index>
  GET /search/simple?q=...        (same index, fewer fields)

Proved live, "Siedlce": 1 560 hits; "Siedlce Lublin" (a phrase) 6; Siedlce AND Lublin 530; Siedlce NOT Lublin 1 030;
Siedl* 14 994; "Siedlce Lublin"~5 106; (a OR b) groups; fromYear=1914&untilYear=1918 19; place=Wien (place of
publication) 85; 20-30 Nov 1864 7, 26-30 Nov 1864 6 (day dates); sort=chroasc starts with 1804. Send BOTH from and
until: a from alone acts as that one year. Anubis challenges "Mozilla" agents, so requests send an honest tool UA. Not supported: title (the multi-select field's name was not found),
fuzzy, language, region. The Fraktur long s (ſ) is in the OCR: search the plain spelling, the index folds it.
Paging (proved live Dec 2026): `start` is the page index in pages of `rows` (start=1 is the second page); rows is
capped at 20, so search() pages (at most MAX_PAGES) until `limit` hits are in or the results end.
Lucene reserved characters in structured terms and phrases (+ - ! ( ) { } [ ] ^ " ~ : \\ /) are escaped; the
wildcards * ? are kept and a raw query (--raw) passes unchanged.
Recording fixtures: result links carry a `;jsessionid=...`; `scrub()` replaces it with a placeholder and search()
re-saves the recorded fixture scrubbed (see _scrub_recording).
"""
import html as _html
import json
import os
import re
import urllib.parse

from portal_common import Hit, WallError, _canon_url, clean_html, date_bounds, fold, request_key

BASE = "https://digipress.digitale-sammlungen.de"
PORTAL = {
    "id": "digipress", "name": "Digipress (BSB, historic German-language press)", "kinds": ["newspaper"],
    "regions": ["de", "at", "pl", "cz", "ch"], "needs": "api", "key_env": None,
    "about": "Bavarian and other German-language press 1500-1950, issue level",
    "status": "checked Dec 2026: server-rendered HTML search + OCR snippets, ~0.9 s, no wall; no title filter",
    "manual_url": BASE + "/search/simple?q={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "near", "date_day", "date_year", "pub_place",
                     "sort"},
}
SORTS = {"date_asc": "chroasc", "date_desc": "chrodesc"}
MAX_ROWS = 20
MAX_PAGES = 5
# Anubis proof-of-work page for "Mozilla/..." agents (the runner's default); an honest tool agent is let through.
UA = {"User-Agent": "genealogy-research-skill/1.0 (polite research tool)"}


def scrub(body):
    """Replace the servlet session id in result links with a fixed placeholder, for fixtures."""
    return re.sub(r"(?i)(;jsessionid=)[^?\"'&\s<>;]+", r"\g<1>SESSIONID", body or "")


def _scrub_recording(http, url, params=None):
    """When the runner records fixtures (--record), rewrite the one just saved with the session id scrubbed."""
    rec = getattr(http, "record_dir", None)
    if not rec:
        return
    path = os.path.join(rec, getattr(http, "portal", None) or "misc",
                        request_key("GET", _canon_url(url, params)) + ".json")
    try:
        with open(path, encoding="utf-8") as f:
            fx = json.load(f)
        fx["body"] = scrub(fx.get("body"))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(fx, f, ensure_ascii=False, indent=1)
    except (OSError, ValueError):
        pass


def _get(http, url, params=None):
    body = http.get_text(url, params=params, headers=UA)
    _scrub_recording(http, url, params)
    if "Making sure you" in body[:3000] and "not a bot" in body[:3000]:     # Anubis still challenges: a real wall
        raise WallError(url, "Anubis proof-of-work challenge")
    return body


_LUCENE = re.compile(r'([+\-!(){}\[\]^"~:\\/&|])')


def _esc(t):
    """Escape Lucene reserved characters in a term; the wildcards * and ? stay."""
    return _LUCENE.sub(r"\\\1", t)


def _phr(t):
    """A quoted phrase: inside quotes only " and \\ need escaping."""
    return '"' + re.sub(r'(["\\])', r"\\\1", t) + '"'


def _t(t):
    t = t.strip()
    return _phr(t) if " " in t else _esc(t)


def compile_query(q):
    """Query -> /search/extended params (content is Lucene: AND / OR / NOT, groups, "phrase", "a b"~N, wildcards).
    Not applied: title, fuzzy, language, region (post-filtered)."""
    uns, cl = set(), [_t(t) for t in q.all] + [_phr(p) for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_t(t) for t in g) + ")" if len(g) > 1 else _t(g[0]))
    for terms, dist in q.near:
        if any("*" in t or "?" in t for t in terms):
            cl.append("(" + " AND ".join(_t(t) for t in terms) + ")")
            uns.add("near")
        else:
            cl.append(_phr(" ".join(terms)) + (f"~{int(dist)}" if dist else ""))
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_t(q.place))
    text = q.raw or (" AND ".join(cl) + "".join(f" NOT {_t(t)}" for t in q.exclude)).strip()
    params = [("content", text)]
    lo, hi = date_bounds(q)
    if lo or hi:
        ly, lm, ld = (lo or "1500-01-01").split("-")
        hy, hm, hd = (hi or "2025-12-31").split("-")
        params += [("fromDay", int(ld)), ("fromMonth", int(lm)), ("fromYear", int(ly)),
                   ("untilDay", int(hd)), ("untilMonth", int(hm)), ("untilYear", int(hy))]
    if q.pub_place:
        params.append(("place", q.pub_place))
    if q.sort in SORTS:
        params.append(("sort", SORTS[q.sort]))
    for feat, v in (("title", q.titles), ("fuzzy", q.fuzzy), ("language", q.language), ("region", q.region)):
        if v:
            uns.add(feat)
    url = BASE + "/search/extended?" + urllib.parse.urlencode(params + [("rows", 10)])
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def parse_results(page):
    """-> (total, [hit dicts]) from a result page."""
    m = re.search(r'titleAccessory">\s*([\d.,]+)\s*Treffer', page)
    total = int(re.sub(r"\D", "", m.group(1))) if m else 0
    out = []
    for blk in re.split(r'<div class="row searchresult">', page)[1:]:
        a = re.search(r'<a class="srTitle"\s+href="([^"]+)">(.*?)</a>', blk, re.S)
        if not a:
            continue
        href = re.sub(r";jsessionid=[^?\"]*", "", _html.unescape(a.group(1)))
        date = re.search(r'srTitleAccessory">([^<]*)<', blk)
        fields = dict((clean_html(k), clean_html(v)) for k, v in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", blk, re.S))
        n = re.search(r"Anzahl der Treffer:\s*(\d+)", blk)
        snips, seen = [], set()
        for t in re.findall(r'class="snippet-highlight"[^>]*title="([^"]*)"', blk):
            t = re.sub(r"\s+", " ", _html.unescape(_html.unescape(t))).strip()
            if t and t not in seen:
                seen.add(t)
                snips.append(t.replace("<em>", "[").replace("</em>", "]"))
        pg = re.search(r'/view/[^"?]+\?page=(\d+)', _html.unescape(blk))
        img = re.search(r'src="(https://api\.digitale-sammlungen\.de/iiif/[^"]+)"', blk)
        out.append({"title": clean_html(a.group(2)), "href": href, "date": date.group(1) if date else "",
                    "fields": fields, "hits": int(n.group(1)) if n else None, "snippets": snips,
                    "page": pg.group(1) if pg else "", "image": img.group(1) if img else ""})
    return total, out


def _iso(d):
    m = re.match(r"(\d\d)\.(\d\d)\.(\d{4})$", d or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else d or ""


def search(http, query, *, years=None, place=None, limit=20, q=None):
    advanced = q is not None
    if advanced:
        params = list(compile_query(q)["params"])
    else:
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        params = [("content", text)]
        if years and (years[0] or years[1]):
            params += [("fromDay", 1), ("fromMonth", 1), ("fromYear", years[0] or 1500),
                       ("untilDay", 31), ("untilMonth", 12), ("untilYear", years[1] or 2025)]
    rows = max(1, min(limit, MAX_ROWS))
    text = dict(params)["content"]
    hits, seen = [], set()
    for pg_no in range(MAX_PAGES):
        page = _get(http, BASE + "/search/extended", params + [("rows", rows)] + ([("start", pg_no)] if pg_no else []))
        total, items = parse_results(page)
        for it in items:
            if it["href"] in seen:
                continue
            seen.add(it["href"])
            f = it["fields"]
            hits.append(Hit(
                portal="digipress", query=text, title=it["title"],
                url=BASE + it["href"] + (f"?page={it['page']}" if it["page"] else ""), date=_iso(it["date"]),
                kind="issue", snippet=" … ".join(it["snippets"][:2])[:500], image_url=it["image"],
                holder="BSB Digipress", signature=it["href"].rsplit("/", 1)[-1].split("?")[0], page=it["page"],
                extra={"published": f.get("Erschienen", ""), "distribution": f.get("Verbreitungsort(e)", ""),
                       "hitsInIssue": it["hits"], "snippets": it["snippets"], "total": total, "query": text,
                       "advanced": advanced}))
        if len(hits) >= limit or len(items) < rows or (pg_no + 1) * rows >= total:
            break
    return hits[:limit]


def fetch_text(http, hit):
    """The OCR snippets of the hit (words around the match, highlighted with [..]); the full page text needs
    the reader, which is a JavaScript viewer."""
    sn = hit.extra.get("snippets") or []
    return "\n\n".join(f"[page {hit.page}] {s}" for s in sn) if sn else hit.snippet
