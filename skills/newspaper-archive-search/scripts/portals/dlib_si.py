"""dLib.si (Digital Library of Slovenia, NUK): newspapers, journals and books, OCR full text. Besides Slovene
titles it holds German papers of Carniola/Styria (Laibacher Zeitung, Mariborer Zeitung) and US Slovene papers
(Amerikanski Slovenec, Ameriška domovina, Enakopravnost).

Open HTML search, no key, no robots.txt (checked Dec 2026), 1-10 s:
  GET /results/?query='fts=a@AND@fts=b@AND@date=193*'&pageSize=25[&fformattypeserial=&flanguage=&sort=date&sortDir=]
One hit = one issue (or article/book), some with a snippet. There is no fetch_text: the TXT file is served only
inside a browser session (without one the item page comes back). The PDF and TXT links are in extra.

Proved live by hit counts: fts=Kowalski 2 018 (keywords= searches metadata only: 12); words ANDed
(Jan Kowalski 1 217 = fts=Jan@AND@fts=Kowalski); phrase "Jan Kowalski" 12; OR Kowalski/Nowak 6 295; NOT Jan 801;
Kowals* 2 959; nonsense 0; date=1938 20, date=193* 50, date=19* 709, date=18* 224; flanguage=pol 8;
fformattypeserial=newspaper 983; title=Slovenec 40. Diacritics are not folded (Wiśniewski 61, Wisniewski 548).
Traps: date takes ONE value (a year or a decade wildcard; a range or brackets give 0), so a closed range
is one request per year up to five years, else per decade, at most five (the latest; the rest is reported as not searched); an open
range sends no date. `a@OR@b@AND@date=` silently drops `a`, so an OR query is sent without a date.
Both spellings (with and without diacritics) are ORed only when one term is the whole query and has no date.
Not supported: proximity, fuzzy, place of publication, region.
"""
import re
import unicodedata
import urllib.parse

from portal_common import LANG3, FetchError, Hit, Query, clean_html, date_bounds

BASE = "https://www.dlib.si"
PORTAL = {
    "id": "dlib_si", "name": "dLib.si (Digital Library of Slovenia)", "kinds": ["newspaper"],
    "regions": ["si", "at", "hr", "it", "us", "diaspora"], "needs": "api", "key_env": None,
    "about": "Slovenian press",
    "status": "checked Dec 2026: open HTML search, issue hits with some OCR snippets, 1-10 s",
    "manual_url": BASE + "/results/?query=%27fts%3D{q}%27&pageSize=25",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 4},
    "capabilities": {"phrase", "boolean", "not", "wildcard", "date_year", "title", "language", "sort"},
}
_LANG = {"sl": "slv", "de": "ger", "pl": "pol", "hr": "hrv", "en": "eng", "it": "ita", "cs": "cze"}


def _clean(t):
    return re.sub(r"[@='()\[\]]", " ", t).strip()


def _fts(t):
    t = _clean(t)
    return f"fts={t}" if '"' in t or " " not in t else f'fts="{t}"'


def _plain(t):
    """The spelling without diacritics (dLib does not fold them)."""
    t = unicodedata.normalize("NFD", t.translate(str.maketrans("łŁđĐ", "lLdD")))
    return "".join(c for c in t if not unicodedata.combining(c))


