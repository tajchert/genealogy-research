"""HNDM, Hemeroteca Nacional Digital de México (UNAM): Mexican newspapers and periodicals 1722 to today,
OCR full text, free, no login, no robots.txt (404). Also French, English and other foreign-community papers
printed in Mexico.

Request: the advanced search form (/consulta/busqueda/avanzada) as a GET, the same URL its own pager uses
(checked Dec 2026); plain HTTP, no key, no session. Three text rows, date fields, title and language filters.
One hit = one newspaper page with title, date, city and page number; no OCR snippet and no text layer in the
page PDF (extra.pdf), so read the page visually. Some pages are "restricted" (on site in Mexico City only).

Proved live Dec 2026 ("Mostrando resultados: ... de N"): Smith 111 079; Kowalski 300; exact phrase "Jan
Kowalski" 3 (all words 41); Kowalski OR Nowakowski 340; Kowalski AND Juan 163; Kowalski AND (Juan OR Pedro)
181; Kowalski NOT Juan 137 (= 300-163), NOT "Juan Pedro" (either word) 119; Kowal* 911, Kowalsk? 400;
Muller = Müller 20 069 (accents folded); nonsense: "no produjo resultados"; dates 1900..1910 27, 1905 5,
April 1905 1 (day fields); title "Voz de México, La" 3; public-access only 218; language Inglés 417 /
Francés 8 / Español 110 937 of Smith; sort oldest / newest first; max 20, 30 or 40 per page.
Not supported: fuzzy, proximity, place of publication and state (form filters, not wired), region.
A title must be spelt exactly as in the form's list, else the site answers HTTP 500 or nothing.
"""
import re
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds, fold, query_years

BASE = "https://hndm.iib.unam.mx/consulta"
SEARCH = BASE + "/busqueda/avanzada/"
PORTAL = {
    "id": "hndm", "name": "Hemeroteca Nacional Digital de México", "kinds": ["newspaper"],
    "regions": ["mx"], "needs": "api", "key_env": None,
    "about": "Mexican press",
    "status": "checked Dec 2026: open advanced-search GET, OCR full text, page hits without snippets, 2-10 s",
    "manual_url": SEARCH + "?buscarEn=ocr&palabrasBuscar=1&palabrasTexto={q}&filtros=titulo%3A*&buscarPor=4"
                           "&offset=0&max=20",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 3},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "date_day", "date_year", "title",
                     "language", "sort"},
}
ALL, PHRASE, ANY, NOT = 1, 2, 3, 6                  # "Opciones" of a text row
LANGS = {"es": "Español", "en": "Inglés", "fr": "Francés"}
SORTS = {"date_asc": "fecha_sort-asc", "date_desc": "fecha_sort-desc"}
FIRST_DAY, LAST_DAY = "1722-01-01", "2030-12-31"


def _params(rows, lo="", hi="", titles=(), language="", sort="", limit=20):
    """rows: [(mode, text)], at most 3 -> the form's fields."""
    rows = list(rows) + [(ALL, "")] * (3 - len(rows))
    p = []
    for i, (mode, text) in enumerate(rows):
        n = "" if i == 0 else str(i + 1)
        p += [(f"buscarEn{n}", "ocr"), (f"palabrasBuscar{n}", mode), (f"palabrasTexto{n}", text)]
    # each filter value is URL-encoded inside the form value, as the site's own select does
    for t in titles:
        p.append(("filtros", "titulo:%22" + urllib.parse.quote_plus(t.strip()) + "%22"))
    if not titles:
        p.append(("filtros", "titulo:*"))
    if language:
        p.append(("filtros", "idioma:%22" + urllib.parse.quote_plus(language) + "%22"))
    if lo or hi:
        a, b = (lo or FIRST_DAY).split("-"), (hi or LAST_DAY).split("-")
        p += [("buscarPor", 1)] + list(zip(("danio", "dmes", "ddia", "hanio", "hmes", "hdia"), a + b))
    else:
        p.append(("buscarPor", 4))
    if sort:
        p.append(("orden", sort))
    p += [("offset", 0), ("max", 20 if limit <= 20 else 30 if limit <= 30 else 40)]
    return p


