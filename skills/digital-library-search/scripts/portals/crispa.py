"""CRISPA (University of Warsaw Library, formerly e-bUW) - full-text (OCR) search in ~480 000 objects: Warsaw and
provincial newspapers, official gazettes (Dziennik Urzędowy gubernii / województwa), books, prints.

Open JSON behind the site's own pages (checked Dec 2026): GET https://crispa.uw.edu.pl/api/search/object/text. It must be
asked with Accept: application/json. robots.txt closes only the PDF display and data/download paths, not used here.
fetch_text() reads /api/object/{id}/text and returns the pages where the match was found.

Proved live Dec 2026 (totalElements, capped at 10 000):
  "Jan Kowalski" 2 425 and Jan Kowalski (words ORed) 10 000: send ONE quoted phrase; "Kowalski" "Siedlce" is read as one
  phrase, so two terms cannot be ANDed; matching is stemmed (Kowalskiego = Kowalski) but accents matter (Wrobel 112);
  sort=date works in both directions (1814 / 2014 first). AND, -word, wildcards, fuzzy are not applied, and the text
  search takes no date, title or type filter (HTTP 406): years are checked on the returned hits.
  A phrase answers in 0.1-0.7 s; one common word takes 7-30 s, and 4 of them at once take 19-30 s each: go one by one.
"""
import re

from portal_common import Hit, date_bounds, fold, query_years

SITE = "https://crispa.uw.edu.pl"
API = SITE + "/api/search/object/text"
PORTAL = {
    "id": "crispa", "name": "CRISPA (University of Warsaw Library, full text)",
    "kinds": ["newspaper", "periodical", "book", "other"], "regions": ["pl"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON OCR search; phrases < 1 s, common single words up to 30 s",
    "manual_url": "https://crispa.uw.edu.pl/",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 1},
    "capabilities": {"phrase", "boolean", "sort"},
}
PAGE = 50
MAX_PAGES = 3          # with years: read up to 150 hits and keep those in range


