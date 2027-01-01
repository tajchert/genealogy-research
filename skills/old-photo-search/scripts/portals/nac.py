"""Szukaj w Archiwach (szukajwarchiwach.gov.pl; NAC photos, State Archives scans) — browser adapter.

The site is a server-rendered Liferay portal behind Imperva Incapsula. A plain HTTP client gets the
Incapsula JavaScript page (a wall: we stop). A normal headless Chromium load runs the site's own script
and passes without any tricks (checked Dec 2026); if a challenge/CAPTCHA does appear, Http.browser raises
WallError and the portal is handed to the user as a link. We never solve or evade a challenge.
Flow: open the home page, type the keywords, tick "tylko zdjęcia i skany" (only photos and scans), press
Enter, parse the first page of results (20 rows: title, years, signature, archive, thumbnail, scan count).
audiovis.nac.gov.pl (NAC photo archive) redirects into this same portal. `years` filters client-side on
the "rok/lata" field. Slow: ~10-25 s per search including browser start.
"""
import html as _html
import re
import time

from portal_common import FetchError, Hit, WallError, classify_kind

HOME = "https://www.szukajwarchiwach.gov.pl/"
PORTAL = {
    "id": "nac", "name": "Szukaj w Archiwach / NAC (photos and scans)", "kinds": ["photo"],
    "regions": ["pl"], "needs": "browser", "key_env": None,
    "about": "NAC photos in Szukaj w Archiwach",
    "status": "checked Dec 2026: needs headless browser (curl gets an Incapsula page); no challenge on a normal load; links carrying the search words were unreliable, so type them on the page",
    "manual_url": "https://www.szukajwarchiwach.gov.pl/wyszukiwarka",
    "syntax": {"or": None, "wildcard": None, "phrase": False, "max_terms": 4},
}


def _drive(query):
    def on_page(page):
        box = page.query_selector("input[name$='_keywords']")
        if box is None:
            return {"error": "search form not found"}
        box.fill(query)
        page.eval_on_selector("input[name$='_images']", "e => { e.checked = true }")
        with page.expect_navigation(wait_until="networkidle", timeout=90_000):
            box.press("Enter")
        return {"url": page.url}
    return on_page


def _txt(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def parse_results(page_html, query):
    """Parse the Liferay result list -> (hits, total)."""
    m = re.search(r"z\s+([\d&nbsp; \xa0\s;]+?)\s+wpis", _html.unescape(page_html))
    total = int(re.sub(r"\D", "", m.group(1))) if m and re.sub(r"\D", "", m.group(1)) else None
    hits = []
    for blk in page_html.split('<div class="row search-result">')[1:]:
        a = re.search(r'<p class="h4 search-title">\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        if not a:
            continue
        href = a.group(1)
        fields = {}
        body = re.sub(r'<div class="button-holder show-hide">.*?</div>', "", blk, flags=re.S)
        for dt, dd in re.findall(r"<dt>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", body, re.S):
            fields[_txt(dt).rstrip(":")] = _txt(dd)
        img = re.search(r'<img[^>]*src="([^"]+)"', blk)
        scans = re.search(r"Liczba skan[^<]*<strong>(\d+)", blk)
        unit = "/jednostka/" in href
        title = _txt(a.group(2))
        # archival units are also land records, minutes, maps ...: only units that read as photos are "photo"
        kind = classify_kind(f"{title} {fields.get('opis', '')}", default="photo") if unit else "other"
        hits.append(Hit(
            portal="nac", query=query, title=title, url=_html.unescape(HOME.rstrip("/") + href)
            if href.startswith("/") else _html.unescape(href),
            date=fields.get("rok/lata", ""), kind=kind,
            snippet=(fields.get("opis") or "")[:300], image_url=img.group(1) if img else "",
            holder=fields.get("archiwum", ""), signature=fields.get("sygnatura", ""),
            extra={"scans": int(scans.group(1)) if scans else 0, "level": "unit" if unit else "fonds",
                   "total": total}))
    return hits, total


def _in_years(date, years):
    if not years or not (years[0] or years[1]):
        return True
    ys = [int(x) for x in re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", date or "")]
    if not ys:
        return True
    lo, hi = min(ys), max(ys)
    return lo <= (years[1] or 9999) and hi >= (years[0] or 0)


def search(http, query, *, years=None, place=None, limit=20):
    res, last = None, None
    for attempt in range(3):
        try:
            res = http.browser(f"{HOME}#q={query}", wait="networkidle", timeout=120_000, on_page=_drive(query))
            break
        except WallError:
            raise
        except Exception as e:
            if type(e).__name__ == "BrowserUnavailable":
                raise
            last = e
            if getattr(http, "offline", False) or attempt == 2:
                break
            time.sleep(http.backoff[min(attempt, len(http.backoff) - 1)])
    if res is None:
        raise FetchError(HOME, f"browser search failed ({type(last).__name__}: {last})", slow=True, tries=3)
    if isinstance(res.extra, dict) and res.extra.get("error"):
        raise FetchError(HOME, f"{res.extra['error']} (challenge page or layout change)")
    hits, _total = parse_results(res.html, query)
    return [h for h in hits if _in_years(h.date, years)][:limit]
