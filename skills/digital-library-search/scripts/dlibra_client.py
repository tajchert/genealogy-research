#!/usr/bin/env python3
"""Client for dLibra digital libraries (generations 7, 6 and 5). `lib` is a row of assets/libraries.json.

  search(http, lib, query, *, years=None, types=None, fulltext=True, limit=25, q=None) -> (hits, total or None)
  search_many(http, lib, queries, **same)   several queries; dLibra 7 answers up to 8 in one request
  item(http, lib, edition_id)               metadata and files of one object
  text(http, lib, edition_id, *, find=None, pages=None, max_pages=40, max_mb=60) -> Pages, a list of {"page", "text", "url"}
        find: passages around the words (a string or a list; | and OR separate alternatives), with their scan number;
        pages: scan numbers, 3, "2-4" or [1, 5]; neither: every page. Pages.gap() says what was not read.
  oai(http, lib, verb, **args)              OAI-PMH records as dicts (follows resumptionToken up to max_records)

What each generation can do was proved live, checked Dec 2026; see references/dlibra-api.md.
Reading text needs pdftotext (poppler) or pypdf for PDF, and djvutxt + djvudump (djvulibre) for DjVu.
Not run directly; `python3 dlibra_client.py --help` prints this text.
"""
import argparse
import base64
import hashlib
import html as _html
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import portal_common as pc  # noqa: E402
import registry  # noqa: E402
from portal_common import FetchError, Hit, OfflineMiss, WallError, clean_html, fold  # noqa: E402

BATCH = 8              # queries per GraphQL request (9 were tried and answered in 1.3 s)
MAX_PAGE_FILES = 40    # one-file-per-page DjVu: pages read per call (one request a second)
MAX_MB = 60            # larger files only when asked (--max-mb)
V5_PAGES = 3           # dLibra 5 shows 15 results a page
CONTEXT = 200          # characters kept on each side of a found word

# ------------------------------------------------------------------ types and dates

# vocabulary -> pattern on the library's own type names (folded: lower case, no accents); first match wins
_TYPES = [
    ("map", r"\bmap|\bplan\b|\bplany\b|\batlas|kartogr"),
    ("photo", r"fotogr|photo|zdjec|pocztowk|karta pocztowa|karty pocztowe|postcard|negatyw|ikonogr|grafik|rycin|"
              r"\bobraz\b|rysun|\bimage\b"),
    ("manuscript", r"rekopi|manuscript|maszynopis|\blisty?\b|korespond"),
    ("archive", r"archiw|archival|\bakta?\b|\bakty\b|aktow|metrykaln|dokument urzed|dokument zycia|dokumenty zycia|"
                r"dyplom|afisz|ulotk|ulotn|okolicznosc|nekrolog|klepsydr"),
    ("article", r"artyk|article|rozdzial|referat"),
    ("newspaper", r"gazet|dziennik|newspaper"),
    ("periodical", r"czasopis|tygodnik|miesiecznik|periody|periodical|journal|jednodniowk|ciagle|\bpras"),
    ("book", r"ksiazk|book|starodruk|stary druk|stare druki|broszur|kalendarz|monogra|inkunab|sprawozd|informator|"
             r"schematyzm|\bdruki?\b|katalog|kronik|nadbitk|odbitk"),
]
TYPES = ("newspaper", "periodical", "book", "article", "map", "photo", "manuscript", "archive", "other")
_PRESS = ("newspaper", "periodical")
_TYPE_FIELDS = ("DetailedType", "Type")
_DATE_FIELDS = ("Date", "Issued", "Created", "PublicationDate", "CreationPublicationDate")


def doc_type(value):
    """The library's own type name -> our vocabulary: 'czasopisma' -> 'periodical', 'mapa' -> 'map'."""
    f = fold(value or "")
    return next((t for t, rx in _TYPES if re.search(rx, f)), "other")


def _want_types(types):
    types = [t.strip() for t in types.split(",")] if isinstance(types, str) else list(types or [])
    bad = [t for t in types if t and t not in TYPES]
    if bad:
        raise ValueError(f"unknown type(s) {', '.join(bad)}; use {', '.join(TYPES)}")
    want = {t for t in types if t}
    if want & set(_PRESS):         # libraries file newspapers under "czasopismo" (periodical) too
        want |= set(_PRESS)
    return want


def _norm_date(s):
    """'1916.01.16' -> '1916-01-16'; anything else unchanged."""
    return re.sub(r"\b(1[4-9]\d\d|20\d\d)\.(\d\d)(?:\.(\d\d))?\b",
                  lambda m: "-".join(x for x in m.groups() if x), (s or "").strip())


def _date_span(s):
    """('1916-01-16', '1916-01-16'), ('1900', '1910') for a range, or None. Prefixes compare as strings."""
    found = re.findall(r"(?<!\d)(1[4-9]\d\d|20\d\d)(?:-(\d\d)(?:-(\d\d))?)?(?!\d)", _norm_date(s))
    if not found:
        return None
    vals = sorted("-".join(x for x in f if x) for f in found)
    return vals[0], vals[-1]


def _date_ok(date, title, lo, hi):
    """True / False; None when neither the date nor the title has a year."""
    # "1916, 2012" are two years (libraries add the date of the scan), "1900-1910" is a range
    spans = [s for s in map(_date_span, re.split(r"[,;]", date or "")) if s]
    if not spans:       # a title may hold several unrelated numbers: only "1915-1917" is a range there
        rest = re.sub(r"(?<!\d)((?:1[4-9]|20)\d\d)\s*[-–−/]\s*((?:1[4-9]|20)\d\d)(?!\d)",
                      lambda m: spans.append(tuple(sorted(m.groups()))) or " ", title or "")
        spans += [(v, v) for v in re.findall(r"(?<!\d)(?:1[4-9]|20)\d\d(?!\d)", rest)]
    if not spans:
        return None
    return any((not lo or b >= lo[:len(b)]) and (not hi or a <= hi[:len(a)]) for a, b in spans)


# ------------------------------------------------------------------ query

def _term(t, fuzzy=False):
    t = t.strip()
    if " " in t:
        return f'"{t}"'
    return t + "~1" if fuzzy and len(t) > 4 and not re.search(r"[*?]", t) else t


