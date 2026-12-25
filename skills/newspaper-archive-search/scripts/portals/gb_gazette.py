"""The Gazette (London, Edinburgh, Belfast Gazettes): official notices, open JSON search, no key.

For emigrants: naturalisation lists, deceased estates, bankruptcies, name changes, military awards.
robots.txt asks Crawl-delay 10 and disallows /notice/*/data.* files; the search data.json used here is not
disallowed. One request per search, one Hit = one notice or issue page.

Proved live Dec 2026 (f:total): Kowalski 973; "Jan Kowalski" 2; Jan Kowalski 157 (AND); Kowalski OR Kowalska
1076; Kowalski NOT Jan 816 (= 973-157; `-Jan` gives 823, not used); (Kowalski OR Kowalska) AND Jan 161;
nonsense 0; Kowalsk* 14, so wildcards do NOT work; Wiśniewski 1 vs Wisniewski 590 (not folded, both searched).
start-publish-date / end-publish-date (ISO day) 1946-1960 85, one month 1, open ends work;
sort-by=oldest-date|latest-date; results-page-size max 100.
TRAP: from = to (one day) is answered by a redirect that loses the page size, so the path form is requested.
"""
import re
import unicodedata
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds

BASE = "https://www.thegazette.co.uk"
PORTAL = {
    "id": "gb_gazette", "name": "The Gazette (UK official notices)", "kinds": ["newspaper"],
    "regions": ["gb"], "needs": "api", "key_env": None,
    "about": "UK official notices, link to the PDF page",
    "status": "checked Dec 2026: open JSON search over London, Edinburgh and Belfast Gazettes",
    "manual_url": BASE + "/all-notices/notice?text={q}",
    "syntax": {"or": "OR", "wildcard": None, "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "date_day", "date_year", "sort"},
}


def _forms(t):
    t = re.sub(r'["*?]', "", t).strip()
    q = lambda s: f'"{s}"' if " " in s else s
    plain = "".join(c for c in unicodedata.normalize("NFD", t.translate(str.maketrans("łŁ", "lL")))
                    if not unicodedata.combining(c))
    return list(dict.fromkeys([q(t), q(plain)]))


def _wild(t):
    return bool(re.search(r"[*?]", t))


def _or(terms):
    terms = [t for t in terms if not _wild(t)] or terms
    out = list(dict.fromkeys(f for t in terms for f in _forms(t)))
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def compile_query(q):
    """Query -> text (phrases, AND, OR groups, NOT), ISO publish dates, sort-by. Wildcard, fuzzy, proximity (words
    are just ANDed), title, place of publication, language and region are not applied."""
    uns = set()
    if any(_wild(t) for t in list(q.all) + [x for g in q.any for x in g]):
        uns.add("wildcard")
    stripped = [t for t in q.all if _wild(t)] + [t for g in q.any if g and all(map(_wild, g)) for t in g]
    parts = [_or([t]) for t in q.all] + [_or([p]) for p in q.phrases] + [_or(g) for g in q.any if g]
    for ts, _ in q.near:
        parts += [_or([t]) for t in ts]
        uns.add("near")
    if q.place:
        parts.append(_or([q.place]))
    text = q.raw or " AND ".join(parts)
    text += "".join(f" NOT {f}" for t in q.exclude for f in _forms(t))
    params = {"text": text.strip()}
    lo, hi = date_bounds(q)
    if lo:
        params["start-publish-date"] = lo
    if hi:
        params["end-publish-date"] = hi
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place),
                    ("language", q.language), ("region", q.region)):
        if v:
            uns.add(feat)
    if q.sort in ("date_asc", "date_desc"):
        params["sort-by"] = "oldest-date" if q.sort == "date_asc" else "latest-date"
    return {"query": text.strip(), "params": params, "stripped": stripped, "unsupported": sorted(uns),
            "url": BASE + "/all-notices/notice?" + urllib.parse.urlencode(params)}


def _snippet(content, query, width=170):
    """Notices are long name lists: cut around the longest query word found."""
    text = clean_html(re.sub(r"</?(em|strong)\b[^>]*>", "", content))
    low = text.lower()
    words = sorted((w for w in re.findall(r"\w{3,}", query.lower()) if w not in ("and", "not")), key=len,
                   reverse=True)
    at = next((low.find(w) for w in words if w in low), 0)
    return text[max(0, at - width):at + width].strip()


def _plain(text):
    """Plain --query: add the unaccented spelling of every Polish word or phrase; NOT x -> NOTx."""
    def one(m):
        no, tok = m.group(1), m.group(2)
        if tok in ("OR", "AND", "NOT"):
            return m.group(0)
        tail = re.search(r"(~\d*)?$", tok).group(0)
        forms = [f + tail for f in _forms(tok[:len(tok) - len(tail)])]
        if tok.startswith('"'):
            forms = [f if f.startswith('"') else f'"{f[:len(f) - len(tail)]}"{tail}' for f in forms]
        if no:
            return " ".join("NOT " + f for f in forms)
        return forms[0] if len(forms) == 1 else "(" + " OR ".join(forms) + ")"
    return re.sub(r'(?<![^\s(])(NOT\s+|-)?("[^"]*"(?:~\d+)?|[^\s()"]+)', one, text) if re.search(
        "[ąćęłńóśźż]", text, re.I) or "NOT " in text else text


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        query, params, stripped = c["query"], dict(c["params"]), c["stripped"]
    else:
        text = query if not place or place.lower() in query.lower() else f"{query} {place}"
        text = re.sub(r"[^\s()]*[*?][^\s()]*\s+OR\s+|\s+OR\s+[^\s()]*[*?][^\s()]*", "", text)
        stripped = [t for t in re.findall(r"[^\s()\"]+", text) if _wild(t)]
        params = {"text": _plain(re.sub(r"[*?]", "", text))}
    if stripped:
        http.note(f"gb_gazette: no wildcards here, searched only the whole word for {', '.join(stripped)}; "
                  "give the full name forms")
    if q is None and years:
        if years[0]:
            params["start-publish-date"] = f"{years[0]}-01-01"
        if years[1]:
            params["end-publish-date"] = f"{years[1]}-12-31"
    url = BASE + "/all-notices/notice/data.json"
    day = params.get("start-publish-date")
    if day and day == params.get("end-publish-date"):
        url = f"{BASE}/all-notices/publish-date/{day}/notice/data.json"
        del params["start-publish-date"], params["end-publish-date"]
    params.update({"results-page": 1, "results-page-size": min(limit, 100)})
    d = http.get_json(url, params=params)
    if not isinstance(d, dict) or "f:total" not in d:
        raise FetchError(url, "unexpected response (no f:total)")
    entries = d.get("entry") or []
    entries = [entries] if isinstance(entries, dict) else entries
    hits = []
    for e in entries[:limit]:
        links = e.get("link") or []
        links = [links] if isinstance(links, dict) else links
        pdf = next((x.get("@href", "") for x in links if x.get("@href", "").endswith(".pdf")), "")
        page_url = e.get("id") or ""
        title = clean_html(str(e.get("title") or "?"))
        page = re.search(r"Page (\d+)", title)
        hits.append(Hit(
            portal="gb_gazette", query=query, kind="article", title=title, date=str(e.get("published") or "")[:10],
            url=urllib.parse.urljoin(BASE, pdf or page_url), snippet=_snippet(str(e.get("content") or ""), query),
            page=int(page.group(1)) if page else None, holder="The Gazette",
            rights="Open Government Licence", extra={"notice": page_url, "total": int(d["f:total"])}))
    return hits