def _show(t):
    t = t.strip().strip('"')
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> at most three form rows (all words, a phrase, an OR group, NOT words) plus date, title,
    language and sort fields."""
    uns, rows, shown = set(), [], []
    words, phrases = [], [p for p in q.phrases]
    for t in list(q.all) + ([q.place] if q.place else []):
        (phrases if " " in t.strip() else words).append(t.strip().strip('"'))
    groups = []
    for g in (g for g in q.any if g):
        if len(g) == 1:
            (phrases if " " in g[0] else words).append(g[0])
        elif any(" " in t for t in g):
            uns.add("boolean")             # an OR row takes single words only: keep the first member
            (phrases if " " in g[0].strip() else words).append(g[0].strip().strip('"'))
        else:
            groups.append(g)
    for terms, _ in q.near:
        words += [t for t in terms]
        uns.add("near")
    words = list(dict.fromkeys(words))
    if q.raw:
        words, phrases, groups = [q.raw], [], []
    if words:
        rows.append((ALL, " ".join(words)))
        shown.append(" ".join(_show(w) for w in words))
    for p in phrases:
        rows.append((PHRASE, p.strip('"')))
        shown.append(f'"{p.strip(chr(34))}"')
    for g in groups:
        rows.append((ANY, " ".join(g)))
        shown.append("(" + " OR ".join(g) + ")")
    excluded = [t for t in q.exclude if " " not in t.strip()]
    if len(excluded) != len(q.exclude):
        uns.add("not")                     # a NOT row excludes each word, not a phrase
    room = 3 - (1 if excluded else 0)
    for mode, _ in rows[room:]:
        uns.add("phrase" if mode == PHRASE else "group")
    rows, shown = rows[:room], shown[:room]     # the form has three rows
    if excluded:
        rows.append((NOT, " ".join(excluded)))
        shown += [f"NOT {t}" for t in excluded]
    language = ""
    if q.language:
        language = LANGS.get(q.language.lower(), "")
        if not language:
            uns.add("language")
    for feat, v in (("fuzzy", q.fuzzy), ("pub_place", q.pub_place), ("region", q.region)):
        if v:
            uns.add(feat)
    sort = SORTS.get(q.sort, "")
    if q.sort not in ("", "relevance") and not sort:
        uns.add("sort")
    lo, hi = date_bounds(q)
    params = _params(rows, lo, hi, q.titles, language, sort)
    return {"query": " ".join(shown), "params": params, "unsupported": sorted(uns),
            "url": SEARCH + "?" + urllib.parse.urlencode(params)}


def _plain_rows(query, place):
    """Plain query: the first quoted phrase gets its own row, other words are ANDed."""
    phrases = re.findall(r'"([^"]+)"', query)
    rest = [w for w in re.sub(r'"[^"]*"', " ", query).split() if w not in ("AND",)]
    for p in phrases[2:]:
        rest += p.split()
    if place and fold(place) not in fold(query):
        rest.append(place)
    rows = [(ALL, " ".join(rest))] if rest else []
    return (rows + [(PHRASE, p) for p in phrases[:2]])[:3]


def parse(html, url):
    """Result page -> (total, [dict]). Raises FetchError when it is neither results nor the zero-hit page."""
    visible = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    if "no produjo resultados" in visible:
        return 0, []
    m = re.search(r"Mostrando resultados:\s*\d+\s*a\s*\d+\s*de\s*([\d.,]+)", clean_html(visible))
    rows = []
    for block in visible.split('<div class="res-registro">')[1:]:
        link = re.search(r'/pagina/visualizar/([0-9a-f]{24})', block)
        if not link:
            continue

        def field(label):
            f = re.search(r"<dt>\s*" + label + r":(?:&nbsp;)?\s*</dt>\s*<dd[^>]*>(.*?)</dd>", block, re.S)
            return clean_html(f.group(1)).replace("\xa0", " ").strip() if f else ""
        title = re.search(r'<input type="submit" value="([^"]*)" class="titulo"', block)
        rows.append({"id": link.group(1), "title": clean_html(title.group(1)) if title else "",
                     "subtitle": field("Subtítulo"), "date": field("Fecha"), "place": field("Publicada en"),
                     "page": field("Página"), "language": field("Idiomas")})
    if not m or not rows:
        raise FetchError(url, "unexpected HNDM page (neither results nor the zero-result message)")
    return int(re.sub(r"\D", "", m.group(1))), rows


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        c = compile_query(q)
        params, query = c["params"][:-2], c["query"]
        params += _params([], limit=limit)[-2:]
    else:
        lo = f"{years[0]}-01-01" if years and years[0] else ""
        hi = f"{years[1]}-12-31" if years and years[1] else ""
        params = _params(_plain_rows(query, place), lo, hi, limit=limit)
    html = http.get_text(SEARCH, params=params)
    total, rows = parse(html, SEARCH)
    if limit > 40 and total > 40:
        http.note(f"first 40 of {total} pages only; narrow by years or title")
    words = " ".join(str(v) for k, v in params if k in ("palabrasTexto",) and v)
    hits = []
    for r in rows[:limit]:
        view = f"{BASE}/pagina/visualizar/{r['id']}?palabras={urllib.parse.quote(words)}"
        hits.append(Hit(
            portal="hndm", query=query, kind="newspaper-page", title=f"{r['title']} {r['date']}".strip(),
            date=r["date"], url=view, page=r["page"],
            snippet="",    # no OCR text: metadata here would make the runner fail near/phrase checks
            holder="Hemeroteca Nacional de México (UNAM)",
            extra={"id": r["id"], "paper": r["title"], "total": total,
                   "about": " · ".join(x for x in (r["subtitle"], r["place"], r["language"]) if x),
                   "pdf": f"{BASE}/publicacion/pdf/{r['id']}.pdf"}))
    return hits
