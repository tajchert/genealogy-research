"""eGGSA South African Newspaper Extracts (newspapers.eggsa.org): volunteer transcriptions of births,
marriages, deaths, obituaries and other notices from about 40 newspapers (Cape, Natal, Eastern Cape, Free
State, Transvaal; mostly 19th century, some 20th). Full text, free, no login, no robots.txt (404).

Request: the site's own search box posts Elasticsearch JSON to /index.php/elasticsearch?size&from&type=_doc
(found Dec 2026); plain HTTP, no key. One hit = one transcription page (often a quarter of one paper);
fetch_text() returns the whole page's text.

Proved live Dec 2026 (hits.total): Smith 1354; John Smith AND 1291, OR 1919, phrase 112; Smith NOT John 63;
smit* 1517; fuzzy Smith 1489; Smith+title "Grahamstown Journal" 219; nonsense 0; size=100 returns 100.
Traps: diacritics are NOT folded (Muller 460, Müller 53), so both forms are ORed here; matching the `title`
field finds nothing (0), titles go through the article_category tag; the site's date fields are upload dates,
so there is no date filter: years are checked here against the years printed in the page title (pages whose
title has no year are kept). Not supported: proximity, sort by date, language, place of publication, region.
The site link (#ges:searchword=...) only fills the search box; press search there (seen in a browser, Dec 2026).
Raw queries use query_string (Smith OR Jones 1517, Smith AND NOT John 63). Extracts under 100 years old are
left out unless they read as death notices; extracts without a year are marked extra["recent_unknown"].
"""
import datetime
import json
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds, fold, query_years

BASE = "https://newspapers.eggsa.org"
ENDPOINT = BASE + "/index.php/elasticsearch"
PORTAL = {
    "id": "eggsa_newspapers", "name": "eGGSA South African newspaper extracts", "kinds": ["newspaper"],
    "regions": ["za", "diaspora"], "needs": "api", "key_env": None,
    "about": "South African notices",
    "status": "checked Dec 2026: open Elasticsearch behind the site's search box, transcribed notices, 1-2 s",
    "manual_url": BASE + "/#ges:searchword%3D{q}%26page%3D1",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "title"},
}
STATE = [{"terms": {"state": [1, 2]}}, {"terms": {"cat_state": [1, 2]}}]      # as the site sends them
_DEATH = re.compile(r"\b(died|deaths?|deceased|obituar\w*|funeral|in memoriam|passed away|oorlede|oorlye)\b", re.I)
_YEAR = re.compile(r"(?<!\d)(1[6-9]\d\d|20[0-2]\d)(?!\d)")


def _leaf(t, fuzzy=False):
    """One term -> ES clause on the page text."""
    t = t.strip().strip('"')
    if " " in t:
        return {"match_phrase": {"description": {"query": t}}}
    if re.search(r"[*?]", t):
        return {"wildcard": {"description": {"value": t.lower()}}}
    if fuzzy:
        return {"match": {"description": {"query": t, "fuzziness": "AUTO"}}}
    if fold(t) != t.lower():       # accented: the index keeps Müller and Muller apart
        return {"bool": {"should": [{"match": {"description": {"query": x}}} for x in (t, fold(t))]}}
    return {"match": {"description": {"query": t, "operator": "and"}}}


