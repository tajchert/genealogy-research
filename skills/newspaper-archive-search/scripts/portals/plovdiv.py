"""Digital library of the Ivan Vazov National Library, Plovdiv (digital.libplovdiv.com): Bulgarian newspapers and
journals from the 19th century on, OCR full text, including the State Gazette (Държавен вестник: court, name and
business notices).

Open JSON API used by the site itself, no key (checked Dec 2026), 2 s:
  POST /api/object/search  {"search":[{"match":{"_t":"ct:PeriodicalIssue"}}],"content":"...","fts":["content"],
                            "sort":{"issue.year":1},"skip":0,"limit":N,"add":{...}}  (1 000 with a year filter)
One hit = one issue (title, number, date). NO snippet and no text: the PDFs live under /asset/default/, which
robots.txt closes to all robots, so there is no fetch_text; open the hit and read the PDF in the browser.

Proved live by counts of issues: Иванов = иванов 19 675, Ivanov (Latin) 94, so search in Cyrillic; words are
ANDed (Иван Иванов 17 172); phrase "Иван Иванов" 1 477; OR is | (Ковалски | Ковальски 254 = 253 + 1; the word
OR is searched as a word: 744); Иванов -Петров 5 773; Ковалск* 297 > Ковалски 253; nonsense gives {}; sort by
year works.
Traps: an unbalanced quote answers {} (a false "no match"), so it is refused here; a year filter in
"match" is ignored or empties the result, so years are filtered here, on at most 1 000
issues read oldest first (newest first with sort=date_desc); a common name is cut off, and that is reported.
Not supported: brackets (not tested), proximity, fuzzy, title, language, place of publication.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, date_bounds

BASE = "https://digital.libplovdiv.com"
API = BASE + "/api/object/search"
CAP = 1000
PORTAL = {
    "id": "plovdiv", "name": "Ivan Vazov Library Plovdiv, periodicals (Bulgaria)", "kinds": ["newspaper"],
    "regions": ["bg"], "needs": "api", "key_env": None,
    "about": "Bulgarian periodicals",
    "status": "checked Dec 2026: open JSON search over OCR text, issue-level hits without snippets, 2 s; Cyrillic",
    "manual_url": BASE + "/bg/v/periodicals?q:content={q}&q:fts=content,mapped,meta#result",
    "syntax": {"or": "|", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "not", "wildcard", "date_day", "date_year", "sort"},
}


def _term(t):
    t = re.sub(r'["()|]', " ", t).strip().lstrip("-")
    return f'"{t}"' if " " in t else t


def _body(text, newest=False):
    return {"search": [{"match": {"_t": "ct:PeriodicalIssue"}}], "skip": 0, "limit": CAP, "content": text,
            "fts": ["content"], "sort": {"issue.year": -1 if newest else 1},
            "add": {"year": "$issue.year", "date": "$issue.date"}}


def compile_query(q):
    """Query -> the content string. One OR group is applied only when it is the whole query."""
    uns = set()
    words = [_term(t) for t in q.all] + [_term(p) for p in q.phrases]
    for terms, _ in q.near:
        words += [_term(t) for t in terms]
        uns.add("near")
    if q.place:
        words.append(_term(q.place))
    groups = [g for g in q.any if g]
    if len(groups) == 1 and len(groups[0]) > 1 and not words and not q.exclude:
        words = [" | ".join(_term(t) for t in groups[0])]
    else:
        for g in groups:
            words.append(_term(g[0]))
            if len(g) > 1:
                uns.add("group")
    text = q.raw or " ".join(dict.fromkeys(w for w in words if w))
    text += "".join(f" -{_term(t)}" for t in q.exclude)
    for feat, v in (("fuzzy", q.fuzzy), ("title", q.titles), ("language", q.language), ("pub_place", q.pub_place),
                    ("region", q.region)):
        if v:
            uns.add(feat)
    url = BASE + "/bg/v/periodicals?" + urllib.parse.urlencode({"q:content": text,
                                                                "q:fts": "content,mapped,meta"}) + "#result"
    return {"query": text, "body": _body(text, q.sort == "date_desc"), "unsupported": sorted(uns), "url": url}


def _value(o, key):
    v = o.get(key)
    return v.get("_v") if isinstance(v, dict) else v


def _iso(o):
    """"26.04.1911" / "10.1895" / year only -> ISO at that precision; "" if the record has no date."""
    m = re.fullmatch(r"(?:(?:(\d{1,2})\.)?(\d{1,2})\.)?(\d{4})", str(_value(o, "date") or "").strip())
    if not m:
        return str(_value(o, "year") or "")
    day, month, year = m.groups()
    return "-".join([year] + [f"{int(x):02d}" for x in (month, day) if x])


def search(http, query, *, years=None, place=None, limit=20, q=None):
    lo = hi = ""
    if q is not None:
        c = compile_query(q)
        body, query, url = c["body"], c["query"], c["url"]
        lo, hi = date_bounds(q)
    else:
        words = re.findall(r'"[^"]+"|[^\s"]+', query)
        parts = ["|" if w == "OR" else w for w in words if w != "AND"]
        if place and place.lower() not in query.lower():
            parts.append(_term(place))
        body = _body(" ".join(parts))
        url = BASE + "/bg/v/periodicals?" + urllib.parse.urlencode({"q:content": body["content"]})
        if years:
            lo = f"{years[0]}-01-01" if years[0] else ""
            hi = f"{years[1]}-12-31" if years[1] else ""
    if body["content"].count('"') % 2:
        raise FetchError(API, "unbalanced quote: the API answers it with a false 'no match'")
    body = dict(body, limit=CAP if lo or hi else limit)
    data = http.post_json(API, json_body=body)
    if data == {}:  # the API answers a search with no match with an empty object
        return []
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise FetchError(API, "unexpected response (no result list)")
    rows, total = data["data"], data.get("count") or 0
    hits = []
    for o in rows:
        if "_id" not in o or "_title" not in o:
            raise FetchError(API, "unexpected record without id or title")
        iso = _iso(o)
        title = o["_title"]
        title = title.get("_v") if isinstance(title, dict) else title
        first = last = iso
        if not iso:         # undated records (sorted first) often name the volume's years: "(1943-1944)"
            m = re.search(r"\((\d{4})(?:\s*[-–/]\s*(\d{4}))?\)", str(title))
            if m:
                iso = first = m.group(1)
                last = m.group(2) or first
        # compare at the precision of the date: a year-only issue matches any day of that year
        if first and ((lo and last < lo[:len(last)]) or (hi and first > hi[:len(first)])):
            continue
        hits.append(Hit(
            portal="plovdiv", query=query, kind="issue", title=title,
            date=iso, url=f"{BASE}/bg/view/{o['_id']}",
            snippet="words found somewhere in this issue (no text preview); read the PDF",
            holder="Народна библиотека „Иван Вазов“, Пловдив",
            extra={"total": total, "search_url": url}))
    newest = body["sort"]["issue.year"] < 0
    edge = str(_value(rows[-1], "year") or "") if rows else ""
    if (lo or hi) and total > len(rows) and not (edge and (newest and lo and edge < lo[:4] or not
        newest and hi and edge > hi[:4])):
        http.note(f"Plovdiv: only {len(rows)} of {total} issues read (by year, "
                  f"{'newest' if newest else 'oldest'} first, up to {edge}); add words to narrow")
    return hits[:limit]
