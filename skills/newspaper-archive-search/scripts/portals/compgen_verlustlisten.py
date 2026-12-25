"""CompGen Verlustlisten 1. Weltkrieg (des.genealogy.net): name index of the Prussian/German casualty lists.

Not a newspaper but the loss lists the German army published in the Verlustlisten (1914-1919), entered by
volunteers; 1,227 Wrobel entries, 28 Schmidt from Kattowitz. One hit = one entry (kind "list-entry"): name,
place of origin (German spelling, often "Dorf, Kreisstadt"), list + unit, status (gefallen, verwundet, vermisst),
page + issue + date, and a scan of the printed page. Austro-Hungarian lists are NOT here: they are in ANNO
(`--portals anno --title Verlustliste`).

Search (plain GET, no key, no wall, 0.1-0.2 s, checked Dec 2026):
  GET /eingabe-verlustlisten/search/index?lastname=&firstname=&value01=<Ort>&value02=<Liste>&value03=<Reg>
      &value04=<Status>&value05=<GOV-Id>&value06=&value08=&value09=&pageValue01=&pageValue02=<Datum>
      &pageName=&search=Search[&page=N]        (50 rows per page, page is 0-based)
  ALL parameters must be present, blank or not: leaving blank ones out returns no result table.
Proved live: Wrobel 1 227; Wrob* 1 230 (a trailing * is a wildcard); Wrobel + Ort Kattowitz 87 (Ort matches whole
words: "Neudorf, Kattowitz" matches Kattowitz, "Katto" does not, "Katto*" does); Wrobel + firstname Johann 157;
pageValue02=1915 -> 319 (year), 191* -> 1 224 (decade). Not usable: firstname Jan (0: the lists give the German
form Johann), a day (1915-03* gave no count). Diacritics do not match: Wróbel -> 0, so names are folded to ASCII
(ł -> l, ó -> o); the place must be the German name of the time (Kattowitz, Lemberg, Posen), see --place-forms.
Detail page /search/show/<id> carries the entry; the scan is files.genealogy.net/verlustlisten/<page>.jpeg.
Paging: 50 rows per page; search() pages (at most MAX_PAGES) until `limit` hits survive the date filter or the
results end. Dates: the form takes one year or a decade only, so a wider or finer range (1917-1918, a day) is
applied here on each row's printed date (rows without a usable date stay, marked "unchecked").
Recording fixtures: the pages carry a per-session CSRF token; `scrub()` replaces it with a placeholder and
`search()` / `fetch_text()` re-save the recorded fixture scrubbed (see _scrub_recording).
"""
import json
import os
import re
import urllib.parse

from portal_common import Hit, _canon_url, clean_html, date_bounds, date_precision, fold, request_key

BASE = "https://des.genealogy.net/eingabe-verlustlisten/search/index"
SHOW = "https://des.genealogy.net/search/show/"
SCAN = "https://files.genealogy.net/verlustlisten/{page}.jpeg"
PORTAL = {
    "id": "compgen_verlustlisten", "name": "CompGen Verlustlisten 1914-1919 (German army casualty lists)",
    "kinds": ["newspaper"], "regions": ["de", "pl", "fr"], "needs": "api", "key_env": None,
    "about": "German army casualty lists 1914-19: name, place of origin, unit, status, page scan",
    "status": "checked Dec 2026: plain GET HTML table, no wall, 0.1-0.2 s; German spellings only, no diacritics",
    "manual_url": BASE + "?lastname={q}&firstname=&value01=&value02=&value03=&value04=&value05=&value06="
                         "&value08=&value09=&pageValue01=&pageValue02=&pageName=&search=Search",
    "syntax": {"or": None, "wildcard": "*", "phrase": False, "max_terms": 2},
    "capabilities": {"wildcard", "pub_place", "date_year"},
}
FIELDS = ("lastname", "firstname", "value01", "value02", "value03", "value04", "value05", "value06", "value08",
          "value09", "pageValue01", "pageValue02", "pageName")
MAX_PLACES = 3
MAX_PAGES = 5
PAGE_ROWS = 50
CSRF = "CSRF-TOKEN-PLACEHOLDER"


def scrub(body):
    """Replace per-session secrets (the Spring CSRF token) with a fixed placeholder, for fixtures."""
    return re.sub(r'(<meta\s+name="_csrf"\s+content=")[^"]*', r"\g<1>" + CSRF, body or "")


