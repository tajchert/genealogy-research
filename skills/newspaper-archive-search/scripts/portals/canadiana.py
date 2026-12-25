"""Canadiana (canadiana.ca, CRKN): early Canadian periodicals, newspapers, books and documents to about 1920.

GET https://www.canadiana.ca/search/browsable?q0.0=WORD&q1.0=WORD&df=1900&dt=1920[&so=oldest|newest]
Server-rendered HTML, 10 per page (/search/browsable/2?...). Hits are whole documents, not pages.

Measured (checked Dec 2026): in ONE box only the FIRST word counts (John+Smith 53,889 = John; Smith+Zzqxv =
Smith 29,783). AND = separate rows (q0.0=Smith&q1.0=John 26,260); OR = columns of one row (q0.0=Kowalski&
q0.1=Zakrzewski 37 vs 27); NOT = "-word" in its own row (3,523 = 29,783 - 26,260); "quoted phrase" works
(3,576); Kowalsk* 43 vs 27; df/dt years work; Lukasiewicz 1 vs Łukasiewicz 0 (diacritics matter).
The old /search?q= URL ignores the words. The site announces a new beta platform.
robots.txt: bans ClaudeBot, Claude-Web and anthropic-ai by name ("AI training and retrieval crawlers"), not
Claude-User or Claude-SearchBot; "*" disallows /search and /file with Crawl-delay 10.
"""
import html
import re
import urllib.parse

from portal_common import FEATURES, FetchError, Hit, clean_html, date_bounds, fold, query_features

BASE = "https://www.canadiana.ca"
PAGE = 10
PORTAL = {
    "id": "canadiana", "name": "Canadiana (early Canadian print)", "kinds": ["newspaper"], "regions": ["ca"],
    "needs": "api", "key_env": None,
    "about": "early Canadian print, few newspapers",
    "status": "checked Dec 2026: HTML search, document-level hits; robots bans Claude training/crawler agents",
    "manual_url": BASE + "/search/browsable?q0.0={q}",
    "syntax": {"or": None, "wildcard": "*", "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "date_year", "sort"},
}


def _term(t):
    t = re.sub(r'["()]', " ", t).strip().lstrip("-")
    return f'"{t}"' if " " in t else t


def _rows(text):
    """Query text -> rows (AND) of alternatives (OR): one box per word or "phrase", (A OR B) is one row,
    NOT x and -x become a -x row."""
    rows, group, has_or, join, negate = [], None, False, False, False
    for t in re.findall(r'-?"[^"]*"|\(|\)|[^\s()"]+', text):
        if t == "(":
            group, has_or = [], False
        elif t == ")":
            if group:
                rows += [group] if has_or else [[w] for w in group]
            group = None
        elif t == "OR":
            has_or = True
            join = group is None and bool(rows)
        elif t == "AND":
            if group is not None:
                raise FetchError(BASE, "AND inside brackets cannot be expressed in this search")
        elif t == "NOT":
            negate = True
        else:
            word = _term(t.lstrip("-"))
            if negate or t.startswith("-"):
                rows.append([f"-{word}"])
                negate = False
            elif group is not None:
                group.append(word)
            elif join:
                rows[-1].append(word)
            else:
                rows.append([word])
            join = False
    if group:
        rows += [group] if has_or else [[w] for w in group]
    return rows


def _params(rows):
    """Rows -> q{i}.{j}, adding the spelling without diacritics (the index keeps what was printed or OCR'd)."""
    def plain(w):
        return fold(w) if fold(w) != w.lower() else w

    out = []
    for row in rows:
        if row[0].startswith("-"):                       # exclude both spellings, one row each
            out += [[w] for w in dict.fromkeys(row + [plain(w) for w in row])]
        else:
            out.append(list(dict.fromkeys(row + [plain(w) for w in row])))
    return out, {f"q{i}.{j}": w for i, row in enumerate(out) for j, w in enumerate(row)}


def compile_query(q):
    """Each AND term gets its own row q{i}.0, OR alternatives are q{i}.{j}, NOT is -word, years df/dt."""
    uns = set()
    rows = [[_term(t)] for t in q.all] + [[_term(p)] for p in q.phrases]
    rows += [list(dict.fromkeys(_term(t) for t in g)) for g in q.any if g]
    for terms, _ in q.near:
        rows += [[_term(t)] for t in terms]
        uns.add("near")
    if q.place:
        rows.append([_term(q.place)])
    if q.raw:
        rows = _rows(q.raw)
    for t in q.exclude:
        word = _term(t)
        if " " in word:
            uns.add("not")
        else:
            rows.append([f"-{word}"])
    rows, p = _params(rows)
    lo, hi = date_bounds(q)
    if lo:
        p["df"] = lo[:4]
    if hi:
        p["dt"] = hi[:4]
    if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
        uns.add("date_day")
    if q.sort == "date_asc":
        p["so"] = "oldest"
    elif q.sort == "date_desc":
        p["so"] = "newest"
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("pub_place", q.pub_place),
                    ("language", q.language), ("region", q.region)):
        if v:
            uns.add(feat)
    shown = " AND ".join("(" + " OR ".join(r) + ")" if len(r) > 1 else r[0] for r in rows)
    return {"query": shown, "params": p, "unsupported": sorted(uns, key=FEATURES.index),
            "url": BASE + "/search/browsable?" + urllib.parse.urlencode(p)}


