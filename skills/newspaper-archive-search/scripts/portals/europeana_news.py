"""Europeana Newspapers — full-text (OCR) search across ~25 national libraries' newspaper collections.

Not the same as the generic `europeana` metadata adapter. Full text lives on a separate host
(newspapers.eanadev.org, same API shape as api.europeana.eu, profile=hits returns OCR selectors with
prefix / exact / suffix context). Demo key `api2demo` works (rate-limited); set EUROPEANA_API_KEY to use
your own free key. One hit = one issue (or page) with the matched OCR context; the hit's `url` is the
holder's viewer (ANNO, Delpher, digar, periodika.lv, ...). fetch_text() returns the OCR contexts of all
selectors the index returned for that issue (not the full page) — follow the link for the scan.
Checked Dec 2026. Query syntax: words ANDed, "phrases"; no useful wildcard or OR.
"""
import os
import re

from portal_common import Hit

API = "https://newspapers.eanadev.org/api/v2/search.json"
PORTAL = {
    "id": "europeana_news", "name": "Europeana Newspapers (full text)", "kinds": ["newspaper"],
    "regions": ["eu", "at", "de", "lv", "ee", "fi", "pl", "cz", "nl", "fr"], "needs": "api",
    "key_env": "EUROPEANA_API_KEY",
    "status": "checked Dec 2026: open API with demo key api2demo; OCR hit contexts via profile=hits",
    "manual_url": "https://www.europeana.eu/en/search?query={q}&qf=collection%3Anewspaper&api=fulltext",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}


def _contexts(sel_list):
    out = []
    for s in sel_list or []:
        pre, ex, suf = s.get("prefix", ""), s.get("exact", ""), s.get("suffix", "")
        out.append(re.sub(r"\s+", " ", f"{pre}**{ex}**{suf}").strip())
    return out


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    filt = bool(years and (years[0] or years[1]))
    # no date field on this host (YEAR/when filters match nothing): over-fetch, filter on the date in the title
    params = [("wskey", os.environ.get("EUROPEANA_API_KEY") or "api2demo"), ("query", q),
              ("rows", 100 if filt else max(1, min(limit, 100))), ("profile", "hits")]
    data = http.get_json(API, params=params)
    by_id = {h.get("scope"): _contexts(h.get("selectors")) for h in data.get("hits") or []}
    hits = []
    for it in data.get("items") or []:
        if len(hits) >= limit:
            break
        title = (it.get("title") or ["(untitled)"])[0]
        ctx = by_id.get(it.get("id"), [])
        date = ""
        m = re.search(r"(\d{4}-\d{2}-\d{2})", title)
        if m:
            date = m.group(1)
        if filt and date and not ((years[0] or 0) <= int(date[:4]) <= (years[1] or 9999)):
            continue
        shown = (it.get("edmIsShownAt") or [""])[0] or (it.get("guid") or "")
        hits.append(Hit(
            portal="europeana_news", query=query, kind="issue", title=title, date=date, url=shown,
            snippet=" … ".join(ctx[:3]), image_url=(it.get("edmPreview") or [""])[0],
            holder=", ".join(it.get("dataProvider") or []), rights=", ".join(it.get("rights") or []),
            extra={"europeana_id": it.get("id"), "europeana_url": (it.get("guid") or "").split("?")[0],
                   "contexts": ctx, "country": it.get("country"), "total": data.get("totalResults")}))
    return hits


def fetch_text(http, hit):
    """OCR contexts returned by the full-text index for this issue (no extra request)."""
    return "\n\n".join(hit.extra.get("contexts") or [])
