"""USHMM Collections (United States Holocaust Memorial Museum) — photographs, plain HTML.

GET https://collections.ushmm.org/search/?q=...&per_page=50 returns server-rendered Blacklight HTML
(checked Dec 2026, no key). Records mix photographs, documents, oral histories and archival collections;
the adapter keeps records whose type is Photograph (plus collections described as photographs) and
filters `years` on the record date. Facet URLs (?f[...]=) are answered with HTTP 418 by the site's
firewall, even in a browser: that is a wall, so we do not use facets and raise WallError if even the
plain query is refused. Many images are rights-restricted: link and credit only.
"""
import html as _html
import re

from portal_common import FetchError, Hit, WallError

BASE = "https://collections.ushmm.org"
PORTAL = {
    "id": "ushmm", "name": "USHMM Collections (Holocaust-era photographs)", "kinds": ["photo"],
    "regions": ["pl", "eu", "world"], "needs": "api", "robots": "closed", "key_env": None,
    "about": "Holocaust museum photos, rights often restricted",
    "status": "robots.txt closes the site (checked Dec 2026): manual unless --robots ignore. checked Dec 2026: plain HTML search works ~1-2 s; facet URLs get HTTP 418 (not used)",
    "manual_url": "https://collections.ushmm.org/search/?q={q}",
    "syntax": {"or": None, "wildcard": None, "phrase": True, "max_terms": 4},
}


def _txt(s):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _in_years(date, years):
    if not years or not (years[0] or years[1]):
        return True
    ys = [int(x) for x in re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", date or "")]
    return not ys or (min(ys) <= (years[1] or 9999) and max(ys) >= (years[0] or 0))


def parse(page, query):
    hits = []
    for blk in page.split('<div class="document ')[1:]:
        a = re.search(r'<h5[^>]*>.*?<a[^>]*href="(/search/catalog/[^"]+)"[^>]*>(.*?)</a>', blk, re.S)
        if not a:
            continue
        ident = _txt((re.search(r'record-identifiers">(.*?)</div>', blk, re.S) or [None, ""])[1])
        rtype = ident.split("|")[0].strip()
        date = _txt((re.search(r'<dd class="blacklight-display_date">(.*?)</dd>', blk, re.S) or [None, ""])[1])
        alt = _txt((re.search(r'<dd class="blacklight-title_alternate">(.*?)</dd>', blk, re.S) or [None, ""])[1])
        snip = _txt((re.search(r'search-highlight-snippet">(.*?)</div>', blk, re.S) or [None, ""])[1])
        coll = _txt((re.search(r'<dd class="blacklight-special_collection">(.*?)</dd>', blk, re.S) or [None, ""])[1])
        img = re.search(r'<img[^>]+src="([^"]+)"', blk)
        acc = re.search(r"Accession Number:\s*([^|]+)", ident)
        hits.append(Hit(
            portal="ushmm", query=query, title=_txt(a.group(2)) + (f" [{alt}]" if alt else ""),
            url=BASE + a.group(1), date=re.sub(r"^inclusive:\s*", "", date),
            kind="photo" if "photo" in rtype.lower() else "other", snippet=snip or ident,
            image_url=img.group(1) if img else "", holder=coll or "USHMM",
            signature=(acc.group(1).strip() if acc else ""), rights="see record (often restricted)",
            extra={"record_type": rtype}))
    return hits


def search(http, query, *, years=None, place=None, limit=20):
    try:
        page = http.get_text(f"{BASE}/search/", params={"q": query, "per_page": 50})
    except FetchError as e:
        if e.status in (403, 418):
            raise WallError(f"{BASE}/search/?q={query}", f"refused (HTTP {e.status})")
        raise
    hits = [h for h in parse(page, query) if _in_years(h.date, years)]
    photos = [h for h in hits if h.kind == "photo"]
    return (photos or hits)[:limit]