def _from_string(query, years, place):
    rows = _rows(query)
    if place and place.lower() not in query.lower():
        rows.append([_term(place)])
    p = _params(rows)[1]
    if years and years[0]:
        p["df"] = str(years[0])
    if years and years[1]:
        p["dt"] = str(years[1])
    return p


def parse(body, url):
    """(total, [(url, title, description, {field: value})]). Anything unrecognised raises, never an empty list."""
    text = re.sub(r"\s+", " ", clean_html(body))
    m = re.search(r"([\d,]+) results? for", text)
    if not m:
        if "No results" in text:
            return 0, []
        raise FetchError(url, "unrecognised page (no result count)")
    items = []
    for block in re.findall(r'<section class="[^"]*search-item[^"]*".*?</section>', body, re.S):
        a = re.search(r'<h3[^>]*>.*?<a href="([^"]*/view/[^"]+)"[^>]*>(.*?)</a>.*?</h3>', block, re.S)
        if not a:
            continue
        fields = {clean_html(k).strip(": "): " ".join(clean_html(v).split())
                  for k, v in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", block, re.S)}
        after = block[a.end():].split("<dl", 1)[0]
        after = re.sub(r"<script.*?</script>|<svg.*?</svg>|<span class=\"sr-only\">.*?</span>", " ", after, flags=re.S)
        items.append((urllib.parse.urljoin(BASE, html.unescape(a.group(1))), " ".join(clean_html(a.group(2)).split()),
                      " ".join(clean_html(after).split("Searching for")[0].split()), fields))
    total = int(m.group(1).replace(",", ""))
    if total and not items:
        raise FetchError(url, f"{total} results announced but none parsed (page layout changed?)")
    return total, items


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params, query = c["params"], c["query"]
    else:
        params = _from_string(query, years, place)
    if not any(k.startswith("q") for k in params):
        return []
    hits = []
    for page in (1, 2, 3):
        path = "/search/browsable" + (f"/{page}" if page > 1 else "")
        total, items = parse(http.get_text(BASE + path, params), BASE + path)
        for url, title, desc, f in items:
            published = f.get("Published") or desc
            year = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", published)
            hits.append(Hit(portal=PORTAL["id"], query=query, title=title, url=url,
                            date=year.group(1) if year else "", kind="other", snippet="",
                            extra={"about": desc[:300], "total": total, "fields": f}))
        if len(hits) >= min(limit, total) or len(items) < PAGE:
            break
    return hits[:limit]