def _show(t):
    t = t.strip().strip('"')
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> Elasticsearch body. Dates are not applied by the server (see module docstring)."""
    uns, must, shown = set(), list(STATE), []
    words = list(q.all) + list(q.phrases) + ([q.place] if q.place else [])
    for terms, _ in q.near:
        words += list(terms)
        uns.add("near")
    if q.raw:                   # the user's own syntax (AND, OR, NOT, quotes, wildcards)
        words = []
        must.append({"query_string": {"query": q.raw, "default_field": "description", "default_operator": "AND"}})
        shown.append(q.raw)
    for t in words:
        must.append(_leaf(t, q.fuzzy))
        shown.append(_show(t))
    for g in ([] if q.raw else [g for g in q.any if g]):
        must.append({"bool": {"should": [_leaf(t, q.fuzzy) for t in g]}} if len(g) > 1 else _leaf(g[0], q.fuzzy))
        shown.append("(" + " OR ".join(map(_show, g)) + ")" if len(g) > 1 else _show(g[0]))
    if q.titles:
        tags = [{"match_phrase": {"taxonomy.article_category": t.strip()}} for t in q.titles]
        must.append({"nested": {"path": "taxonomy", "query": {"bool": {"should": tags}}}})
    body = {"query": {"bool": {"must": must}}}
    if q.exclude:
        body["query"]["bool"]["must_not"] = [_leaf(t) for t in q.exclude]
        shown += [f"NOT {_show(t)}" for t in q.exclude]
    lo, hi = date_bounds(q)
    if lo or hi:
        uns.add("date_day" if any(len(d) > 4 for d in (q.date_from, q.date_to) if d) else "date_year")
    for feat, v in (("language", q.language), ("pub_place", q.pub_place), ("region", q.region),
                    ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    text = " ".join(shown)
    return {"query": text, "params": {}, "body": body, "unsupported": sorted(uns),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def _plain_body(query, place):
    """Plain query string: quoted phrases stay phrases, other words are ANDed."""
    words = [t for t in re.findall(r'"[^"]+"|\S+', query) if t.upper() != "AND"]
    if place and fold(place) not in fold(query):
        words.append(f'"{place}"' if " " in place else place)
    return {"query": {"bool": {"must": STATE + [_leaf(t) for t in words]}}}


def _post(http, body, size):
    url = f"{ENDPOINT}?size={size}&from=0&type=_doc"
    data = http.post_json(url, body)
    try:
        return data["hits"]["total"]["value"], data["hits"]["hits"]
    except (KeyError, TypeError):
        raise FetchError(url, f"unexpected search response: {json.dumps(data)[:200]}") from None


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        body, query, years = dict(c["body"]), c["query"], query_years(q)
    else:
        body = _plain_body(query, place)
    body["_source"] = {"excludes": ["description"]}
    body["highlight"] = {"fields": {"description": {"number_of_fragments": 2, "fragment_size": 240,
                                                    "pre_tags": [""], "post_tags": [""]}}}
    lo, hi = years or (None, None)
    size = min(100, limit * 5) if (lo or hi) else min(100, limit)
    total, rows = _post(http, body, size)
    hits, dropped, private = [], 0, 0
    cutoff = datetime.date.today().year - 100
    for r in rows:
        src = r.get("_source", {})
        title = src.get("title", "").strip()
        found = sorted({int(y) for y in _YEAR.findall(title)})
        if found and ((lo and found[-1] < lo) or (hi and found[0] > hi)):
            dropped += 1
            continue
        tags = (src.get("taxonomy") or [{}])[0]
        paper = str(tags.get("article_category") or "").strip()
        snippet = " … ".join(clean_html(x) for x in r.get("highlight", {}).get("description", []))
        if found and found[-1] > cutoff and not _DEATH.search(f"{title} {snippet}"):
            private += 1               # may name living people
            continue
        hits.append(Hit(
            portal="eggsa_newspapers", query=query, kind="article", title=title,
            date=str(found[0]) if len(found) == 1 else "",
            url=f"{BASE}/{src.get('path', '').lstrip('/')}", snippet=snippet,
            holder="eGGSA (Genealogical Society of South Africa)", rights="transcription; cite page and paper",
            extra={"id": r.get("_id"), "paper": paper, "total": total, "title_years": found,
                   "period": str(tags.get("field_period") or "").strip()}))
        if not found:
            hits[-1].extra["recent_unknown"] = True
    if (lo or hi) and total > len(rows):
        http.note(f"years were checked on page titles of the first {len(rows)} of {total} matches only "
                  f"({dropped} outside the range)")
    if private:
        http.note(f"{private} extract(s) under 100 years old and not clearly death notices were left out "
                  "(privacy: deceased people only)")
    return hits[:limit]


def fetch_text(http, hit):
    if not hit.extra.get("id"):
        return ""
    _, rows = _post(http, {"query": {"ids": {"values": [hit.extra["id"]]}}}, 1)
    return clean_html(rows[0]["_source"].get("description", "")) if rows else ""