def compile_query(q):
    """Query -> one phrase, or bare words (ORed, documents with more of them first). Everything else is post-filtered."""
    uns = set()
    words = [re.sub(r'[*?"]', "", t) for t in q.all]
    groups = [g for g in q.any if g]
    phrases = q.phrases + [t for t in words if " " in t]
    if q.raw:
        text = q.raw
    elif phrases:
        text = f'"{phrases[0]}"'
        if len(phrases) > 1:
            uns.add("phrase")
        if groups:
            uns.add("group")
    elif q.near:
        text = '"' + " ".join(q.near[0][0]) + '"'
        uns.add("near")
    elif words:
        text = " ".join(words)
        if groups:
            uns.add("group")
    elif groups:
        text = " ".join(re.sub(r'[*?"]', "", t) for t in groups[0])
        if any(" " in t for t in groups[0]):
            text = '"' + re.sub(r'[*?"]', "", next(t for t in groups[0] if " " in t)) + '"'
            uns.add("boolean")
        if len(groups) > 1:
            uns.add("group")
    else:
        text = q.place
    if any(re.search(r"[*?]", t) for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    lo, hi = date_bounds(q)
    if lo or hi:
        uns.add("date_year" if (not lo or lo[5:] == "01-01") and (not hi or hi[5:] == "12-31") else "date_day")
    for feat, v in (("not", q.exclude), ("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place),
                    ("language", q.language), ("region", q.region), ("near", q.near)):
        if v:
            uns.add(feat)
    params = {"phrase": text}
    if q.sort in ("date_asc", "date_desc"):
        params.update(sort="date", desc="true" if q.sort == "date_desc" else "false")
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": PORTAL["manual_url"]}


def _list(v):
    return v if isinstance(v, list) else [v] if v else []


def _kind(meta):
    t = meta.get("Type") or {}
    t = " ".join(str(x) for x in (t.values() if isinstance(t, dict) else _list(t))).lower()
    if re.search(r"gazeta|newspaper", t):
        return "newspaper"
    if re.search(r"czasopismo|periodical", t):
        return "periodical"
    return "book" if re.search(r"książka|book|druk", t) else "other"


def _year(date):
    m = re.search(r"1[5-9]\d\d|20\d\d", date)
    return int(m.group(0)) if m else None


def search(http, query, *, years=None, place=None, limit=20, q=None):
    """years: hits out of range are dropped after the request (the first 150 hits are read); place cannot be combined."""
    if q is not None:
        c = compile_query(q)
        query, params, years, place = c["query"], c["params"], query_years(q), q.place
    else:
        params = {"phrase": query}
    if place and place.lower() not in query.lower():
        http.note(f"CRISPA cannot AND a second term: '{place}' was not applied")
    if '"' not in query and len(query.split()) > 1:
        http.note("CRISPA ORs unquoted words: use one quoted phrase")
    ranged = bool(years and (years[0] or years[1]))
    size = PAGE if ranged else max(1, min(limit, 100))
    hits, total = [], None
    for page in range(MAX_PAGES if ranged else 1):
        data = http.get_json(API, params={**params, "page": page, "size": size, "sampled": "false"})
        total = data.get("totalElements") or 0
        for d in data.get("content") or []:
            meta = d.get("mainMetadata") or {}
            date = ", ".join(map(str, _list(meta.get("Date"))))
            y = _year(date)
            if ranged and (y is None or y < (years[0] or 0) or y > (years[1] or 9999)):
                continue
            frags, pages = [], []
            for f in d.get("found") or []:
                frags += f.get("textFragmentsWithHighlighting") or []
                pages += [x["fileNumber"] for x in f.get("linkedFiles") or [] if x.get("fileNumber") is not None]
            snippet = re.sub(r"\s+", " ", " … ".join(frags[:3]).replace("<em>", "**").replace("</em>", "**"))
            pages = sorted(set(pages))
            hits.append(Hit(
                portal="crispa", query=query, title=str(meta.get("Title") or "(untitled)"),
                url=f"{SITE}/object/files/{d['id']}/display/Default", date=date, kind=_kind(meta), snippet=snippet,
                holder="Biblioteka Uniwersytecka w Warszawie", signature="; ".join(map(str, _list(meta.get("Source")))),
                rights="; ".join(map(str, _list(meta.get("Rights AccessRights")))),
                page="scan " + ", ".join(map(str, pages[:5])) if pages else "",
                extra={"objectId": d["id"], "pages": pages, "periodicalId": d.get("periodicalId"),
                       "private": bool(d.get("private")), "total": total}))
        if len(hits) >= limit or (page + 1) * size >= total:
            break
    if ranged and total and total > MAX_PAGES * size and len(hits) < limit:
        http.note(f"years checked on the first {MAX_PAGES * size} of {total} hits only; use sort date_asc / date_desc")
    return hits[:limit]


def fetch_text(http, hit):
    """OCR of the pages with the match (at most 5), or of the whole object when none can be told."""
    body = http.get_text(f"{SITE}/api/object/{hit.extra['objectId']}/text")
    parts = re.split(r"## SOURCE METADATA START", body)
    pages = {}
    for p in parts[1:]:
        n = re.search(r"# PAGE_NUMBER:\s*(\d+)", p)
        text = re.split(r"## SOURCE TEXT START\s*", p)[-1]
        pages[int(n.group(1)) if n else len(pages) + 1] = re.split(r"\s*## SOURCE TEXT END", text)[0].strip()
    words = {fold(w) for w in re.findall(r"\*\*(.+?)\*\*", hit.snippet)}
    score = {p: sum(w in fold(t) for w in words) for p, t in pages.items()}
    for p in hit.extra.get("pages") or []:
        if score.get(p):
            score[p] += 100
    best = sorted((p for p in pages if score[p]), key=lambda p: (-score[p], p))[:5]
    return "\n\n".join(f"[scan {p}]\n{pages[p]}" for p in sorted(best) or pages) if pages else body
