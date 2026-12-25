"""Internet Archive - full-text (OCR) search in Polish-language texts: books, memoirs, armorials, and long runs of
official gazettes (Obwieszczenia Publiczne: court notices on missing persons and estates; Dziennik Urzędowy; Maryawita).

Open JSON service behind archive.org's "Search full text" (services/search/beta/page_production; checked Dec 2026, 1-3 s, no
key). The newspaper-archive-search skill has the same service limited to the `newspapers` collection; this adapter has
no such limit and asks for language Polish instead. The collection `polishpublicdomain` holds 1 094 631 items copied (2024) from
Polish digital libraries with fresh OCR: Jagiellonian 812 000, Łódź regional 93 000, Kujawsko-Pomorska 65 000, Pomorska
34 000, RCIN 23 000, KUL 20 000, Elbląg 18 500, UMCS 13 000, Dolnośląska 11 000 - so it reaches texts whose own site
shows a wall. find_copy(http, library_url) turns a dLibra edition address into its copy. One hit = one item or page of
the scan; fetch_text() reads the item's *_djvu.txt around the match.

Proved live Dec 2026 (hits.total): language is written two ways, Siedlce with language:Polish 214, language:pol 18 078, so both
are asked; words are ANDed (Kowalski Siedlce 4 722 = with AND); no Polish stemming (Kowalskiego Siedlce 1 722): give name
forms as an OR group; accents are folded (Łuków = Lukow 541); year:[1900 TO 1939] works but drops items without a year
(many gazettes); sort=date:asc works. About half of the slow queries (common words, 10-20 s) fail within a second
("HTTP 502" inside a 200 or 400 reply), and the identical request then keeps failing while a slightly different one
works; retries therefore ask for one hit more each time.
"""
import re
import time
import urllib.parse

from portal_common import FetchError, Hit, date_bounds, fold

API = "https://archive.org/services/search/beta/page_production/"
ADV = "https://archive.org/advancedsearch.php"
PORTAL = {
    "id": "ia_texts", "name": "Internet Archive (Polish texts, full text)",
    "kinds": ["book", "periodical", "newspaper", "article"], "regions": ["pl", "diaspora"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open JSON full-text search, 1-20 s, sometimes a backend 502 (retried)",
    "manual_url": "https://archive.org/search?query={q}+AND+language%3A%28Polish+OR+pol%29&sin=TXT",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 6},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "date_year", "title", "language", "sort"},
}
LANGS = {"pl": "(Polish OR pol)", "de": "(German OR ger OR deu)", "ru": "(Russian OR rus)", "la": "(Latin OR lat)",
         "en": "(English OR eng)", "fr": "(French OR fre OR fra)", "yi": "(Yiddish OR yid)", "uk": "(Ukrainian OR ukr)"}
TRIES = 5
# scans copied from Polish digital libraries carry the host name in the identifier: full text of libraries that show a wall
MIRRORS = {"jbc.bj.uj.edu.pl": "Jagiellońska Biblioteka Cyfrowa", "bc.wbp.lodz.pl": "Regionalia Ziemi Łódzkiej",
           "kpbc.umk.pl": "Kujawsko-Pomorska Biblioteka Cyfrowa", "pbc.gda.pl": "Pomorska Biblioteka Cyfrowa",
           "rcin.org.pl": "RCIN", "dlibra.kul.pl": "Biblioteka KUL", "dlibra.umcs.lublin.pl": "Biblioteka Cyfrowa UMCS",
           "dlibra.bibliotekaelblaska.pl": "Elbląska Biblioteka Cyfrowa", "dbc.wroc.pl": "Dolnośląska Biblioteka Cyfrowa"}


def _it(t, fuzzy=False):
    t = t.strip().replace('"', "")
    if " " in t:
        return f'"{t}"'
    if re.search(r"[*?]", t):
        return t
    return t + "~1" if fuzzy and len(t) > 4 else f'"{t}"'


