# Automation status per portal

Contents: table, how to run, walls, adding a portal.

`scripts/photo_search.py` runs every adapter in `scripts/portals/` that allows automation. Everything else is
a one-click link for the user. All statuses below: **checked Dec 2026**.

| id | needs | what works | observed speed | quirks | manual URL | checked |
|---|---|---|---|---|---|---|
| polona | api | JSON search, metadata, OCR text | ~1 s | huge; first hits are often prints | https://polona.pl/search/?query={q} | Dec 2026 |
| europeana | api (demo key) | record API, `TYPE:IMAGE`, year filter, rights label | ~1 s | `api2demo` key is shared and rate-limited; set `EUROPEANA_API_KEY` for heavy use | https://www.europeana.eu/en/search?query={q}&qf=TYPE:IMAGE | Dec 2026 |
| commons | api | Wikidata place to Commons category, then category and text search | ~1 s per call, 3-4 calls | years filtered client-side from file names and descriptions; many Bundesarchiv files | https://commons.wikimedia.org/w/index.php?search={q} | Dec 2026 |
| fbc_dlibra | api | open Solr (`/index/select`): regional digital libraries, photos and postcards | <1 s | the FBC web UI sits behind a proof-of-work page (a wall); Polona records excluded as duplicates | https://fbc.pionier.net.pl/search#/results?q={q} | Dec 2026 |
| nac | browser | szukajwarchiwach (NAC) scans search, Playwright headless | ~3 s page, ~10-20 s per query | curl gets an Incapsula page, a real browser passes without tricks; slow, retried 3 times; years filtered client-side | https://www.szukajwarchiwach.gov.pl/ | Dec 2026 |
| fotopolska | api | POST `nowa/search.php`: places, streets, buildings with thumbnails | ~1 s | no date filter; hits are pages of a place, not single photos; Polish names | https://fotopolska.eu/nowa/search.php | Dec 2026 |
| deutsche_fotothek | manual unless `--robots ignore` | nothing (robots.txt closes the site to automated clients) | n/a | free-text gallery page 25 per page; no date filter; German terms | https://www.deutschefotothek.de/gallery/freitext/{q} | Dec 2026 |
| bundesarchiv_bild | api | HTML search with JSON in `data-image-info`, `yearfrom`/`yearto` | ~2 s | 24 per page; 1939-45 Wehrmacht and Weimar material; German queries; result link is a signature search | https://bild.bundesarchiv.de/dba/de/search/?query={q} | Dec 2026 |
| ushmm | manual unless `--robots ignore` | nothing (robots.txt closes the search pages; only /search/catalog/ records are open) | n/a | facet URLs get HTTP 418; rights often restricted | https://collections.ushmm.org/search/?q={q} | Dec 2026 |
| onb | manual | nothing | n/a | PictureMaxx JS session app, no stable URL, no API | https://onb.wg.picturemaxx.com/ | Dec 2026 |

Not automated here (hand the user the link, see `sources-by-region.md`): WBC and the FBC UI (proof-of-work
page), Ukrainian and Belarusian archives (login or CAPTCHA), Yad Vashem and Geni-style sites (terms),
Google Images and Pinterest (terms, no value for provenance).

## Running

```bash
python3 scripts/photo_search.py --place "Siedlce" --years 1900-1939
python3 scripts/photo_search.py --place "Siedlce" --portals europeana,commons,fbc_dlibra --md hits.md
python3 scripts/photo_search.py --list                 # ids, needs, status
python3 scripts/photo_search.py --place Siedlce --offline tests/fixtures   # replay, no network
```

- `needs: browser` portals are skipped unless Playwright is installed (`pip install playwright` then
  `python -m playwright install chromium`). Install it in a virtualenv outside the repo.
- A portal that returns a wall prints `WALL -> open <url>`: give that link to the user and move on.
- A slow portal prints `error after 4 tries (slow)`: retry later or use its manual link.
- Pace is at least 1 s per host, with 3 retries and backoff, and answers are cached; do not lower this.

## Walls (never bypass)

- Incapsula, Cloudflare, "Verifying Browser", "High Load", HTTP 403/418, CAPTCHAs and logins all raise
  `WallError`. No stealth plugins, spoofed user agents, CAPTCHA solving or proxies.
- Anything a wall hides is reported as "needs the user" with the manual URL from the table.

## Adding or changing an adapter

- One file in `scripts/portals/<id>.py` with a `PORTAL` dict and `search(http, query, *, years, place, limit)`.
- Record a fixture: `photo_search.py --place X --portals <id> --record tests/fixtures`, then write
  `tests/test_<id>.py` against it with the same arguments.
- Adapters shared with `newspaper-archive-search` (europeana, commons, fbc_dlibra, polona) must stay
  byte-identical in both skills; run `scripts/check-shared.sh` after editing one.
- Update this table and the "checked" date whenever a portal is re-tested.
