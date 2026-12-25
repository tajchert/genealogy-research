"""data.kb.se (National Library of Sweden): the OPEN, public-domain Swedish newspapers, JSON search, no key.

Only issues from the 1640s to before 1920 (from=1920-01-01 finds nothing). Later papers are on
tidningar.kb.se, mostly readable only on site. One Hit = one page, with snippets; url = the IIIF page image
(the @id page links answer "Gone"). robots.txt: none (404).

Proved live Dec 2026 (total): Andersson 480686; Kowalski 3; Kowalski OR Frankowski 152 (TRAP: `|` is not OR);
-Henri = NOT Henri; Kowals* 15; Kowalsk? 5; Kowalski~ 236; "Johann Strauss" 151 vs Johann Strauss 4937;
"Johann Strauss"~5 155; groups work, group AND nonsense 0; nonsense 0; Wiśniewski 0 vs Wisniewski 16 (both
searched). from/to day precision (one day 1); isPartOf takes the exact, case-sensitive paper name, unquoted
("Dagens nyheter" 6664; "Dagens Nyheter", a quoted name or a first word 0; Aftonbladet 26443);
Andersson NOT Johansson 323169 = 480686 - AND 157517; offset pages.
TRAP: sort= is silently ignored (8 spellings tried), so no date sort.
"""
import re
import unicodedata
import urllib.parse

from portal_common import FetchError, Hit, clean_html, date_bounds

API = "https://data.kb.se/search"
PORTAL = {
    "id": "se_kb", "name": "Svenska dagstidningar, open (data.kb.se, Sweden)", "kinds": ["newspaper"],
    "regions": ["se"], "needs": "api", "key_env": None,
    "about": "Swedish dailies, link to the page image",
    "status": "checked Dec 2026: open JSON search, public-domain papers before 1920 only",
    "manual_url": "https://tidningar.kb.se/search?q={q}",
    "syntax": {"or": "OR", "wildcard": "*", "phrase": True, "max_terms": 8},
    "capabilities": {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
                     "title"},
}


def _forms(t):
    t = t.replace('"', " ").strip()
    q = lambda s: f'"{s}"' if " " in s else s
    out = [q(t)]
    if re.search("[ąćęłńóśźż]", t, re.I):
        plain = unicodedata.normalize("NFD", t.translate(str.maketrans("łŁóÓ", "lLoO")))
        out.append(q("".join(c for c in plain if not unicodedata.combining(c))))
    return out


def _or(terms, fuzzy=False):
    out = list(dict.fromkeys(f + "~" if fuzzy and " " not in f and not re.search(r"[*?]", f) else f
                             for t in terms for f in _forms(t)))
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def _near(terms, dist):
    """Proximity with both spellings when there are Polish letters."""
    text = " ".join(terms).replace('"', " ")
    out = [f'"{f.strip(chr(34))}"~{dist}' for f in _forms(text)]
    return out[0] if len(out) == 1 else "(" + " OR ".join(out) + ")"


def compile_query(q):
    """Query -> q text (AND, OR groups, NOT, * ?, ~, "a b"~N), from/to ISO days, isPartOf (one paper name)."""
    uns = set()
    parts = [_or([t], q.fuzzy) for t in q.all] + [_or([p]) for p in q.phrases] + [_or(g, q.fuzzy) for g in q.any if g]
    parts += [_near(ts, dist) for ts, dist in q.near]
    if q.place:
        parts.append(_or([q.place]))
    text = q.raw or " AND ".join(parts)
    text += "".join(f" NOT {f}" for t in q.exclude for f in _forms(t))
    params = {"q": text.strip(), "searchGranularity": "part", "genreForm": "Dagstidningar"}
    lo, hi = date_bounds(q)
    if lo:
        params["from"] = lo
    if hi:
        params["to"] = hi
    if q.titles:
        params["isPartOf"] = q.titles[0]
        if len(q.titles) > 1:
            uns.add("title")
    for feat, v in (("language", q.language), ("pub_place", q.pub_place), ("region", q.region),
                    ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    return {"query": text.strip(), "params": params, "unsupported": sorted(uns),
            "url": "https://tidningar.kb.se/search?" + urllib.parse.urlencode({"q": text.strip()})}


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
        query, params = c["query"], dict(c["params"])
    else:
        params = {"q": _plain(query if not place or place.lower() in query.lower() else f"{query} {place}"),
                  "searchGranularity": "part", "genreForm": "Dagstidningar"}
    if q is None and years:
        if years[0]:
            params["from"] = f"{years[0]}-01-01"
        if years[1]:
            params["to"] = f"{years[1]}-12-31"
    if params.get("from", "") >= "1920":
        http.note("se_kb: only public-domain papers before 1920 are searchable here; use tidningar.kb.se")
    params.update({"limit": min(limit, 100), "offset": 0})
    d = http.get_json(API, params=params, headers={"Accept": "application/json"})
    if not isinstance(d, dict) or "total" not in d or "hits" not in d:
        raise FetchError(API, "unexpected response (no total/hits)")
    hits = []
    for h in d["hits"][:limit]:
        service = h.get("imageServiceId") or ""
        image = f"{service}/full/max/0/default.jpg" if service else h.get("thumbnail", "")
        page = re.search(r"/page/(\d+)", h.get("@id", ""))
        hits.append(Hit(
            portal="se_kb", query=query, kind="newspaper-page", title=h.get("title", "?"),
            date=h.get("datePublished", ""),
            url=image or h.get("@id", ""), page=int(page.group(1)) if page else None, image_url=image,
            snippet=" … ".join(clean_html(s) for s in (h.get("snippets") or [])[:3]),
            holder="National Library of Sweden", rights="public domain",
            extra={"id": h.get("@id"), "newspaper": (h.get("isPartOf") or {}).get("title"), "total": d["total"]}))
    return hits
