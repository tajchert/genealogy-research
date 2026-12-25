"""Spanish regional digital libraries on the DIGIBIS platform (one request per library).

GET <base>/consulta/resultados_ocr.do?general_ocr=on&busq_general=... ; 50 records per page (no paging: it needs a
session). Counts on Galiciana, checked Dec 2026: words ANDed (Juan Kowalski 77 records, phrase "Juan Kowalski" 2);
wildcard works (Kowals* 183 against Kowalski 121); AND is read as a word, OR/NOT/-/+ do not work (Kowalski OR
Kowalsky 0, although Kowalsky 23); Łódź = Lodz (887); nonsense 0 with "Non hai resultados". Dates are whole years
(busq_rango0/1_fechainicial__fechafinal=yyyy; dd/mm/yyyy is silently ignored): 1900-1909 gives 7 of 121.
busq_titulo filters by title; campoOrden=fechapublicacionorden with ordenDesc=N/S sorts.
Totals without dates: jcyl (18 for 1900-1939), bvpb 5 (mostly books), aragon 32, andalucia 20.
Aragon with 1900-1939 returned a page without any count: reported as a failed host, not as zero.
Galiciana once answered with a bot-check script; that is raised as a wall, never solved. ClaudeBot and Claude-Web
(training crawlers) are listed in these robots.txt files.
"""
import html
import re
import urllib.parse

import portal_common as pc
from portal_common import (FEATURES, FetchError, Hit, WallError, common_stem, date_bounds, query_features,
                           query_years)

HOSTS = {
    "galiciana": ("https://biblioteca.galiciana.gal/gl", "Galiciana (Galicia)"),
    "cyl": ("https://bibliotecadigital.jcyl.es/es", "Biblioteca Digital de Castilla y León"),
    "bvpb": ("https://bvpb.mcu.es/es", "Biblioteca Virtual del Patrimonio Bibliográfico"),
    "aragon": ("https://bibliotecavirtual.aragon.es/es", "Biblioteca Virtual de Aragón"),
    "andalucia": ("https://www.bibliotecadigitaldeandalucia.es/catalogo/es",
                  "Biblioteca Digital de Andalucía"),
}
MONTHS = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre "
          "xaneiro febreiro marzo abril maio xuño xullo agosto setembro outubro novembro decembro").split()

PORTAL = {
    "id": "digibis",
    "name": "Spanish regional libraries (Galiciana, Castilla y León, Aragón, Andalucía, BVPB)",
    "kinds": ["newspaper"],
    "regions": ["es"],
    "needs": "api",
    "key_env": None,
    "about": "5 Spanish regional libraries",
    "status": "checked Dec 2026: scriptable GET, full-text OCR, free, no login",
    "manual_url": HOSTS["galiciana"][0] + "/consulta/resultados_ocr.do?general_ocr=on&busq_general={q}",
    "syntax": {"or": "", "wildcard": "*", "phrase": '"{}"', "max_terms": 8},
    "capabilities": {"phrase", "wildcard", "date_year", "title", "sort"},
}


def compile_query(q):
    used = query_features(q)
    uns = used & {"not", "fuzzy", "near", "pub_place", "language", "region"}
    words = list(q.all) + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else [])
    for group in (g for g in q.any if g):
        words.append(common_stem(group) or group[0])
        if len(group) > 1:
            uns |= used & {"boolean", "group"}
    text = q.raw or " ".join([f'"{t}"' if " " in t else t for t in words] + [f'"{p}"' for p in q.phrases])
    params = {"general_ocr": "on", "busq_general": text}
    a, b = date_bounds(q)
    if a or b:
        params["busq_rango0_fechainicial__fechafinal"] = a[:4] if a else "1600"
        params["busq_rango1_fechainicial__fechafinal"] = b[:4] if b else "2030"
        if (a and a[5:] != "01-01") or (b and b[5:] != "12-31"):
            uns.add("date_day")
    if q.titles:
        params["busq_titulo"] = q.titles[0]
        if len(q.titles) > 1:
            uns.add("title")
    if q.sort in ("date_asc", "date_desc"):
        params["campoOrden"] = "fechapublicacionorden"
        params["ordenDesc"] = "N" if q.sort == "date_asc" else "S"
    return {"query": text, "params": params, "unsupported": sorted(uns, key=FEATURES.index),
            "url": HOSTS["galiciana"][0] + "/consulta/resultados_ocr.do?" + urllib.parse.urlencode(params)}


