"""BelgicaPress (KBR, Brussels) — 193 Belgian newspapers 1800-1989 (FR/NL/DE), OCR full-text search.

The site's own JS posts to php/restAdvSearch.php (found Dec 2026); plain HTTP, no key. The endpoint
returns hit COUNTS per newspaper title (not page snippets), so one Hit = one newspaper title with
"N hits (F free to read)" and a link to that paper's KBR record; page-level results and the OCR text
need the BelgicaPress viewer (open `extra.search_url` — same query, all papers). No fetch_text.
Query: words ANDed (all_q); quotes, OR and wildcards are stripped by the site, so give plain words.
`free` counts are pages that are public domain / viewable online; `nonfree` need an on-site KBR visit.

Advanced search (compile_query = the advanced form's fields; proved live Dec 2026, "total" of the response):
  all_q Leopold 1 318 419; all_q "Leopold Albert" (both words) 566 166; exact_q "Leopold Albert" 352 (phrase);
  any_q "Leopold Albert" 2 173 684 (OR); all_q Leopold + none_q Albert 752 253 (NOT); from_d/to_d 1925 ->
  20 830, 1925-03 -> 2 039, 1925-03-10..1925-03-12 -> 175 (day precision, ISO dates); per=15438406 (a paper's
  idn, Le Soir) -> 157 800 with 1 paper; per_lang nl 350 409 / fr 3 064 728 / de 192 640. Not supported:
  wildcards (Leopol* = the word "Leopol", 11 903), fuzzy, proximity, sort (per-title counts only), place of
  publication, region, a second exact phrase, a second OR group, several papers at once (`per` takes one id).
"""
import json
import re
import urllib.parse

from portal_common import Hit, date_bounds

BASE = "https://www.belgicapress.be"
PORTAL = {
    "id": "belgicapress", "name": "BelgicaPress (KBR)", "kinds": ["newspaper"],
    "regions": ["be", "nl", "fr"], "needs": "api", "key_env": None,
    "about": "Belgian press 1800-1989",
    "status": "checked Dec 2026: open POST endpoint, per-title hit counts only (no snippets/OCR)",
    "manual_url": BASE + "/pressshow.php?adv=0&all_q={q}&any_q=&exact_q=&none_q=&from_d=&to_d=&per_lang=&per=&lang=en&per_type=0&per_sel=0",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
    "capabilities": {"phrase", "boolean", "not", "date_day", "date_year", "title", "language"},
}
FORM_KEYS = ("all_q", "any_q", "exact_q", "none_q", "from_d", "to_d", "per_lang", "per")
LANGS = {"nl", "fr", "de"}


def _form(**kw):
    f = {"all_q": "", "any_q": "", "exact_q": "", "none_q": "", "from_d": "", "to_d": "", "per_lang": "",
         "per": "", "lang": "en", "per_type": "0", "per_sel": "0"}
    f.update(kw)
    return f


def _plain(t):
    return re.sub(r'["*+:=?!]', " ", t).strip()


def compile_query(q):
    """Query -> advanced-form fields: all_q (words ANDed), any_q (one OR group), exact_q (one phrase), none_q,
    from_d / to_d (ISO days), per (one paper idn), per_lang (nl|fr|de). Wildcards are stripped, a second phrase
    or OR group, fuzzy, proximity, sort, place of publication and region are not applied."""
    uns = set()
    words = [_plain(t) for t in q.all]
    exact = ""
    phrases = [p for p in q.phrases] + [t for t in q.all if " " in t.strip()]
    words = [w for t, w in zip(q.all, words) if " " not in t.strip()]
    if phrases:
        exact = _plain(phrases[0])
        for extra in phrases[1:]:
            words += _plain(extra).split()
            uns.add("phrase")
    if any(re.search(r"[*?]", t) for t in q.all + [x for g in q.any for x in g] + list(q.exclude)):
        uns.add("wildcard")
    groups = [g for g in q.any if g]
    any_terms = []
    for i, g in enumerate(groups):
        if len(g) == 1:
            words.append(_plain(g[0]))
        elif not any_terms:
            any_terms = [_plain(t) for t in g]
        else:
            uns.add("group")
            words.append(_plain(g[0]))
    for terms, _ in q.near:
        words += [_plain(t) for t in terms]
        uns.add("near")
    if q.place and q.place.lower() not in " ".join(words + [exact]).lower():
        words.append(_plain(q.place))
    lo, hi = date_bounds(q)
    f = {"all_q": q.raw or " ".join(w for w in dict.fromkeys(words) if w), "any_q": " ".join(any_terms),
         "exact_q": exact, "none_q": " ".join(_plain(t) for t in q.exclude), "from_d": lo, "to_d": hi}
    if q.titles:
        t = q.titles[0].strip()
        if len(q.titles) == 1 and re.fullmatch(r"\d{5,}", t):
            f["per"] = t
        else:
            uns.add("title")
    if q.language:
        if q.language.lower() in LANGS:
            f["per_lang"] = q.language.lower()
        else:
            uns.add("language")
    for feat, v in (("fuzzy", q.fuzzy), ("pub_place", q.pub_place), ("region", q.region),
                    ("sort", q.sort not in ("", "relevance"))):
        if v:
            uns.add(feat)
    shown = " ".join(x for x in (f["all_q"], f'"{exact}"' if exact else "",
                                 f"({' OR '.join(any_terms)})" if any_terms else "",
                                 " ".join(f"NOT {w}" for w in f["none_q"].split())) if x)
    url = BASE + "/pressshow.php?adv=0&" + urllib.parse.urlencode(_form(**f))
    return {"query": shown.strip(), "params": {k: v for k, v in f.items() if v}, "unsupported": sorted(uns),
            "url": url}


def search(http, query, *, years=None, place=None, limit=20, q=None):
    if q is not None:
        form = _form(**compile_query(q)["params"])
        words, frm, to = form["all_q"], form["from_d"], form["to_d"]
        query = compile_query(q)["query"]
    else:
        words = re.sub(r'["*+:=?!]|\b(AND|OR)\b', " ", query)
        if place and place.lower() not in words.lower():
            words += f" {place}"
        words = re.sub(r"\s+", " ", words).strip()
        frm, to = (str(years[0] or "") if years else ""), (str(years[1] or "") if years else "")
        form = _form(all_q=words, from_d=frm, to_d=to)
    body = http.post_form(BASE + "/php/restAdvSearch.php", form)
    try:
        data = json.loads(body)
    except ValueError:
        return []
    if not isinstance(data, list) or not data:
        return []
    total = (data[0] or {}).get("total", "")
    search_url = BASE + "/pressshow.php?adv=0&" + urllib.parse.urlencode(form)
    hits = []
    for p in data[1:]:
        if not isinstance(p, dict) or "hits" not in p:
            continue
        shown = words or query
        hits.append(Hit(
            portal="belgicapress", query=query, kind="issue", title=f"{p.get('name', '?')} — {p['hits']} hits",
            date=f"{frm}-{to}".strip("-") if (frm or to) else "", url=p.get("link") or search_url,
            snippet=f"{p['hits']} pages match \"{shown}\" ({p.get('free', 0)} free to read online, "
                    f"{p.get('nonfree', 0)} at KBR only); open the search link, then pick this paper",
            holder="KBR (Royal Library of Belgium)", signature=p.get("sig", ""),
            extra={"idn": p.get("idn"), "hits": p["hits"], "free": p.get("free"), "search_url": search_url,
                   "total": total}))
    hits.sort(key=lambda h: -int(h.extra["hits"] or 0))
    return hits[:limit]
