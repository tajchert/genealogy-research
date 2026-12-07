"""periodika.lv (National Library of Latvia): Latvian, German (Riga), Russian and Polish-language periodicals.

The site is a GWT app whose backend speaks GWT-RPC (serialisation-policy hashes, not a usable JSON API), so
this adapter renders the search page in headless Chromium (needs Playwright) and reads the result list:
  https://periodika.lv/#searchResults:%23<query>
One hit = one article with an OCR context line (the matched words are <em>). The viewer opens through
viewerOpener?id=... (the user's browser). Results are relevance-ordered, first page (20) only.
Years are filtered client-side from the date shown (YYYY.MM.DD). Checked Dec 2026: results render ~5-10 s.
"""
import html as _html
import re
import urllib.parse

from portal_common import Hit, clean_html

PORTAL = {
    "id": "periodika", "name": "periodika.lv (Latvia)", "kinds": ["newspaper"],
    "regions": ["lv", "ee", "ru", "pl"], "needs": "browser", "key_env": None,
    "status": "checked Dec 2026: GWT-RPC backend, so rendered with Playwright; 5-10 s per search, no wall seen",
    "manual_url": "https://periodika.lv/#searchResults:%23{q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 3},
}
BASE = "https://periodika.lv/"
_ITEM = re.compile(r'<div class="searchResults">(.*?)(?=<div class="searchResults">|<div class="paginator|\Z)', re.S)


def _wait_results(page):
    try:
        page.wait_for_selector("div.searchResults, .paginator_hits_total", timeout=90_000)
        page.wait_for_timeout(1500)
    except Exception:
        pass
    return True


def parse(html, query, years=None, limit=20):
    total = re.search(r'paginator_hits_total">\s*([\d\s]+)\s*rezult', html)
    out = []
    for blk in _ITEM.findall(html):
        m = re.search(r'href="(viewerOpener\?id=(\d+)[^"]*)"', blk)
        t = re.search(r'class="searchResultsLink"[^>]*>\s*<b>(.*?)</b>', blk, re.S)
        if not m:
            continue
        meta = re.search(r'<span class="searchResultsText">\s*<b>([\d.]+)</b>\s*<b>(.*?)</b>(?:<br>)?(.*?)</span>', blk, re.S)
        date, paper, ctx = (meta.group(1), clean_html(meta.group(2)), clean_html(meta.group(3))) if meta else ("", "", "")
        y = int(date[:4]) if re.match(r"\d{4}", date) else None
        if years and y and ((years[0] and y < years[0]) or (years[1] and y > years[1])):
            continue
        out.append(Hit(
            portal="periodika", query=query, title=f"{paper}: {clean_html(t.group(1))}" if t else paper,
            url=BASE + _html.unescape(m.group(1)), date=date, kind="article", snippet=ctx,
            image_url=f"{BASE}resource?set=THUMB&id=l_{m.group(2)}", holder="LNB periodika.lv", signature=m.group(2),
            extra={"id": m.group(2), "total": int(re.sub(r"\s", "", total.group(1))) if total else None}))
        if len(out) >= limit:
            break
    return out


def search(http, query, *, years=None, place=None, limit=20):
    q = f"{query} {place}" if place and place.lower() not in query.lower() else query
    url = BASE + "#searchResults:" + urllib.parse.quote("#" + q, safe="")
    res = http.browser(url, wait="networkidle", timeout=120_000, on_page=_wait_results)
    return parse(res.html, q, years, limit)


def fetch_text(http, hit):
    """The hit's OCR context line (the full article text is only inside the GWT viewer)."""
    return hit.snippet