def compile_text(q):
    """portal_common.Query -> query text (Lucene syntax; the same operators work in all three generations)."""
    if q.raw:
        return q.raw
    cl = [_term(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_term(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _term(g[0], q.fuzzy))
    for terms, dist in q.near:
        if re.search(r"[*?]", " ".join(terms)):        # wildcards do not work inside quotes
            cl.append("(" + " AND ".join(_term(t) for t in terms) + ")")
        else:
            cl.append('"' + " ".join(terms) + f'"~{int(dist)}')
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_term(q.place))
    return (" AND ".join(cl) + "".join(f" NOT {_term(t)}" for t in q.exclude)).strip()


class _Spec:
    """One normalised search: text, day bounds, types, title words, title ids, language."""

    def __init__(self, query, years, types, fulltext, limit, q):
        self.text = compile_text(q) if q is not None else (query or "").strip()
        if q is not None:
            self.lo, self.hi = pc.date_bounds(q)
        else:
            a, b = years or (None, None)
            self.lo, self.hi = f"{a}-01-01" if a else "", f"{b}-12-31" if b else ""
        self.types = _want_types(types)
        titles = list(q.titles) if q is not None else []
        self.title_ids = [t for t in titles if t.isdigit()]
        self.titles = [t for t in titles if not t.isdigit()]
        lang = (q.language or "").lower() if q is not None else ""
        self.lang = pc.LANG3.get(lang, lang)
        self.fulltext, self.limit, self.label = fulltext, max(1, limit), self.text or "; ".join(titles)

    @property
    def dated(self):
        return bool(self.lo or self.hi)

    def range(self):
        return "%s~%s" % (self.lo.replace("-", ""), self.hi.replace("-", ""))

    def title_expr(self):
        t = [f'"{x}"' if " " in x else x for x in self.titles]
        return t[0] if len(t) == 1 else "(" + " OR ".join(t) + ")"


# usual type names, for the dLibra 6 libraries that apply a type filter but do not list the values on the page
_USUAL = {"newspaper": ["czasopismo", "gazeta"], "periodical": ["czasopismo", "czasopisma"], "book": ["książka", "książki"],
          "article": ["artykuł"], "map": ["mapa"], "photo": ["fotografia", "pocztówka"], "manuscript": ["rękopis"],
          "archive": ["archiwalia", "dokument życia społecznego"]}


def _filters(spec, facets, seen=()):
    """(qf values, names of filters this library cannot apply itself), or (None, []) when nothing can match.
    facets: {"values": {field: [values]}, "ranges": [date fields]} as offered next to the unfiltered results.
    seen: type names of the unfiltered hits, used with the usual names when the library offers no list."""
    qf, left = [], []
    if spec.types:
        vals = next(((f, facets["values"][f]) for f in _TYPE_FIELDS if facets["values"].get(f)), None)
        if vals is None:
            left.append("type")
            if seen:
                names = [v for v in seen if doc_type(v) in spec.types] + [v for t in spec.types for v in _USUAL.get(t, [])]
                qf += [f"Type:{v}" for v in sorted(set(names))]
        else:
            mine = [v for v in vals[1] if doc_type(v) in spec.types]
            if not mine:
                return None, []
            qf += [f"{vals[0]}:{v}" for v in mine]
    if spec.dated:
        field = next((f for f in _DATE_FIELDS if f in facets["ranges"]), None)
        if field:
            qf.append(f"{field}_range:{spec.range()}")
        else:
            left.append("date")
    if spec.lang:
        if facets["values"].get("Language"):
            qf.append("Language:" + spec.lang)
        else:
            left.append("language")
    return qf, left


def _undated(rows, spec, taken, total):
    """Hits of the unfiltered search with no date field but a fitting year in the title. A library's own date filter
    drops them, and in some libraries whole newspapers have no date field."""
    seen = {h.url for h in taken}
    left = ["date"] + (["type"] if spec.types else [])
    out = [h for h in rows if not h.date and h.url not in seen and _date_ok("", h.title, spec.lo, spec.hi)
           and _keep(h, spec, left)]
    for h in out:
        h.extra.update(total=total, date_from_title=True)
        h.extra.pop("total_unfiltered", None)
    return out


def _typed(hits, spec, qf):
    """Some libraries filter by a type field they do not show: then the asked type is the hit's type. Only when a type
    filter was really sent (qf)."""
    if not any(v.split(":")[0] in _TYPE_FIELDS for v in qf):
        return hits
    for h in hits:
        if not h.extra["type"] and len(spec.types - {"newspaper"}) == 1:
            h.extra["doc_type"] = next(iter(spec.types - {"newspaper"}))
            h.kind = _kind(h.extra["doc_type"], "", h.snippet)
    return hits


def _mix(dated, undated, limit):
    """First `limit` hits; hits dated only by their title keep a quarter of the places."""
    keep = min(len(undated), max(limit // 4, limit - len(dated)))
    return dated[:limit - keep] + undated[:keep]


def _keep(hit, spec, left):
    """Client-side check of the filters the library could not apply. Undecidable hits stay, marked.
    extra["total_unfiltered"]: the library's count is for all years / types, and only its first hits were checked."""
    undecided = []
    if left:
        hit.extra["total_unfiltered"] = True
    if "date" in left:
        ok = _date_ok(hit.date, hit.title, spec.lo, spec.hi)
        if ok is False:
            return False
        if ok is None:
            undecided.append("date")
    if "type" in left:
        if not hit.extra.get("type"):
            undecided.append("type")
        elif hit.extra["doc_type"] not in spec.types:
            return False
    if "title" in left:
        t = fold(hit.title + " " + hit.extra.get("group_title", ""))
        if not any(fold(x) in t for x in spec.titles):
            return False
    if "language" in left:
        undecided.append("language")
    if undecided:
        hit.extra["not_checked"] = undecided
    return True


# ------------------------------------------------------------------ small helpers

def base_url(lib):
    """'https://host' of a registry row (its url without the trailing /dlibra)."""
    return re.sub(r"(?<!/)/dlibra(?:/.*)?$", "", lib["url"].rstrip("/")).rstrip("/")


def generation(lib):
    m = re.fullmatch(r"dlibra(\d)", lib.get("platform") or "")
    if not m:
        raise FetchError(lib.get("url", lib.get("id", "")), f"not a dLibra library (platform {lib.get('platform')})")
    return int(m.group(1))


def item_url(lib, edition_id, publication_id=None):
    if generation(lib) == 5:
        return f"{base_url(lib)}/dlibra/docmetadata?id={edition_id}"
    pub = f"/{publication_id}" if publication_id else ""
    return f"{base_url(lib)}/dlibra/publication{pub}/edition/{edition_id}"


_PUBLICATION = re.compile(r"/publication/(\d+)/?(?:[?#].*)?$|/publication\?(?:[^#]*&)?id=(\d+)")


def _eid(edition_id):
    s = str(edition_id).strip()
    if not s.isdigit():
        if _PUBLICATION.search(s):
            raise ValueError(f"{s} is a publication link: open it and use the link with /edition/")
        m = re.search(r"/edition/(\d+)|[?&]id=(\d+)|^oai:.*:(\d+)$", s)
        if not m:
            raise ValueError(f"bad edition id {edition_id!r}: use the number, the item link or the oai: identifier")
        s = next(g for g in m.groups() if g)
    return s


def resolve(http, lib, edition_id):
    """Edition number of a number, item link or oai: identifier; a /publication/N link is looked up on its page."""
    m = _PUBLICATION.search(str(edition_id).strip())
    if not m:
        return _eid(edition_id)
    pid = m.group(1) or m.group(2)
    url = f"{base_url(lib)}/dlibra/publication" + (f"/{pid}" if m.group(1) else f"?id={pid}")
    page = _get_text(http, url)
    ids = sorted(set(re.findall(r"/publication/%s/edition/(\d+)" % pid, page)), key=int)
    if not ids and m.group(2):
        ids = sorted(set(re.findall(r"/docmetadata\?id=(\d+)", page)), key=int)
    if len(ids) != 1:
        raise FetchError(url, f"publication with {len(ids) or 'no'} editions: " +
                         (f"use one of the ids {', '.join(ids[:4])}" if ids else "open it, copy an /edition/ link"))
    return ids[0]


_CHALLENGE = re.compile(r"<title>[^<]*(?:High Load|Verifying Browser|Just a moment)", re.I)


def _get_text(http, url, params=None, headers=None):
    """http.get_text that also knows dLibra's own "High Load - Verifying Browser" proof-of-work page."""
    page = http.get_text(url, params=params, headers=headers)
    if _CHALLENGE.search(page[:3000]):
        http.forget(url, params=params)
        raise WallError(pc._canon_url(url, params), "'Verifying Browser' page")
    return page


def _trusted(url, own):
    """May a link from a library's answer be opened? http(s) only, on the library's own host (`own`: any address there)
    or on that of another registry library open to scripts."""
    try:
        u = urllib.parse.urlsplit(url)
        host = u.hostname
    except ValueError:
        return False
    if u.scheme not in ("http", "https") or not host:
        return False

    def name(h):
        return re.sub(r"^www\.", "", (h or "").lower())
    return name(host) == name(urllib.parse.urlsplit(own).hostname) or any(
        name(host) == name(urllib.parse.urlsplit(r["url"]).hostname)
        for r in registry.load() if r.get("url") and registry.is_usable(r))


def _open(http, url, method="GET"):
    """(final URL, session cookie) of a small request. Http hides redirects and Set-Cookie, and dLibra needs both:
    the redirect names the file behind /Content/<id>/, and dLibra 5 search works only inside a session."""
    if http.offline:
        raise OfflineMiss(url, "redirects and sessions have no fixtures")
    pc._check_scheme(url)
    http._robots_check(url)
    _guard(http)
    req = urllib.request.Request(url, headers={"User-Agent": http.user_agent}, method=method)
    try:
        with http._turn(url), http._opener.open(req, timeout=min(http.timeout, 30)) as r:       # checks each redirect
            if not _trusted(r.url, url):
                raise FetchError(url, f"leads to another site, not used ({r.url[:200]})")
            cookies = r.headers.get_all("Set-Cookie") or []
            head = r.read(3000).decode("utf-8", "replace") if "html" in r.headers.get("Content-Type", "") else ""
            final = r.url
    except urllib.error.HTTPError as e:
        e.close()
        raise FetchError(url, f"HTTP {e.code}", slow=e.code >= 500, status=e.code)
    except OSError as e:
        raise FetchError(url, f"network error: {e}", slow=True)
    if _CHALLENGE.search(head):
        raise WallError(url, "'Verifying Browser' page")
    return final, "; ".join(c.split(";")[0] for c in cookies)


def _kind(dt, typ, snippet):
    """portal_common hit kind of a document type."""
    if dt in _PRESS:
        return "newspaper-page" if snippet else "issue"
    return {"article": "article", "photo": "postcard" if "poczt" in fold(typ) else "photo"}.get(dt, "other")


def _hit(lib, spec, *, title, url, date="", typ="", snippet="", creator="", group="", eid="", pid="", total=None):
    dt = doc_type(typ)
    snippet = clean_html(snippet)
    kind = _kind(dt, typ, snippet)
    extra = {"library": lib["id"], "type": typ, "doc_type": dt, "elementId": eid, "publicationId": pid, "total": total}
    extra.update({k: v for k, v in (("highlight", snippet), ("creator", creator), ("group_title", group)) if v})
    return Hit(portal="dlibra", query=spec.label, title=clean_html(title).replace("**", "").strip(), url=url,
               date=_norm_date(date), kind=kind, snippet=snippet, holder=lib.get("name", lib["id"]), extra=extra)


# ------------------------------------------------------------------ search

def search(http, lib, query, *, years=None, types=None, fulltext=True, limit=25, q=None):
    """(hits, total). `total` is the library's own count for the query as sent; None when there are results but no count.
    years (from, to) with None for open ends; types from TYPES; fulltext=False searches the descriptions only.
    q (portal_common.Query) replaces query and years. Filters the library cannot apply are checked on the hits:
    extra["not_checked"] names what could not be decided."""
    return search_many(http, lib, [query if q is None else q], years=years, types=types, fulltext=fulltext,
                       limit=limit)[0]


def search_many(http, lib, queries, *, years=None, types=None, fulltext=True, limit=25):
    """[(hits, total), ...] in the order of `queries` (strings or Query objects)."""
    specs = [_Spec(None, None, types, fulltext, limit, x) if isinstance(x, pc.Query) else
             _Spec(x, years, types, fulltext, limit, None) for x in queries]
    gen = generation(lib)
    if gen == 7:
        return [r for i in range(0, len(specs), BATCH) for r in _search7(http, lib, specs[i:i + BATCH])]
    return [(_search6 if gen == 6 else _search5)(http, lib, s) for s in specs]


# ---- dLibra 7: GraphQL

_RESULT = ("{searchResults{totalResultsCount failureMessage searchResults{"
           + " ".join(f'{a}:attributeValues(rdfName:"{a}")' for a in
                      ("Title", "Creator", "Date", "Issued", "Type", "DetailedType", "GroupTitle", "Description"))
           + " elementId publicationId contentHighlight}}}")


def _forget_gql(http, lib, query, variables):
    """An error can come with HTTP 200: don't replay it from the cache."""
    http.forget(base_url(lib) + "/graphql", body={"query": query, "variables": variables}, method="POST")


def _gql(http, lib, query, variables):
    data = http.post_json(base_url(lib) + "/graphql", {"query": query, "variables": variables})
    if not isinstance(data, dict) or not data.get("data") or data.get("errors"):
        _forget_gql(http, lib, query, variables)
    if not isinstance(data, dict) or not data.get("data"):
        raise FetchError(base_url(lib) + "/graphql", "GraphQL error " + str((data or {}).get("errors"))[:160])
    return data["data"]


def _request(page, params):
    return {"page": page, "language": "pl", "params": [{"name": k, "value": str(v)} for k, v in params]}


def _params(spec, qf, ipp):
    """dLibra 7 search parameters. A title filter needs the advanced action, which also reaches the text."""
    mode = "-6" if spec.fulltext else "-2"
    if spec.titles:
        vals = ([f"q:{spec.text}"] if spec.text else []) + [f"Title:{spec.title_expr()}"]
        p = [("action", "AdvancedSearchAction"), ("type", "-3")]
        p += [(f"val{i + 1}", ("AND:" if i else "") + v) for i, v in enumerate(vals)]
    else:
        p = [("q", spec.text or "*"), ("action", "SimpleSearchAction"), ("type", mode)]
    qf = [f"root_id:{i}" for i in spec.title_ids] + list(qf)
    return p + [("p", 0), ("ipp", ipp)] + [(f"qf{i + 1}", v) for i, v in enumerate(qf)]


_NO_FACETS = {"values": {}, "ranges": []}
BASE_ROWS = 100        # rows of the unfiltered request that comes before a filtered one


def _ask7(http, lib, params, facets=False):
    """Several searches in one GraphQL request -> [components or {}]; a refused search does not spoil the others."""
    if not params:
        return []
    want = _RESULT[:-1] + (" searchFilter{facetItems{fieldName values{value}} rangeFacets{fieldName}}}" if facets else "}")
    head = ",".join(f"$r{i}:RequestInput" for i in range(len(params)))
    body = " ".join(f"a{i}:components(requestInput:$r{i}){want}" for i in range(len(params)))
    text, variables = f"query({head}){{{body}}}", {f"r{i}": _request("results", p) for i, p in enumerate(params)}
    data = _gql(http, lib, text, variables)
    out = [data.get(f"a{i}") or {} for i in range(len(params))]
    if any(map(_refused, out)):
        _forget_gql(http, lib, text, variables)
    return out


def _facets7(comp):
    f = comp.get("searchFilter") or {}
    return {"values": {x["fieldName"]: [v["value"] for v in x.get("values") or []] for x in f.get("facetItems") or []},
            "ranges": [x["fieldName"] for x in f.get("rangeFacets") or []]}


def _refused(comp):
    sr = comp.get("searchResults") or {}
    return sr.get("totalResultsCount") is None or bool(sr.get("failureMessage"))


def _result7(lib, comp):
    sr = comp.get("searchResults") or {}
    if _refused(comp):
        raise FetchError(base_url(lib) + "/graphql", f"search refused ({sr.get('failureMessage') or 'server error'})")
    return sr


def _rows7(lib, spec, sr):
    def one(r, *names):
        return next((", ".join(str(v) for v in r[n]) for n in names if r.get(n)), "")
    total = sr.get("totalResultsCount")
    return [_hit(lib, spec, title=one(r, "Title"), url=item_url(lib, r["elementId"], r["publicationId"]),
                 date=one(r, "Date", "Issued"), typ=one(r, "DetailedType", "Type"),
                 snippet=r.get("contentHighlight") or "", creator=one(r, "Creator"), group=one(r, "GroupTitle"),
                 eid=str(r["elementId"]), pid=str(r["publicationId"]), total=total)
            for r in sr.get("searchResults") or []]


def _search7(http, lib, specs):
    need = [n for n, s in enumerate(specs) if s.types or s.dated or s.lang]
    base = dict(zip(need, _ask7(http, lib, [_params(specs[n], [], BASE_ROWS if specs[n].dated else 1) for n in need],
                                facets=True)))
    plan = {n: _filters(s, _facets7(base[n]) if n in base else _NO_FACETS) for n, s in enumerate(specs)}
    asked = [n for n in plan if plan[n][0] is not None]
    answers = dict(zip(asked, _ask7(http, lib, [_params(specs[n], plan[n][0], 500 if plan[n][1] else
                                                        min(500, specs[n].limit)) for n in asked])))
    out = []
    for n, s in enumerate(specs):
        all_years = _result7(lib, base[n]) if n in base else None
        if n not in answers:                   # none of the matches is of the asked type
            out.append(([], 0))
            continue
        sr, left = _result7(lib, answers[n]), plan[n][1]
        hits, total = _typed([h for h in _rows7(lib, s, sr) if _keep(h, s, left)], s, plan[n][0]), sr["totalResultsCount"]
        undated = _undated(_rows7(lib, s, all_years), s, hits, total) if s.dated and "date" not in left else []
        hits = _mix(hits, undated, s.limit)
        for h in hits if s.dated else []:
            h.extra["total_all_years"] = all_years["totalResultsCount"]
        out.append((hits, total))
    return out


# ---- dLibra 6: server-rendered results page

_BOX6 = re.compile(r'<div class="objectbox objectbox--main">(.*?)(?=<div class="objectbox objectbox--main">|\Z)', re.S)
_TOTAL6 = re.compile(r'results__header--text">[^<:]*:?[^<]*<strong>\s*([\d\s\xa0]+)', re.S)


def _facets6(page):
    vals = {}
    for f, v in re.findall(r'data-type="([^"]+)"\s+data-value="([^"]*)"', page):
        v = urllib.parse.unquote_plus(_html.unescape(v))
        if v not in vals.setdefault(f, []):
            vals[f].append(v)
    return {"values": vals, "ranges": re.findall(r'data-field="(\w+?)_range(?:_values)?"', page)}


def _total6(page):
    m = _TOTAL6.search(page)
    return int(re.sub(r"\D", "", m.group(1))) if m and re.search(r"\d", m.group(1)) else None


def _rows6(lib, spec, page):
    total, out = _total6(page), []
    for blk in _BOX6.findall(page):
        m = re.search(r'href="[^"]*/dlibra/publication/(\d+)/edition/(\d+)"', blk)
        if not m:
            continue

        def attr(cls):
            a = re.search(r'objectbox__text--%s"\s+title="([^"]*)"' % cls, blk)
            return _html.unescape(a.group(1)).strip() if a else ""
        typ = re.search(r'<div class="objectbox__type">(.*?)</div>', blk, re.S)
        out.append(_hit(lib, spec, title=attr("title"), url=item_url(lib, m.group(2), m.group(1)), date=attr("date"),
                        typ=clean_html(typ.group(1)) if typ else "", creator=attr("creator"), eid=m.group(2),
                        pid=m.group(1), total=total))
    return out


def _params6(spec, qf, ipp):
    if spec.titles:              # the advanced form sends the words for the text as "cont"
        p = {"action": "AdvancedSearchAction", "type": "-3", "val1": f"Title:{spec.title_expr()}"}
        if spec.text:
            p["cont" if spec.fulltext else "val2"] = spec.text if spec.fulltext else f"*:{spec.text}"
    else:
        p = {"q": spec.text or "*", "action": "SimpleSearchAction", "type": "-6" if spec.fulltext else "-2"}
    p.update({"p": 0, "ipp": ipp})
    p.update({f"qf{i + 1}": v for i, v in enumerate([f"root_id:{i}" for i in spec.title_ids] + list(qf))})
    return p


def _page6(http, lib, spec, qf, ipp):
    """(page, total, hits) of one results page."""
    url = base_url(lib) + "/dlibra/results"
    params = _params6(spec, qf, ipp)
    page = _get_text(http, url, params)
    total, rows = _total6(page), _rows6(lib, spec, page)
    if total is None and not rows and "results__header" not in page:
        http.forget(url, params=params)
        raise FetchError(url, "unexpected results page (site changed?)")
    return page, total, rows


def _search6(http, lib, spec):
    facets, base = _NO_FACETS, []
    if spec.types or spec.dated or spec.lang:
        page, total, base = _page6(http, lib, spec, [], BASE_ROWS if spec.dated or spec.types else 1)
        facets = _facets6(page)
        if not total and not base:      # some libraries give no count
            return [], 0
    qf, left = _filters(spec, facets, {h.extra["type"] for h in base if h.extra["type"]})
    if qf is None:
        return [], 0
    _page, total, rows = _page6(http, lib, spec, qf, 200 if left else min(500, spec.limit))
    hits = _typed([h for h in rows if _keep(h, spec, left)], spec, qf)
    undated = _undated(base, spec, hits, total) if spec.dated and "date" not in left else []
    return _mix(hits, undated, spec.limit), total if rows else total or 0


# ---- dLibra 5: results page inside a session

def _session5(http, url):
    """dLibra 5 runs the search it stored in the session: the first request (skipSearch=true) stores it and the second
    (skipSearch=false) shows it. A session is used for one search only, or it shows the previous one's results."""
    if http.offline:
        return ""
    cookie = _open(http, url)[1]
    if "JSESSIONID" not in cookie:
        raise FetchError(url, "dLibra 5 gave no session cookie")
    return cookie


def _rows5(lib, spec, page):
    m = re.search(r"var total = (\d+)", page)
    total, out = int(m.group(1)) if m else None, []
    for blk in page.split('class="resultMetadataTable"')[1:]:
        m = re.search(r'class="dLSearchResultTitle" href="[^"]*?/dlibra/(docmetadata|publication)\?id=(\d+)', blk)
        t = re.search(r"class='src_titleLink_title'>(.*?)</span>", blk, re.S)
        if not m or not t:
            continue
        meta = {fold(clean_html(k)): clean_html(_html.unescape(v)) for k, v in
                re.findall(r"<b>([^<]*)</b>:\s*<span class=\"dL_sn\" content=\"([^\"]*)\"", blk)}
        date = next((v for k, v in meta.items() if re.search(r"\bdat", k)), "")
        typ = next((v for k, v in meta.items() if re.search(r"\btyp|\btype", k)), "")
        group = m.group(1) == "publication"
        who = re.search(r'<p class="resultAuthor">(.*?)</p>', blk, re.S)
        h = _hit(lib, spec, title=t.group(1), date=date, typ=typ, total=total, eid="" if group else m.group(2),
                 pid=m.group(2) if group else "", creator=clean_html(who.group(1)) if who else "",
                 url=f"{base_url(lib)}/dlibra/{m.group(1)}?id={m.group(2)}")
        n = re.search(r'class="resultAggregationLink".*?<b>(\d+)</b>', blk, re.S)
        if n:
            h.extra["matching_issues"] = int(n.group(1))
        out.append(h)
    return out, total


def _genitive(word, surname=False):
    """Rough Polish genitive for one name; a wrong form only adds a harmless alternative."""
    for end, new in (("ski", "skiego"), ("cki", "ckiego"), ("dzki", "dzkiego"), ("ska", "skiej"), ("cka", "ckiej")):
        if surname and word.endswith(end):
            return word[:-len(end)] + new
    if word.endswith("a"):
        return word[:-1] + ("i" if word[-2:-1] in "kgilj" else "y")
    if word.endswith("ek"):
        return word[:-2] + "ka"
    if word[-1:] in "iyeouó":
        return word + "ego" if word[-1:] in "iy" else word
    return word + "a"


def name_forms(name):
    """(surname forms, given-name forms) in the nominative and the genitive."""
    *given, sur = name.split()
    g = given[:1]
    return list(dict.fromkeys([sur, _genitive(sur, True)])), list(dict.fromkeys(g + [_genitive(x) for x in g]))


_NEAR = re.compile(r'"([^\W\d_a-ząćęłńóśźż]\w+) ([^\W\d_a-ząćęłńóśźż][\w-]+)"~(\d+)')


def _declined5(text):
    """dLibra 5 does not stem: "Jan Kowalski"~3 becomes ("Jan Kowalski"~3 OR "Jana Kowalskiego"~3)."""
    def both(m):
        forms = dict.fromkeys([(m[1], m[2]), (_genitive(m[1]), _genitive(m[2], True))])
        return "(" + " OR ".join(f'"{g} {s}"~{m[3]}' for g, s in forms) + ")" if len(forms) > 1 else m[0]
    return _NEAR.sub(both, text)


def _search5(http, lib, spec):
    if spec.title_ids:
        raise FetchError(lib["url"], "dLibra 5 can't search inside a title id: use words of the title")
    text = _declined5(spec.text or "") or "; ".join(spec.titles)
    if not text:
        raise FetchError(lib["url"], "dLibra 5 needs search words")
    left = [n for n, on in (("date", spec.dated), ("type", spec.types), ("title", spec.titles),
                            ("language", spec.lang)) if on]
    hits, seen, total = [], set(), None
    for mode in (("-1", "-2") if spec.fulltext else ("-2",)):      # -1 text, -2 descriptions; -3 hides issues in groups
        if len(hits) >= spec.limit:
            break
        params = {"action": "SearchAction", "queryType": mode, "query": text, "dirids": "1"}
        url = base_url(lib) + "/dlibra/results"
        cookie = _session5(http, pc._canon_url(url, dict(params, skipSearch="true")))
        for page_no in range(V5_PAGES):
            p = dict(params, skipSearch="false")
            if page_no:
                p["search:pageindex"] = page_no
            page = _get_text(http, url, p, {"Cookie": cookie} if cookie else None)
            rows, n = _rows5(lib, spec, page)
            if n is None and not rows:
                if "resultMetadataTable" in page or "SearchResult" not in page:
                    http.forget(url, params=p)
                    raise FetchError(url, "unexpected results page (site changed?)")
                total = total or 0
                break
            if not page_no:
                total = n if total is None else max(total, n or 0)
            for h in rows:
                if h.url not in seen and _keep(h, spec, left):
                    seen.add(h.url)
                    hits.append(h)
            if len(hits) >= spec.limit or (page_no + 1) * 15 >= (n or 0):
                break
    for h in hits:
        h.extra["total"] = total
    return hits[:spec.limit], total


# ------------------------------------------------------------------ item

_MIME = {"pdf": "application/pdf", "djvu": "image/vnd.djvu", "jpg": "image/jpeg", "jpeg": "image/jpeg",
         "png": "image/png", "tif": "image/tiff", "tiff": "image/tiff", "htm": "text/html", "html": "text/html",
         "txt": "text/plain", "epub": "application/epub+zip", "mp3": "audio/mpeg", "zip": "application/zip"}


def _ext(url):
    return os.path.splitext(urllib.parse.urlsplit(url).path)[1].lower().lstrip(".")


def _file(url, label=""):
    return {"url": url, "mime": _MIME.get(_ext(url), ""), "label": label}


def _tree_files(lib, eid, tree):
    out = []

    def walk(nodes, folder):
        for n in nodes or []:
            if n.get("items"):
                walk(n["items"], n.get("name") or folder)
            elif n.get("fullPath") and _ext(n["fullPath"]) in _MIME:
                out.append(_file(f"{base_url(lib)}/Content/{eid}{urllib.parse.quote(n['fullPath'])}", folder))
    walk((tree or {}).get("items"), "")
    return out


def _page_count(files):
    """Pages, when the object has one file per page; None when unknown (one PDF or DjVu for everything)."""
    for ext in ("djvu", "jpg", "jpeg", "png"):
        names = [os.path.basename(f["url"]) for f in files if _ext(f["url"]) == ext]
        if len(names) > 1:
            stems = [n.rsplit(".", 1)[0] for n in names]
            index = any(all(s.startswith(x) for s in stems) for x in stems)      # x.djvu lists x_0001.djvu, ...
            return len(names) - int(index)
    return None


def item(http, lib, edition_id):
    """Metadata of one object. edition_id: the number, the item link, or the oai: identifier."""
    eid = resolve(http, lib, edition_id)
    return (_item7 if generation(lib) == 7 else _item_html)(http, lib, eid)


_ITEM7 = ("query($r:RequestInput,$g:RequestInput,$e:String!){i:components(requestInput:$r){publicationPage{errorState "
          "publication{id name} edition{id name} externalContent{mainLink mimetype} metadata{attribute{rdfName} "
          "simpleValues{value} dateValues{value} personValues{value}} rootNode{info{id label}} editionAccessType}} "
          "f:components(requestInput:$g){contentFiles{filesTreeJson(editionId:$e)}}}")


def _item7(http, lib, eid):
    variables = {"r": _request("publication", [("id", eid)]), "g": _request("graphql", []), "e": eid}
    d = _gql(http, lib, _ITEM7, variables)
    pp = (d.get("i") or {}).get("publicationPage") or {}
    if not pp.get("edition") or str(pp["edition"].get("id")) != eid:
        _forget_gql(http, lib, _ITEM7, variables)
        raise FetchError(item_url(lib, eid), f"no object with edition id {eid} {pp.get('errorState') or ''}".strip())
    meta = {}
    for m in pp.get("metadata") or []:
        vals = [v["value"] for k in ("simpleValues", "dateValues", "personValues") for v in m.get(k) or [] if v]
        meta.setdefault(m["attribute"]["rdfName"], []).extend(clean_html(str(v)) for v in vals)
    try:
        tree = json.loads(((d.get("f") or {}).get("contentFiles") or {}).get("filesTreeJson") or "{}")
    except ValueError:
        tree = {}
    files = _tree_files(lib, eid, tree)
    ext = pp.get("externalContent") or {}
    main = urllib.parse.urljoin(base_url(lib) + "/", str(ext.get("mainLink") or ""))
    if not files and ext.get("mainLink") and _trusted(main, base_url(lib)):
        files = [dict(_file(main, "external"), mime=ext.get("mimetype") or "")]
    root = ((pp.get("rootNode") or {}).get("info") or {})
    pid = str((pp.get("publication") or {}).get("id") or "")
    group = "; ".join(meta.get("GroupTitle") or []) or (root.get("label") if str(root.get("id")) != pid else "") or ""
    out = _item(lib, eid, pid, meta, files, group, pp["edition"].get("name"))
    out["access"] = pp.get("editionAccessType") or ""
    if not files and re.match(r"https?://", main) and ext.get("mainLink"):
        out["external_link"] = main             # on a site we don't know: for the user to open
    return out


def _item(lib, eid, pid, meta, files, group, name=""):
    def join(*keys):
        return next(("; ".join(dict.fromkeys(meta[k])) for k in keys if meta.get(k)), "")
    dates = sorted(dict.fromkeys(_norm_date(v) for k in _DATE_FIELDS[:3] for v in meta.get(k) or []),
                   key=lambda v: (_date_span(v) or ("9999",))[0])           # scans carry a second, modern date
    exts = {_ext(f["url"]) for f in files}
    return {"title": (meta.get("Title") or [name or ""])[0], "creator": join("Creator"), "date": "; ".join(dates),
            "type": join("DetailedType", "Type"), "description": join("Description"), "publication_id": pid,
            "edition_id": eid, "url": item_url(lib, eid, pid or None), "group_title": group, "files": files,
            "pages": _page_count(files),
            "text_layer": False if exts and exts <= {"jpg", "jpeg", "png", "tif", "tiff", "mp3"} else None,
            "metadata": meta}


def _item_html(http, lib, eid):
    """dLibra 5 and 6: the Dublin Core <meta> tags of the item page."""
    url = item_url(lib, eid)
    page = _get_text(http, url)
    meta = {}
    for tag in re.findall(r"<meta\s[^>]*>", page):
        n, c = re.search(r'name="DC\.(\w+)"', tag), re.search(r'content="([^"]*)"', tag, re.S)
        if n and c and _html.unescape(c.group(1)).strip():
            meta.setdefault(n.group(1).capitalize(), []).append(re.sub(r"\s+", " ", _html.unescape(c.group(1))).strip())
    if not meta.get("Title"):
        http.forget(url)
        raise FetchError(url, f"no object with edition id {eid}")
    meta["Type"] = [t for t in meta.get("Type", []) if t != "document"]
    m = re.search(r"/publication/(\d+)/edition/%s\b" % eid, page) or \
        re.search(r'name="DC\.identifier" content="[^"]*/publication/(\d+)"', page)
    base = base_url(lib)
    main = re.search(r'name="citation_pdf_url"\s+content="([^"]+)"', page)
    pdf = urllib.parse.urljoin(url, _html.unescape(main.group(1))) if main else ""
    pdf = re.sub(r"^https?://[^/]+", base, pdf)          # often an old address of the same library
    files = [_file(pdf, "PDF")] if pdf.startswith(base + "/") and not _CLOSED.search(pdf) else []
    for fid in sorted(set(re.findall(r"/Content/%s/download\?format_id=(\d+)" % eid, page))):
        files.append({"url": f"{base}/Content/{eid}/?format_id={fid}", "mime": "", "label": f"format {fid}"})
    if not files:
        files = [{"url": f"{base}/Content/{eid}/", "mime": "", "label": "main file"}]
    return _item(lib, eid, m.group(1) if m else "", meta, files, "")


# ------------------------------------------------------------------ text

# robots.txt of the libraries closes these whole-object downloads; /Content/<id>/ gives the same file openly
_CLOSED = re.compile(r"/Content/[^/]+/(?:download|zip)(?:[/?#]|$)", re.I)


class _ClosedRedirects(urllib.request.BaseHandler):
    """Asked before the normal redirect handler: a library must not lead us to a link its robots.txt closes."""
    handler_order = 100

    def http_error_302(self, req, fp, code, msg, headers):
        to = urllib.parse.urljoin(req.full_url, headers.get("Location") or "")
        if _CLOSED.search(to):
            fp.close()
            raise FetchError(req.full_url, "leads to a /download or /zip link, which robots.txt closes")

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


def _guard(http):
    if not any(isinstance(h, _ClosedRedirects) for h in http._opener.handlers):
        http._opener.add_handler(_ClosedRedirects())


class ToolMissing(FetchError):
    """No program here can read this file type; .url is the file for the user to open."""


def _run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 1, ""
    return p.returncode, p.stdout.decode("utf-8", "replace")


def _split_pages(out):
    pages = out.split("\f")
    return pages[:-1] if len(pages) > 1 and not pages[-1].strip() else pages


def _with_file(data, suffix, fn):
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        return fn(path)
    finally:
        os.unlink(path)


def pdf_pages(data, url=""):
    """Text of every page of a PDF ('' for a page without a text layer)."""
    if shutil.which("pdftotext"):
        code, out = _with_file(data, ".pdf", lambda p: _run(["pdftotext", "-enc", "UTF-8", p, "-"]))
        if code == 0:
            return _split_pages(out)
        raise FetchError(url, "pdftotext could not read this PDF")
    try:
        import pypdf
    except ImportError:
        raise ToolMissing(url, "reading PDF text needs pdftotext (install poppler) or pypdf")
    try:
        return [p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(data)).pages]
    except Exception as e:
        raise FetchError(url, f"pypdf could not read this PDF ({type(e).__name__})")


def _djvu_text_only(data):
    """A one-page DjVu cut down to its size and text chunks. Pages often refer to shared image dictionaries in other
    files; djvutxt refuses to open the page without them, although the text does not need them."""
    if data[:8] != b"AT&TFORM" or data[12:16] != b"DJVU":
        return None
    out, i = b"DJVU", 16
    while i + 8 <= len(data):
        n = struct.unpack(">I", data[i + 4:i + 8])[0]
        chunk = data[i:i + 8 + n + (n & 1)]
        if data[i:i + 4] in (b"INFO", b"TXTa", b"TXTz"):
            out += chunk
        i += len(chunk)
    return b"AT&TFORM" + struct.pack(">I", len(out)) + out


def djvu_pages(data, url=""):
    """Text of every page inside one DjVu file."""
    if not shutil.which("djvutxt"):
        raise ToolMissing(url, "reading DjVu text needs djvutxt (install djvulibre)")
    code, out = _with_file(_djvu_text_only(data) or data, ".djvu", lambda p: _run(["djvutxt", p]))
    if code:
        raise FetchError(url, "djvutxt could not read this DjVu")
    return _split_pages(out)


def djvu_index(data):
    """Page file names, in page order, when the DjVu only lists other files ("indirect"); else None."""
    if data[12:16] != b"DJVM" or len(data) > 200_000 or b"FORM" in data[16:] or not shutil.which("djvudump"):
        return None
    out = _with_file(data, ".djvu", lambda p: _run(["djvudump", p]))[1]
    if "(indirect" not in out:
        return None
    return [m for m in re.findall(r"^\s+(.+?) -> ", out, re.M) if m.lower().endswith((".djvu", ".djv"))]


def _cache_file(http, url):
    return os.path.join(http.cache_dir, "files", hashlib.sha256(url.encode()).hexdigest()[:32]) if http.cache_dir else ""


def _cached_file(http, url):
    path = _cache_file(http, url)
    try:
        if path and time.time() - os.path.getmtime(path) < http.cache_ttl:
            with open(path, "rb") as f:
                return f.read()
    except OSError:
        pass
    return None


def _keep_file(http, url, data):
    """Keep a page or volume on disk: the next word or page range must not download it again. Old files are removed."""
    path = _cache_file(http, url)
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        for e in os.scandir(os.path.dirname(path)):
            if time.time() - e.stat().st_mtime > http.cache_ttl:
                os.unlink(e.path)
        with open(f"{path}.{os.getpid()}", "wb") as f:
            f.write(data)
        os.replace(f"{path}.{os.getpid()}", path)
    except OSError:
        pass


def _download(http, url, max_mb=MAX_MB):
    if _CLOSED.search(url):
        raise FetchError(url, "robots.txt closes /download and /zip links")
    data = _cached_file(http, url)
    if data is not None and len(data) <= max_mb * 1_000_000:
        return data
    _guard(http)
    try:
        data, _ = http.get_bytes(url, max_bytes=max_mb * 1_000_000)
    except FetchError as e:
        if "file larger than" in str(e):
            raise FetchError(url, f"file larger than {max_mb} MB: run again with --max-mb {max(200, max_mb * 3)}")
        raise
    if data[:300].lstrip()[:1] == b"<":
        if _CHALLENGE.search(data[:3000].decode("utf-8", "replace")):
            raise WallError(url, "'Verifying Browser' page")
        raise FetchError(url, "a web page came back instead of the file: access may be limited to the library")
    _keep_file(http, url, data)
    return data


class _Read(dict):
    """{scan number: text} of the pages read, and what is missing."""
    total = None        # pages in the file
    failed = ()         # asked for, but could not be read
    unread = ()         # not asked for: over the limit, or after the server stopped answering


def _djvu_set(http, urls, want, max_pages=MAX_PAGE_FILES, max_mb=MAX_MB):
    """_Read of one-page DjVu files given in page order. What was read before a failure is kept."""
    nums = [n for n in range(1, len(urls) + 1) if want is None or n in want]
    out, err, down, unread = _Read(), {}, 0, nums[max_pages:]
    nums = nums[:max_pages]
    for i, n in enumerate(nums):
        try:
            data = _download(http, urls[n - 1], max_mb)
            down = 0
        except (FetchError, WallError) as e:
            err[n] = e
            down += 1
            if down == 2 or isinstance(e, WallError):       # the server has had enough
                unread = nums[i + 1:] + unread
                break
            continue
        try:
            out[n] = "\n".join(djvu_pages(data, urls[n - 1]))
        except ToolMissing:
            raise
        except FetchError as e:             # one damaged page does not lose the others
            err[n] = e
    if err and not out:
        raise next(iter(err.values()))
    out.total, out.failed, out.unread = len(urls), sorted(err), unread
    return out


def _unzip(data, url="", max_mb=MAX_MB):
    """[(name, bytes)] of the PDF files, or else the DjVu files, of a ZIP in page order; an index of page files is left out."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for ext in ("pdf", "djvu"):
                found = sorted((i for i in z.infolist() if _ext(i.filename) == ext), key=lambda i: _page_order(i.filename))
                if sum(i.file_size for i in found) > 3 * max_mb * 1_000_000:
                    raise FetchError(url, f"ZIP too large when unpacked: run again with --max-mb {max_mb * 3}")
                files = [(i.filename, z.read(i)) for i in found]
                files = [f for f in files if len(files) == 1 or djvu_index(f[1]) is None]
                if files:
                    return files
    except FetchError:
        raise
    except Exception as e:                      # a damaged file fails in many ways: BadZipFile, zlib.error, EOFError ...
        raise FetchError(url, f"this ZIP could not be opened ({type(e).__name__})")
    raise ToolMissing(url, "this ZIP holds no PDF or DjVu")


def _file_pages(http, url, want, max_pages=MAX_PAGE_FILES, max_mb=MAX_MB):
    """_Read of one file, or of a list of page files; `want` limits the pages (None = all)."""
    if isinstance(url, list):
        return _djvu_set(http, url, want, max_pages, max_mb)
    data = _download(http, url, max_mb)
    if data[:4] == b"PK\x03\x04":
        files = [f for _name, f in _unzip(data, url, max_mb)]
    else:
        files = [data]
    texts = []
    for data in files:
        if b"%PDF-" in data[:1024]:
            texts += pdf_pages(data, url)
        elif data[:4] == b"AT&T":
            names = djvu_index(data)
            if names is not None:
                return _djvu_set(http, _page_urls(url, names), want, max_pages, max_mb)
            texts += djvu_pages(data, url)
        else:
            raise ToolMissing(url, "this object is images only, without a text layer")
    out = _Read({i + 1: t for i, t in enumerate(texts) if want is None or i + 1 in want})
    out.total = len(texts)
    return out


def _page_urls(index_url, names):
    folder = index_url.rsplit("/", 1)[0]
    return [f"{folder}/{urllib.parse.quote(n)}" for n in names]


def _pages_arg(pages):
    if pages is None or pages == "":
        return None
    if isinstance(pages, int):
        return {pages}
    out = set()
    for part in (pages.split(",") if isinstance(pages, str) else pages):
        m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", str(part))
        if not m:
            raise ValueError(f"bad pages {pages!r}; use 3, 2-4 or 1,5")
        first, last = int(m.group(1)), int(m.group(2) or m.group(1))
        if first < 1 or last < first:
            raise ValueError(f"bad pages {pages!r}; scans start at 1, the smaller number comes first")
        out |= set(range(first, last + 1))
    return out


def absent(pages, total):
    """Scan numbers asked for that the object does not have."""
    return {n for n in _pages_arg(pages) or () if total and n > total}


def find_query(find):
    """One query text from `find`: a string, or a list of alternatives; "|" means OR too."""
    parts = []
    for f in ([find] if isinstance(find, str) else find or []):
        parts += [f.replace("|", " OR ")] if "(" in f else re.split(r"\|", f)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) < 2:
        return "".join(parts)
    return " OR ".join(p if re.fullmatch(r'\S+|"[^"]*"(~\d+)?', p) else f"({p})" for p in parts)


def _find_rx(find, spaced=False):
    """[[regex, ...], ...]: alternatives (OR), each a list of words or phrases that must be on the page.
    Endings are left open, like the libraries' own stemming: Kowalski also finds Kowalskiego.
    spaced: allow a space or a hyphen after any letter, as old OCR writes "K o w alski"."""
    def word(w):
        f = re.sub(r"[^\w*?]", "", fold(w))
        if not re.search(r"[*?]", f):
            f = (f[:-2] if len(f) > 5 else f[:-1] if len(f) > 4 else f) + "*"
        return "".join(r"\w*" if c == "*" else r"\w" if c == "?" else re.escape(c) + (gap if len(f) > 5 else "")
                       for c in f)
    gap = r"[ \xad-]?" if spaced else ""
    alts = []
    for part in re.split(r"\s+OR\s+", re.sub(r"\s(?:AND\s+)?NOT\s+(\"[^\"]*\"|\S+)", " ", find_query(find))):
        rx = []
        for phrase, single in re.findall(r'"([^"]+)"(?:~\d+)?|([^\s"()]+)', part):
            words = [w for w in (word(x) for x in (phrase or re.sub(r"~\d*$", "", single)).split()) if w != r"\w*"]
            if words and single not in ("AND",):
                rx.append(re.compile(r"(?<!\w)" + r"\W+".join(words) + r"(?!\w)"))
        if rx:
            alts.append(rx)
    return alts


def _passages(text, regexes):
    folded, pos = pc.fold_map(text)
    spans = sorted(m.span() for rx in regexes for m in rx.finditer(folded))
    merged = []
    for a, b in ((max(0, pos[a] - CONTEXT), pos[b - 1] + 1 + CONTEXT) for a, b in spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return " … ".join(text[a:b].strip() for a, b in merged)


def _tidy(t):
    t = re.sub(r"(\w)[-\u00ad\u00ac]\s*\n\s*(?=[a-ząćęłńóśźż])", r"\1", t.replace("\x0c", "\n").replace("\x1f", "\n"))
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", re.sub(r"[\x00-\x08\x0b-\x1f]", "", t))).strip()


def _snippets7(http, lib, eid, find):
    """dLibra 7: every occurrence with its context, straight from the search index (no page numbers)."""
    ref = "results?q=%s&action=SimpleSearchAction&type=-6&p=0" % urllib.parse.quote(find)
    s = base64.b64encode(ref.encode()).decode().rstrip("=")
    d = _gql(http, lib, "query($g:RequestInput,$e:String!,$s:String!){components(requestInput:$g){contentSearch{"
                        "h:contentSearchHighligts(editionId:$e,search:$s)}}}",
             {"g": _request("graphql", []), "e": eid, "s": s})
    got = (((d.get("components") or {}).get("contentSearch") or {}).get("h")) or []
    return [clean_html(str(x)) for x in got if x]


def _page_order(url):
    """Sort key that puts p_2 before p_10."""
    return [int(x) if x.isdigit() else x for x in re.split(r"([0-9]+)", url)]


def restricted(it):
    """Does the library limit who may open the object? Open ones say AVAILABLE (dLibra 7; others don't say)."""
    return (it.get("access") or "AVAILABLE").upper() != "AVAILABLE"


def _text_files(http, lib, eid, want, images=False):
    """Candidate files for reading, best first; a list = one file per page. images: page pictures will do too."""
    if generation(lib) == 7:
        it = _item7(http, lib, eid)
        if restricted(it) and not it["files"]:
            raise FetchError(item_url(lib, eid), f"access restricted by the library ({it['access']})")
        files = [f["url"] for f in it["files"]]
        if it.get("external_link"):
            raise ToolMissing(it["external_link"], "the file is on another site, open it by hand")
        pdf = [u for u in files if _ext(u) == "pdf"]
        djvu = [u for u in files if _ext(u) == "djvu"]
        if len(djvu) > 1:          # one file per page, usually with an index file (x.djvu for x_0001.djvu, ...)
            stems = {u: os.path.basename(u).rsplit(".", 1)[0] for u in djvu}
            index = [u for u in djvu if re.search(r"index|directory", stems[u], re.I)
                     or all(s.startswith(stems[u]) for s in stems.values())]
            djvu = index[:1] or [sorted(djvu, key=_page_order)]
        pictures = sorted((u for u in files if _ext(u) in ("jpg", "jpeg", "png", "tif", "tiff")), key=_page_order)
        if images and pictures and not (pdf or djvu):
            return [pictures]
        if not (pdf or djvu) and files:
            raise ToolMissing(files[0], "this object is images only, without a text layer")
        first = djvu + pdf if want and len(want) <= 3 and len(pdf) != 1 else pdf[:1] + djvu
        if first:
            return first
    url = f"{base_url(lib)}/Content/{eid}/"
    return [_open(http, url, "HEAD")[0]]


def spans(nums):
    """[1, 2, 3, 7] -> '1-3,7' (the form --pages takes)."""
    out = []
    for n in sorted(nums):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


class Pages(list):
    """The answer of text(): a plain list, plus how much of the object was read."""
    searched = ()       # scan numbers read
    total = None        # scans in the object, when known
    failed = ()         # could not be read
    unread = ()         # left out: over the limit, or the server stopped answering
    blank = 0           # read, but without any text
    limit = MAX_PAGE_FILES
    message = ""        # said instead of the usual line

    def gap(self):
        """'' when everything asked for was read, else one line on what was not. Must be shown next to any result."""
        if self.message:
            return self.message
        if not (self.failed or self.unread):
            return ""
        out = f"Searched pages {spans(self.searched)} of {self.total or '?'} only; the rest is NOT a negative."
        if self.failed:
            out += f" Could not be read: {spans(self.failed)}."
        if self.unread:
            out += f" Next: --pages {spans(self.unread[:self.limit])}"
            out += f" (all {len(self.unread)} left: --max-pages {len(self.unread)} --pages {spans(self.unread)})" \
                if len(self.unread) > self.limit else ""
        return out.rstrip()


def find_passages(got, find):
    """[(page, passages)] of {page: text}. Every alternative (OR) gets its own try: exact, then with gaps between the
    letters as old OCR writes them. When none is found, any of the words will do."""
    rx = {}
    exact, spaced = _find_rx(find), _find_rx(find, spaced=True)
    folded = {n: fold(t) for n, t in got.items() if t}

    def look(alts, strict):
        found = False
        for n, f in folded.items():
            hit = [r for a in alts if (all if strict else any)(x.search(f) for x in a) for r in a]
            if hit:
                rx.setdefault(n, []).extend(hit)
                found = True
        return found
    for one, gaps in zip(exact, spaced):
        look([one], True) or look([gaps], True)
    if not rx:
        look(exact, False)
    return [(n, _passages(got[n], rx[n])) for n in sorted(rx)]


def text(http, lib, edition_id, *, find=None, pages=None, max_pages=MAX_PAGE_FILES, max_mb=MAX_MB):
    """Pages of {"page", "text", "url"}. With `find`, only the pages with those words and the passages around them; the
    page is "" when the library gave the passage but the file could not be read here. [] = no text layer / not found,
    unless gap() names pages that were not read."""
    want, find = _pages_arg(pages), find_query(find)
    eid = resolve(http, lib, edition_id)
    link = item_url(lib, eid)
    snippets = _snippets7(http, lib, eid, find) if find and generation(lib) == 7 else []
    got, err = _Read(), None
    try:
        for url in _text_files(http, lib, eid, want):
            try:
                now = _file_pages(http, url, want, max_pages, max_mb)
            except FetchError as e:
                err = err or e
                continue
            if any(t.strip() for t in now.values()) or not got:
                got = now
            if any(t.strip() for t in now.values()):
                link = url if isinstance(url, str) else url[0]
                break
    except (FetchError, WallError) as e:
        err = err or e
    texts = {n: _tidy(t) for n, t in got.items()}
    out = Pages()
    out.searched, out.total, out.failed, out.unread = sorted(got), got.total, got.failed, got.unread
    out.blank, out.limit = sum(not t for t in texts.values()), max_pages
    if out.gap():
        http.note(out.gap())
    if not find:
        if not got and err:
            raise err
        out += [{"page": n, "text": t, "url": link} for n, t in sorted(texts.items()) if t]
        return out
    out += [{"page": n, "text": t, "url": link} for n, t in find_passages(texts, find)]
    if snippets and (not out or out.gap()):         # the library's index knows the pages that were not read
        out += [{"page": "", "text": s, "url": link} for s in snippets]
    if not out and not got and err:
        raise err
    return out


# ------------------------------------------------------------------ OAI-PMH

_OAI = "{http://www.openarchives.org/OAI/2.0/}"


def oai_url(lib):
    return (lib.get("api") or {}).get("oai") or base_url(lib) + "/dlibra/oai-pmh-repository.xml"


def _oai_page(http, lib, params):
    url = oai_url(lib)
    page = _get_text(http, url, params)
    try:
        root = ET.fromstring(page.strip().encode("utf-8"))
    except ET.ParseError:
        http.forget(url, params=params)
        raise FetchError(url, "the answer is not OAI-PMH XML")
    e = root.find(_OAI + "error")
    if e is not None and e.get("code") not in ("noRecordsMatch", "noSetHierarchy"):
        http.forget(url, params=params)
        raise FetchError(url, f"OAI-PMH {e.get('code')}: {(e.text or '').strip()}")
    return root


def _oai_record(lib, rec):
    head = rec if rec.tag == _OAI + "header" else rec.find(_OAI + "header")
    ident = (head.findtext(_OAI + "identifier") or "").strip()
    out = {"identifier": ident, "datestamp": (head.findtext(_OAI + "datestamp") or "").strip(),
           "sets": [(s.text or "").strip() for s in head.findall(_OAI + "setSpec")],
           "deleted": head.get("status") == "deleted"}
    m = re.search(r":(\d+)$", ident)
    if m:
        out.update(edition_id=m.group(1), url=item_url(lib, m.group(1)))
    meta = rec.find(_OAI + "metadata")
    fields = {}
    for el in (list(meta[0].iter())[1:] if meta is not None and len(meta) else []):
        if (el.text or "").strip():
            fields.setdefault(el.tag.split("}")[-1], []).append(el.text.strip())
    out.update({k if k not in out else "dc_" + k: v for k, v in fields.items()})
    return out


def oai(http, lib, verb, *, max_records=200, **args):
    """Yield dicts. Verbs: Identify, ListMetadataFormats, ListSets, ListIdentifiers, ListRecords, GetRecord.
    Arguments: metadataPrefix (default oai_dc), set, from_ and until (dates the record CHANGED, not issue dates),
    identifier (an edition id is enough). Lists stop after max_records (None = everything; 20 records a page)."""
    args = {k.rstrip("_"): v for k, v in args.items() if v is not None}
    if verb in ("ListRecords", "ListIdentifiers", "GetRecord"):
        args.setdefault("metadataPrefix", "oai_dc")
    if verb == "GetRecord" and str(args.get("identifier", "")).isdigit():
        repo = _oai_page(http, lib, {"verb": "Identify"}).find(f".//{{*}}repositoryIdentifier")
        host = repo.text.strip() if repo is not None and repo.text else urllib.parse.urlsplit(lib["url"]).netloc
        args["identifier"] = f"oai:{host}:{args['identifier']}"
    params, n = {"verb": verb, **args}, 0
    while True:
        root = _oai_page(http, lib, params)
        if verb == "Identify":
            yield {el.tag.split("}")[-1]: el.text.strip() for el in root.find(_OAI + verb).iter() if (el.text or "").strip()}
            return
        tag = {"ListSets": "set", "ListMetadataFormats": "metadataFormat", "ListIdentifiers": "header"}.get(verb, "record")
        for el in root.iter(_OAI + tag):
            if max_records is not None and n >= max_records:
                return
            n += 1
            yield (_oai_record(lib, el) if tag in ("header", "record")
                   else {c.tag.split("}")[-1]: (c.text or "").strip() for c in el})
        token = root.find(f".//{_OAI}resumptionToken")
        if token is None or not (token.text or "").strip():
            return
        params = {"verb": verb, "resumptionToken": token.text.strip()}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