def _full(text, lo, hi, lang, titles=()):
    parts = [f"({text})" if " " in text and not re.fullmatch(r'"[^"]*"', text) else text] if text else []
    parts.append(f"language:{lang}")
    if lo or hi:
        parts.append(f"year:[{lo or 1000} TO {hi or 2100}]")
    if titles:
        ts = ['title:"' + t.replace('"', "") + '"' for t in titles]
        parts.append("(" + " OR ".join(ts) + ")" if len(ts) > 1 else ts[0])
    return " AND ".join(parts)


def compile_query(q):
    """Query -> words ANDed, "phrases", (a OR b), -x, Kowal*, term~1; language (Polish by default), year and title filters."""
    uns = set()
    cl = [_it(t, q.fuzzy) for t in q.all] + [f'"{p}"' for p in q.phrases]
    for g in (g for g in q.any if g):
        cl.append("(" + " OR ".join(_it(t, q.fuzzy) for t in g) + ")" if len(g) > 1 else _it(g[0], q.fuzzy))
    for terms, _ in q.near:
        cl += [_it(t) for t in terms]
        uns.add("near")
    if q.place and fold(q.place) not in fold(" ".join(cl)):
        cl.append(_it(q.place))
    text = q.raw or " AND ".join(dict.fromkeys(cl)) + "".join(f" -{_it(t)}" for t in q.exclude)
    if any("?" in t for t in q.all + [x for g in q.any for x in g]):
        uns.add("wildcard")
    lo, hi = date_bounds(q)
    if (lo and lo[5:] != "01-01") or (hi and hi[5:] != "12-31"):
        uns.add("date_day")
    lang = LANGS.get((q.language or "pl").lower(), "")
    if not lang:
        uns.add("language")
        lang = LANGS["pl"]
    for feat, v in (("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    params = {"user_query": _full(text, lo[:4], hi[:4], lang, q.titles)}
    if q.sort in ("date_asc", "date_desc"):
        params["sort"] = "date:" + ("asc" if q.sort == "date_asc" else "desc")
    url = "https://archive.org/search?" + urllib.parse.urlencode([("query", params["user_query"]), ("sin", "TXT")])
    return {"query": text, "params": params, "unsupported": sorted(uns), "url": url}


def _ask(http, params):
    for n in range(TRIES):
        params = {**params, "hits_per_page": params["hits_per_page"] + (n > 0)}     # see the note on retries above
        try:
            data = http.get_json(API, params=params)
            err = (data.get("response") or {}).get("error")
        except FetchError as e:
            if e.status != 400 or "502" not in e.body:     # any other 400 is our request's fault: say so once
                raise
            data, err = {}, "HTTP 400 (backend 502)"
        if not err:
            return data["response"].get("body", {}).get("hits", {})
        http.forget(API, params=params)            # don't replay the broken answer from the cache
        if n < TRIES - 1 and not http.offline:
            time.sleep(1)
    raise FetchError(API, "Internet Archive search backend error: " + str(err)[:200], slow=True,
                     tries=TRIES)


def _one(v):
    return ", ".join(map(str, v)) if isinstance(v, list) else str(v or "")


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        query, extra = c["query"], c["params"]
    else:
        if re.fullmatch(r"[\w\s]+", query) and not re.search(r"\b(AND|OR|NOT)\b", query):
            query = " AND ".join(_it(w) for w in query.split())
        text = (f"({query})" if " OR " in query else query) + f" AND {_it(place)}" if place and fold(place) not in fold(query) else query
        query, extra = text, {"user_query": _full(text, *(years or (None, None)), LANGS["pl"])}
    if "year:[" in extra["user_query"]:
        http.note("year filter: Internet Archive items without a year (many Polish gazettes) are left out")
    body = _ask(http, {"service_backend": "fts", "page_type": "search_results", "page": 1, "aggregations": "false",
                       "hits_per_page": max(1, min(limit, 100)), **extra})
    hits = []
    for h in (body.get("hits") or [])[:limit]:
        f = h.get("fields", {})
        ident, pg = f.get("identifier", ""), f.get("page_num")
        snippet = re.sub(r"\{\{\{(.*?)\}\}\}", r"**\1**", " … ".join(h.get("highlight", {}).get("text", [])[:3]))
        words = " ".join(dict.fromkeys(re.findall(r"\*\*(.+?)\*\*", snippet))) or query
        colls = f.get("collection") or []
        title = _one(f.get("title")) or ident
        kind = ("newspaper" if "newspapers" in colls else "periodical" if "periodicals" in colls or
                "magazine_rack" in colls or re.search(r"\b(nr|№|R\.)\s*\d", title) else "book")
        url = f"https://archive.org/details/{ident}"
        if not pg:                  # whole item indexed as one text: open it with the search box filled in
            url += f"?q={urllib.parse.quote(words)}"
        else:
            url += f"/page/n{pg}/mode/2up?q={urllib.parse.quote(words)}"
        hits.append(Hit(
            portal="ia_texts", query=query, kind=kind, title=title, url=url, snippet=re.sub(r"\s+", " ", snippet),
            date=_one(f.get("date"))[:10] or _one(f.get("year")), page=str(pg) if pg else "",
            holder=next((v + " (copy at archive.org)" for k, v in MIRRORS.items() if ident.startswith(k)),
                        "Internet Archive"), signature=ident,
            extra={"identifier": ident, "basename": f.get("file_basename"), "creator": _one(f.get("creator")),
                   "total": body.get("total")}))
    return hits


def find_copy(http, library_url):
    """The archive.org copy of a dLibra edition (address ending in ?id=N, /edition/N or /publication/N), or None:
    {"identifier", "title", "date", "url", "text_url", "pdf_url"}. Lets a text be read when the library shows a wall."""
    m = re.match(r"https?://(?:www\.)?([^/]+)/dlibra/.*?(?:[?&]id=|/edition/|/publication/)(\d+)", library_url)
    if not m:
        return None
    addr = f"{m.group(1)}/dlibra/doccontent?id={m.group(2)}"
    data = http.get_json(ADV, params=[("q", f'original_url:"https://{addr}" OR original_url:"http://{addr}"'), ("rows", 1),
                                      ("output", "json")] + [("fl[]", x) for x in ("identifier", "title", "date")])
    docs = (data.get("response") or {}).get("docs") or []
    if not docs:
        return None
    ident = docs[0]["identifier"]
    names = [f.get("name", "") for f in http.get_json(f"https://archive.org/metadata/{ident}/files").get("result") or []]
    base = f"https://archive.org/download/{urllib.parse.quote(ident)}/"

    def link(end):
        return next((base + urllib.parse.quote(n) for n in names if n.endswith(end)), None)
    return {"identifier": ident, "title": _one(docs[0].get("title")), "date": _one(docs[0].get("date"))[:10],
            "url": f"https://archive.org/details/{ident}", "text_url": link("_djvu.txt"), "pdf_url": link(".pdf")}


def fetch_text(http, hit):
    """OCR around the matched words (up to 3 windows of ~3000 characters) from <basename>_djvu.txt (can be MBs)."""
    ident, base = hit.extra.get("identifier"), hit.extra.get("basename")
    if not (ident and base):
        return ""
    text = http.get_text(f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(base)}_djvu.txt")
    words = [w for w in re.findall(r"\w{4,}", hit.query)] + re.findall(r"\*\*(.+?)\*\*", hit.snippet)
    spans = []
    for n in dict.fromkeys(re.findall(r'"([^"]+)"', hit.query) + words):       # one window per word, query order first
        for m in list(re.finditer(re.escape(n), text, re.I))[:1]:
            a, b = max(0, m.start() - 1500), min(len(text), m.end() + 1500)
            if len(spans) < 3 and not any(a < y and b > x for x, y in spans):
                spans.append((a, b))
    return "\n\n[…]\n\n".join(text[a:b] for a, b in sorted(spans)) or text[:4000]
