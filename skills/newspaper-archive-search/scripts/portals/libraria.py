"""Libraria.ua: archive of Ukrainian periodicals online (Lviv Polish/German/Yiddish/Ukrainian papers: Chwila,
Lemberger Zeitung, Dilo, Gazeta Lwowska ...), full-text article search.

Plain server-rendered HTML (checked Dec 2026): GET https://libraria.ua/search/?Search=<words>
Each result = one article with an OCR context (<b> marks the match), issue number, date and page; the page
also lists matching illustrations and a count of title hits. Cloudflare's passive JS check is present but
did not challenge plain requests; if it ever does, detect_wall raises WallError and the user gets the link.
Query syntax: plain words, "quoted phrase". Years are filtered client-side. No fetch_text: the article
viewer loads page images, not text.

Advanced search (compile_query, proved live Dec 2026, hit counts): "Jan Wróbel" 5 < "Jan Wróbel"~1 7 < ~3 11 <
~10 21 < ~50 66 (phrase + near work). The boolean operators (AND/OR/NOT, groups) behave inconsistently, so they
are not declared and stay post-filtered; there are no date, title, language or sort parameters.
"""
import html as _html
import re
import urllib.parse

from portal_common import FEATURES, Hit, clean_html, query_features

BASE = "https://libraria.ua"
PORTAL = {
    "id": "libraria", "name": "Libraria.ua (Ukrainian periodicals archive)", "kinds": ["newspaper"],
    "regions": ["ua", "pl", "at"], "needs": "api", "key_env": None,
    "about": "Polish, Yiddish, Ukrainian papers",
    "status": "checked Dec 2026: server-rendered HTML search, ~1-3 s, OCR context per article",
    "manual_url": "https://libraria.ua/search/?Search={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
    "capabilities": {"phrase", "near"},
}
_ART = re.compile(r'<div class="article">(.*?)(?=<div class="article">|<div class="pagination|\Z)', re.S)


def parse(page, query, years=None, limit=20):
    out = []
    for blk in _ART.findall(page):
        a = re.search(r'<div class="news_name">.*?<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        if not a:
            continue
        meta = re.search(r"<b>([^<]+)</b>\s*[^<]*?<b>(\d{2}\.\d{2}\.\d{4})</b>[^<]*<b>(\d+)</b>", blk)
        ctx = re.search(r'<div class="text_chunk">(.*?)</div>', blk, re.S)
        issue, date, pg = (meta.group(1), meta.group(2), meta.group(3)) if meta else ("", "", "")
        y = int(date[-4:]) if date else None
        if years and y and ((years[0] and y < years[0]) or (years[1] and y > years[1])):
            continue
        img = re.search(r'<img [^>]*src="([^"]+)"', blk)
        out.append(Hit(
            portal="libraria", query=query, title=f"{issue}: {clean_html(a.group(2)).replace('**', '')}".strip(": "),
            url=BASE + _html.unescape(a.group(1)), date=date, kind="article", page=pg,
            snippet=clean_html(ctx.group(1)) if ctx else "", image_url=BASE + img.group(1) if img else "",
            holder="Libraria.ua", extra={"issue": issue}))
        if len(out) >= limit:
            break
    return out


def _t(t):
    return f'"{t}"' if " " in t else t


def compile_query(q):
    """Query -> Search text: terms, "quoted phrases", "a b"~N near (Lucene style, proved by count: "Jan Wrobel" 5,
    ~1 7, ~3 11, ~10 21, ~50 66) and the first form of each any-group. The engine's boolean operators behave
    inconsistently, so only phrase and near are declared; everything else is post-filtered."""
    uns = query_features(q) - {"phrase", "near"}
    cl = [_t(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
    cl += [_t(g[0]) for g in q.any if g]
    wild = any(re.search(r"[*?]", t) for t in list(q.all) + [x for ts, _ in q.near for x in ts])
    for terms, dist in q.near:
        if wild:
            uns.add("near")
            cl.extend(_t(t) for t in terms)
        else:
            cl.append('"' + " ".join(terms) + f'"~{max(1, int(dist or 1))}')
    if q.place and q.place.lower() not in " ".join(cl).lower():
        cl.append(_t(q.place))
    text = q.raw or " ".join(dict.fromkeys(cl))
    return {"query": text, "params": {"Search": text}, "unsupported": sorted(uns, key=FEATURES.index),
            "url": PORTAL["manual_url"].format(q=urllib.parse.quote(text))}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        q = compile_query(q)["query"]
    else:
        q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    page = http.get_text(BASE + "/search/", params={"Search": q})
    return parse(page, q, years, limit)
