"""BelgicaPress (KBR, Brussels) — 193 Belgian newspapers 1800-1989 (FR/NL/DE), OCR full-text search.

The site's own JS posts to php/restAdvSearch.php (found Dec 2026); plain HTTP, no key. The endpoint
returns hit COUNTS per newspaper title (not page snippets), so one Hit = one newspaper title with
"N hits (F free to read)" and a link to that paper's KBR record; page-level results and the OCR text
need the BelgicaPress viewer (open `extra.search_url` — same query, all papers). No fetch_text.
Query: words ANDed (all_q); quotes, OR and wildcards are stripped by the site, so give plain words.
`free` counts are pages that are public domain / viewable online; `nonfree` need an on-site KBR visit.
"""
import json
import re
import urllib.parse

from portal_common import Hit

BASE = "https://www.belgicapress.be"
PORTAL = {
    "id": "belgicapress", "name": "BelgicaPress (KBR)", "kinds": ["newspaper"],
    "regions": ["be", "nl", "fr"], "needs": "api", "key_env": None,
    "status": "checked Dec 2026: open POST endpoint, per-title hit counts only (no snippets/OCR)",
    "manual_url": BASE + "/pressshow.php?adv=0&all_q={q}&any_q=&exact_q=&none_q=&from_d=&to_d=&per_lang=&per=&lang=en&per_type=0&per_sel=0",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 3},
}


def search(http, query, *, years=None, place=None, limit=20):
    words = re.sub(r'["*+:=?!]|\b(AND|OR)\b', " ", query)
    if place and place.lower() not in words.lower():
        words += f" {place}"
    words = re.sub(r"\s+", " ", words).strip()
    frm, to = (str(years[0] or "") if years else ""), (str(years[1] or "") if years else "")
    form = {"all_q": words, "any_q": "", "exact_q": "", "none_q": "", "from_d": frm, "to_d": to,
            "per_lang": "", "per": "", "lang": "en", "per_type": "0", "per_sel": "0"}
    body = http.post_form(BASE + "/php/restAdvSearch.php", form)
    try:
        data = json.loads(body)
    except ValueError:
        return []
    if not isinstance(data, list) or not data:
        return []
    total = (data[0] or {}).get("total", "")
    search_url = (BASE + "/pressshow.php?adv=0&" + urllib.parse.urlencode(
        {"all_q": words, "any_q": "", "exact_q": "", "none_q": "", "from_d": frm, "to_d": to, "per_lang": "",
         "per": "", "lang": "en", "per_type": "0", "per_sel": "0"}))
    hits = []
    for p in data[1:]:
        if not isinstance(p, dict) or "hits" not in p:
            continue
        hits.append(Hit(
            portal="belgicapress", query=query, kind="issue", title=f"{p.get('name', '?')} — {p['hits']} hits",
            date=f"{frm}-{to}".strip("-") if (frm or to) else "", url=p.get("link") or search_url,
            snippet=f"{p['hits']} pages match \"{words}\" ({p.get('free', 0)} free to read online, "
                    f"{p.get('nonfree', 0)} at KBR only); open the search link, then pick this paper",
            holder="KBR (Royal Library of Belgium)", signature=p.get("sig", ""),
            extra={"idn": p.get("idn"), "hits": p["hits"], "free": p.get("free"), "search_url": search_url,
                   "total": total}))
    hits.sort(key=lambda h: -int(h.extra["hits"] or 0))
    return hits[:limit]
