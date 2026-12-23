"""Hemeroteca Digital Brasileira (Biblioteca Nacional do Brasil): manual, browser only.

The DocReader page (memoria.bn.gov.br/DocReader/DocReader.aspx?bib=<title>&pesq=<words>&pagfis=1) fills
its occurrence counter with JavaScript and ships a CAPTCHA add-on, so it is not automated. Checked
Dec 2026 in a browser: pesq=Kosciuszko on bib 089842_01 showed the "Ocorrencias" counter (0/1). One link
searches ONE title and decade; quote an exact phrase. Default link: Correio da Manhã (Rio), whose ids are
089842_01 = 1901-1909, _03 = 1920-1929, _07 = 1960-1969 (titles read Dec 2026; the others follow the order).
"""
import unicodedata
import urllib.parse

from portal_common import WallError, date_bounds

PORTAL = {
    "id": "br_hemeroteca",
    "name": "Hemeroteca Digital Brasileira (BN Brasil)",
    "kinds": ["newspaper"],
    "regions": ["br", "diaspora"],
    "needs": "manual",
    "key_env": None,
    "status": "checked Dec 2026: browser only (counter filled by JavaScript, CAPTCHA add-on); one title per search",
    "manual_url": "https://memoria.bn.gov.br/DocReader/DocReader.aspx?bib=089842_01&pesq={q}&pagfis=1",
    "syntax": {"or": False, "wildcard": False, "phrase": True, "max_terms": 3},
    "capabilities": {"phrase"},
}


def _bib(year):
    part = 1 if not year or year < 1910 else min(7, (year - 1900) // 10 + 1)
    return f"089842_{part:02d}"


def _latin1(text):
    """The DocReader reads latin-1: keep those letters, strip accents from the others (Kościuszko)."""
    out = []
    for c in text.replace("ł", "l").replace("Ł", "L"):
        if ord(c) > 255:
            c = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x))
        out.append(c)
    return "".join(out)


def _url(text, year):
    return PORTAL["manual_url"].format(q=urllib.parse.quote(_latin1(text), encoding="latin-1", errors="replace")) \
        .replace("089842_01", _bib(year))


def compile_query(q):
    words = [q.raw] if q.raw else list(q.all) + [f'"{p}"' for p in q.phrases] + [g[0] for g in q.any if g]
    words += [] if q.raw else [f'"{" ".join(terms)}"' for terms, _ in q.near]
    if q.place:
        words.append(q.place)
    text = " ".join(f'"{w}"' if " " in w and not w.startswith('"') and not q.raw else w for w in words)
    uns = set()
    for feat, v in (("boolean", any(len(g) > 1 for g in q.any)), ("not", q.exclude), ("near", q.near),
                    ("fuzzy", q.fuzzy), ("title", q.titles), ("language", q.language),
                    ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    lo, hi = date_bounds(q)
    if (lo or hi) and not (lo and hi and _bib(int(lo[:4])) == _bib(int(hi[:4])) and lo[:4] >= "1901"):
        uns.add("date_year")          # one link = one decade
    return {"query": text, "params": {}, "unsupported": sorted(uns), "url": _url(text, int(lo[:4]) if lo else None)}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        url = compile_query(q)["url"]
    else:
        text = f'{query} {place}' if place and place.lower() not in query.lower() else query
        url = _url(text, years[0] if years else None)
    raise WallError(url, "manual portal (browser only). The link searches Correio da Manhã for one decade; "
                         "pick other titles (Jornal do Commercio, Gazeta de Notícias, state papers) on the site")