def _scrub_recording(http, url, params=None):
    """When the runner records fixtures (--record), rewrite the one just saved with the secrets scrubbed."""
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


def _ascii(s):
    return re.sub(r"[^\w*?\- ]", "", fold(s or "")).strip()


def names_from(query=None, q=None):
    """(surname, given) from an advanced Query (near / any / all) or a legacy '"Given Surname"' string."""
    if q is not None and q.raw:                    # portal-native text beats the structured terms (filters still apply)
        query = q.raw
    elif q is not None:
        for terms, _d in q.near:
            if len(terms) >= 2:
                return terms[-1], terms[0]
        place = fold(q.place or "")
        for g in q.any:
            if g and not (place and any(fold(t) == place for t in g)):    # skip the place-forms group
                return g[0], ""
        if q.all:
            return q.all[-1], (q.all[0] if len(q.all) > 1 else "")
        if q.phrases:
            query = q.phrases[0]
    parts = re.sub(r'["()]', " ", query or "").replace(" OR ", " ").split()
    return (parts[-1], parts[0]) if len(parts) > 1 else ((parts[0], "") if parts else ("", ""))


def _places(q, place):
    """German place candidates: the --place-forms group first non-first forms (GOV lists pol first), else place."""
    out = []
    if q is not None:
        for g in q.any:
            if q.place and any(fold(t) == fold(q.place) for t in g):
                out = [t for t in g if t.isascii()] or list(g)
        place = q.place or place
    return list(dict.fromkeys(out + ([place] if place else [])))[:MAX_PLACES + 1]


def _year_arg(q, years):
    """pageValue02: one year, a decade as 191*, else "" (a wider range cannot be expressed)."""
    lo = hi = None
    if q is not None:
        lo, hi = (int(q.date_from[:4]) if q.date_from else None), (int(q.date_to[:4]) if q.date_to else None)
    elif years:
        lo, hi = years
    if lo and hi and lo == hi:
        return str(lo), False
    if lo and hi and lo // 10 == hi // 10 and lo % 10 == 0 and hi % 10 == 9:
        return f"{lo // 10}*", False
    return "", bool(lo or hi)


def _params(sur, given, place, year, page=0):
    p = [("lastname", _ascii(sur)), ("firstname", _ascii(given)), ("value01", _ascii(place) if place else ""),
         ("value02", ""), ("value03", ""), ("value04", ""), ("value05", ""), ("value06", ""), ("value08", ""),
         ("value09", ""), ("pageValue01", ""), ("pageValue02", year or ""), ("pageName", ""), ("search", "Search")]
    return p + ([("page", page)] if page else [])


def compile_query(q):
    """Query -> index form: surname (and given name), German place, year / decade. Boolean text, phrases, NOT,
    near and title cannot be applied (it is a name index); a date range wider than a year or decade is post-filtered."""
    sur, given = names_from(q=q)
    places = _places(q, "")
    year, wide = _year_arg(q, None)
    uns = set()
    if wide:
        uns.add("date_year")
    if {date_precision(q.date_from), date_precision(q.date_to)} - {"", "year"}:
        uns.add("date_day")                         # the form knows years only: the day is checked on each row
    for feat, bad in (("not", q.exclude), ("title", q.titles), ("language", q.language), ("region", q.region)):
        if bad:
            uns.add(feat)
    params = _params(sur, given, places[0] if places else "", year)
    url = BASE + "?" + urllib.parse.urlencode(params)
    return {"query": " ".join(x for x in (given, sur) if x), "params": params, "unsupported": sorted(uns),
            "url": url, "places": places}


def _num(html):
    m = re.search(r"Es wurden <span>([^<]*)</span>", html)
    return int(re.sub(r"\D", "", m.group(1)) or 0) if m else 0


def parse_rows(html):
    rows = []
    for tr in re.findall(r"<tr>\s*<td>\s*<a href=\"/search/show/\d+\".*?</tr>", html, re.S):
        eid = re.search(r"/search/show/(\d+)", tr).group(1)
        cells = [clean_html(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)][1:]
        if len(cells) < 14:
            continue
        keys = ("lastname", "firstname", "place", "list", "regiment", "status", "gov_id", "rank", "note1", "note2",
                "born", "issue", "date", "page")
        rows.append(dict(zip(keys, cells), id=eid))
    return rows