def _dates(lo, hi):
    """`date=` values for the years [lo, hi] (0 = open) and a note when they differ from the range asked."""
    if not (lo or hi):
        return [], ""
    asked = f"{lo or ''}-{hi or ''}"
    if not (lo and hi) or hi < lo:
        return [], f"dLib: no date filter sent for {asked} (open range); results cover all years"
    if 0 <= hi - lo < 5:        # up to five years: one exact request per year
        return [f"{y:04d}" for y in range(lo, hi + 1)], ""
    decades = list(range(lo // 10, hi // 10 + 1))
    sent, left = decades[-5:], decades[:-5]
    notes = []
    if left:
        notes.append(f"{left[0]}0-{left[-1]}9 NOT searched (run that range separately)")
    if lo % 10 or hi % 10 != 9:
        notes.append(f"whole decades sent for {asked}, so hits inside the range can be crowded out")
    return [f"{d:03d}*" for d in sent], "dLib: " + "; ".join(notes) if notes else ""


def _url(text, language="", sort=""):
    p = [("query", f"'{text}'"), ("pageSize", 25)]
    if language:
        p.append(("flanguage", language))
    if sort in ("date_asc", "date_desc"):
        p += [("sort", "date"), ("sortDir", sort[5:].upper())]
    return BASE + "/results/?" + urllib.parse.urlencode(p)


def _urls(text, values, language="", sort=""):
    """One search URL per date value."""
    return [_url(f"{text}@AND@date={v}" if v else text, language, sort) for v in values or [""]]


def _forms(terms):
    """`fts=` clauses for terms plus their spellings without diacritics."""
    return list(dict.fromkeys(_fts(f) for t in terms for f in (t, _plain(t))))


def compile_query(q):
    """Query -> the advanced search string. An OR group works only as the whole text query and without a date."""
    uns = set()
    parts = [_fts(t) for t in q.all] + [_fts(f'"{p}"') for p in q.phrases]
    for terms, _ in q.near:
        parts += [_fts(t) for t in terms]
        uns.add("near")
    if q.place:
        parts.append(_fts(q.place))
    groups = [g for g in q.any if g]
    is_or = False
    if len(groups) == 1 and len(groups[0]) > 1 and not parts and not q.exclude and not q.titles:
        text, is_or = "@OR@".join(_fts(t) for t in groups[0]), True
    else:
        for g in groups:
            parts.append(_fts(g[0]))
            if len(g) > 1:
                uns.add("group")
        text = "@AND@".join(dict.fromkeys(parts))
    if q.raw:
        text = q.raw if "=" in q.raw else _fts(q.raw)
    text += "".join(f"@NOT@{_fts(t)}" for t in q.exclude)
    if q.titles:
        text += f"@AND@title={_clean(q.titles[0])}"
        if len(q.titles) > 1:
            uns.add("title")
    lo, hi = date_bounds(q)
    values, notes = [], []
    if lo or hi:
        values, note = _dates(int(lo[:4]) if lo else 0, int(hi[:4]) if hi else 0)
        if is_or:
            values, note = [], "dLib: an OR query cannot carry a date; results cover all years"
        if note:
            notes.append(note)
        partial_year = lo[5:] not in ("", "01-01") or hi[5:] not in ("", "12-31")
        if note or partial_year:
            uns.add("date_day" if partial_year else "date_year")
    # diacritics: OR both spellings, possible only when one term (or one OR group) is the whole query
    terms = groups[0] if is_or else ([q.raw] if q.raw else list(q.all) + list(q.phrases))
    if any(_plain(t) != t for t in (terms if not q.raw else [q.raw])):
        alone = (is_or or len(parts) == 1 or bool(q.raw)) and not (values or q.exclude or q.titles
                                                                  or (q.raw and "=" in q.raw))
        if alone:
            if len(terms) == 1 and q.phrases and not q.raw:
                terms = [f'"{terms[0]}"']
            text = "@OR@".join(_forms(terms))
        else:
            notes.append("dLib does not fold diacritics: only the spelling given was searched; repeat without them")
    language = ""
    if q.language:
        language = _LANG.get(q.language.lower()) or LANG3.get(q.language.lower(), "")
        if not language:
            uns.add("language")
    for feat, v in (("fuzzy", q.fuzzy), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    urls = _urls(text, values, language, q.sort)
    query = f"{text}@AND@date={values[0]}" if len(values) == 1 else text
    return {"query": query, "params": dict(urllib.parse.parse_qsl(urls[0].split("?", 1)[1])),
            "unsupported": sorted(uns), "url": urls[0], "urls": urls,
            "notes": notes}


def _parse(html, query, url):
    total = re.search(r"tevilo rezultatov iskanja:\s*([\d.]+)", html)
    records = re.split(r'class="col-xs-12 col-sm-12 col-md-12 col-lg-12 record">', html)[1:]
    if total and int(total.group(1).replace(".", "")) == 0:
        return []
    if not total:
        # an empty result page has no counter, only the search form and the (empty) results block
        if 'id="Body_ResultsDiv"' in html and not records:
            return []
        raise FetchError(url, "unexpected response (no result counter)")
    hits = []
    for r in records:
        head = re.search(r'class="Naslov"><a href="(/details/(URN:NBN:SI:[^"]+))"><b>(.*?)</b>', r, re.S)
        if not head:
            continue
        title = clean_html(head.group(3))
        day = re.search(r"\((\d\d)\.(\d\d)\.(\d{4})[,)]", title)
        year = re.search(r"\((\d{4})[,)/]", title)
        date = f"{day[3]}-{day[2]}-{day[1]}" if day else year[1] if year else ""
        snippet = re.search(r'<div style="font-style: italic[^>]*>(.*?)</div>', r, re.S)
        pdf = re.search(r'href="(/stream/[^"]+/PDF)"', r)
        txt = re.search(r'href="(/stream/[^"]+/TEXT)"', r)
        holder = re.search(r'class="Izvor">Izvor:\s*(.*?)</div>', r, re.S)
        hits.append(Hit(
            portal="dlib_si", query=query, kind="issue", title=title, date=date, url=BASE + head.group(1),
            snippet=clean_html(snippet.group(1)) if snippet else "",
            holder=clean_html(holder.group(1)) if holder else "NUK", signature=head.group(2),
            extra={"total": int(total.group(1).replace(".", "")), "search_url": url,
                   "pdf": BASE + pdf.group(1) if pdf else "", "txt": BASE + txt.group(1) if txt else ""}))
    if not hits:
        raise FetchError(url, "result counter present but no records could be read")
    return hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is None:
        words = re.findall(r'"[^"]+"|[^\s"]+', query)
        terms = [w for w in words if w.upper() not in ("AND", "OR")]
        q = Query(**({"any": [terms]} if "OR" in words else {"all": terms}), place=place or "",
                  date_from=str(years[0]) if years and years[0] else "",
                  date_to=str(years[1]) if years and years[1] else "")
        if place and place.lower() in query.lower():
            q.place = ""
    c = compile_query(q)
    urls, query = c["urls"], c["query"]
    for note in c["notes"]:
        http.note(note)
    found = [_parse(http.get_text(u), query, u) for u in urls]
    cut = [f"{len(f)} of {f[0].extra['total']}" for f in found if f and f[0].extra["total"] > len(f)]
    if cut and limit > sum(map(len, found)):
        http.note(f"dLib: only the first page of 25 read per request ({', '.join(cut)}); narrow the years")
    merged = [h for i in range(max(map(len, found))) for f in found if i < len(f) for h in [f[i]]]
    lo, hi = date_bounds(q)     # decades are sent whole: drop what lies outside the years asked for
    merged = [h for h in merged if not h.date or ((not lo or h.date >= lo[:len(h.date)])
                                                  and (not hi or h.date <= hi[:len(h.date)]))]
    return merged[:limit]