def _clean(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def _date(text):
    m = re.search(r"\b(\d\d)/(\d\d)/(\d{4})\b", text)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.search(r"\b(1[6-9]\d\d|20\d\d) ([a-zñ]+) (\d{1,2})\b", text.lower())
    if m and m.group(2) in MONTHS:
        return f"{m.group(1)}-{MONTHS.index(m.group(2)) % 12 + 1:02d}-{int(m.group(3)):02d}"
    m = re.search(r"\b(1[6-9]\d\d|20\d\d)\b", text)
    return m.group(1) if m else ""


def _parse(body, query, base, holder, url):
    if len(body) < 6000 and ("eval(function(p,a,c,k" in body or "fwb_dat" in body):
        raise WallError(url, "bot-check script instead of results")
    items = re.split(r'<li class="nav_registro_(?:impar|par) nav_registro[^"]*"', body)[1:]
    total = re.search(r"\d+\s+de\s+([\d.]+)", _clean(body))
    if not items:
        if re.search(r"Non hai resultados|No hay resultados|No se han encontrado", body):
            return []
        raise FetchError(url, "DIGIBIS: page has neither records nor a no-result message")
    hits = []
    for block in items:
        t = re.search(r'<span class="titulo">\s*<a href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not t:
            continue
        title = _clean(t.group(2))
        pub = re.search(r'<span class="datos_publicacion">(.*?)</span>', block, re.S)
        parent = re.search(r'<span class="publicacion_madre">(.*?)</span>', block, re.S)
        snip = re.search(r'<ul class="texto_ocurrencias">(.*?)</ul>', block, re.S)
        page = re.search(r'class="unidad_textual".*?<a [^>]*href="([^"]*grupo\.do[^"]*)"[^>]*>(.*?)</a>',
                         block, re.S)
        record = urllib.parse.urljoin(url, html.unescape(t.group(1)))
        num = re.search(r"(\d+)\s*$", _clean(page.group(2))) if page else None
        hits.append(Hit(portal="digibis", query=query, title=title,
                        url=urllib.parse.urljoin(url, html.unescape(page.group(1))) if page else record,
                        date=_date(title) or _date(_clean(pub.group(1)) if pub else ""), kind="newspaper-page",
                        snippet=_clean(snip.group(1))[:300] if snip
                        else _clean(parent.group(1)) if parent else "",
                        page=num.group(1) if num else "", holder=holder,
                        extra={"record": record, "total": total.group(1) if total else ""}))
    if not hits:
        raise FetchError(url, "DIGIBIS: records found but no title parsed (layout changed?)")
    return hits


def search(http, query, *, years=None, place=None, limit=20, q=None):
    q = q if q is not None else pc.Query(raw=query)
    params = dict(compile_query(q)["params"])
    years = query_years(q) or years
    if years and (years[0] or years[1]):
        params.setdefault("busq_rango0_fechainicial__fechafinal", str(years[0] or 1600))
        params.setdefault("busq_rango1_fechainicial__fechafinal", str(years[1] or 2030))
    if place and not q.place:
        params["busq_general"] += f" {place}"
    if not params["busq_general"]:
        return []
    found, errors = [], []
    for base, holder in HOSTS.values():
        url = base + "/consulta/resultados_ocr.do?" + urllib.parse.urlencode(params)
        try:
            found.append(_parse(http.get_text(url), query, base, holder, url))
        except (FetchError, WallError) as e:
            errors.append((holder, e))
    if errors and not any(found):
        raise errors[0][1]
    for holder, e in errors:
        http.note(f"{holder} not searched: {getattr(e, 'msg', e)}")
    # one hit per library in turn, so the limit does not drop whole libraries
    hits = []
    for i in range(max(map(len, found), default=0)):
        hits += [lst[i] for lst in found if i < len(lst)]
    return hits[:limit]