def _get(http, params):
    body = http.get_text(BASE, params=params)
    _scrub_recording(http, BASE, params)
    return body


def _bounds(q, years):
    """(lo, hi) as ISO days ('' = open) from the Query, else from the legacy years tuple."""
    if q is not None:
        return date_bounds(q)
    if years and (years[0] or years[1]):
        return (f"{years[0]:04d}-01-01" if years[0] else ""), (f"{years[1]:04d}-12-31" if years[1] else "")
    return "", ""


def _need_len(q):
    """Characters of an ISO date the query's dates are given to: 4 (year), 7 (month), 10 (day)."""
    if q is None:
        return 4
    return {"": 4, "year": 4, "month": 7, "day": 10}[max((date_precision(q.date_from), date_precision(q.date_to)),
                                                         key=lambda p: ("", "year", "month", "day").index(p))]


def _in_range(date, lo, hi, need=4):
    """(ok, exact): ok False = the row's date lies outside [lo, hi]; exact False = no usable date, or one coarser
    than the precision asked (`need` characters), so the row is kept but cannot be confirmed."""
    m = re.match(r"\s*(\d{4})(?:-(\d\d)(?:-(\d\d))?)?", date or "")
    if not m:
        return True, False
    d = "-".join(x for x in m.groups() if x)
    n = len(d)
    return ((not lo or d >= lo[:n]) and (not hi or d <= hi[:n])), n >= need


def search(http, query, *, years=None, place=None, limit=20, q=None):
    sur, given = names_from(query, q)
    if not sur:
        return []
    year, _wide = _year_arg(q, years)
    lo, hi = _bounds(q, years)
    need = _need_len(q)
    places = _places(q, place) or [""]
    seen, hits, total = set(), [], 0
    for pl in places:
        use_given = given
        for page in range(MAX_PAGES):
            html = _get(http, _params(sur, use_given, pl, year, page))
            if page == 0 and use_given and not _num(html):   # the lists use German first names (Jan -> Johann)
                use_given = ""
                html = _get(http, _params(sur, "", pl, year, page))
            n = _num(html)
            if page == 0:
                total += n
            rows = parse_rows(html)
            for r in rows:
                if r["id"] in seen:
                    continue
                seen.add(r["id"])
                ok, exact = _in_range(r["date"], lo, hi, need)
                if not ok:
                    continue
                full = " ".join(x for x in (r["firstname"], r["lastname"]) if x)
                where = r["place"] + (f" [{r['regiment']}]" if r["regiment"] else "")
                bits = [b for b in (r["status"], r["list"], r["rank"], r["note1"], r["note2"],
                                    f"b. {r['born']}" if r["born"] else "") if b]
                h = Hit(
                    portal="compgen_verlustlisten", query=f"{given} {sur}".strip(), title=f"{full}, {where}",
                    url=SHOW + r["id"], date=r["date"], kind="list-entry", snippet="; ".join(bits),
                    image_url=SCAN.format(page=r["page"]) if r["page"] else "", holder="CompGen / DES",
                    signature=r["gov_id"], page=r["page"],
                    extra={"name": full, "lastname": r["lastname"], "firstname": r["firstname"],
                           "place": r["place"], "regiment": r["regiment"], "list": r["list"],
                           "status": r["status"], "year": r["date"][:4], "page": r["page"], "issue": r["issue"],
                           "gov_id": r["gov_id"], "total": total, "query_place": pl})
                if (lo or hi) and not exact:
                    h.extra["post_filter"] = "unchecked"      # no usable / too coarse a date for the range asked
                hits.append(h)
                if len(hits) >= limit:
                    break
            if len(hits) >= limit or len(rows) < PAGE_ROWS or (page + 1) * PAGE_ROWS >= n:
                break
        if len(hits) >= limit:
            break
    return hits[:limit]


def fetch_text(http, hit):
    """The entry page as plain text (the page number, issue, date and every field of the row)."""
    html = http.get_text(hit.url)
    _scrub_recording(http, hit.url)
    m = re.search(r"Page Number.*?(?=Report a transcription)", clean_html(html), re.S)
    return (m.group(0) if m else clean_html(html)[:800]).strip() + f"\nScan: {hit.image_url}"
