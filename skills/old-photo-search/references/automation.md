# Automation status per portal

Contents: table, how to run, walls, adding a portal.

`scripts/photo_search.py` runs every adapter in `scripts/portals/` that allows automation. Everything else is
a one-click link for the user.

<!-- table:portals -->
Checked Dec 2026.

| id | needs | what works | manual URL |
|---|---|---|---|
| `polona` | api | open JSON API (metadata + full-text OCR search, page text), ~1 s per call | `https://polona.pl/objects?searchLike={q}&copyright=false` |
| `europeana` | api | images of European collections with rights label; open JSON API, demo key api2demo works (EUROPEANA_API_KEY optional), ~1 s | `https://www.europeana.eu/en/search?query={q}&qf=TYPE%3AIMAGE` |
| `commons` | api | place category, then text search; many Bundesarchiv files; open MediaWiki API, ~1 s per call, no key | `https://commons.wikimedia.org/w/index.php?search={q}&ns6=1` |
| `fbc_dlibra` | api | photos and postcards of regional digital libraries; open Solr JSON at /index/select, <1 s; the FBC UI itself shows a PoW wall | `https://fbc.pionier.net.pl/search#/results?q={q}` |
| `nac` | browser | NAC photos in Szukaj w Archiwach; needs headless browser (curl gets an Incapsula page); no challenge on a normal load; links carrying the search words were unreliable, so type them on the page | `https://www.szukajwarchiwach.gov.pl/wyszukiwarka` |
| `fotopolska` | api | places, streets, buildings; a hit is the page of a place, not one photo; POST /nowa/search.php returns HTML, no wall, ~1 s; no date filter | `https://fotopolska.eu/Wyszukiwarka?slowo={q}&co=all` |
| `deutsche_fotothek` | manual unless `--robots ignore` | Saxon photo library; robots.txt closes the site to scripts; if ignored: server-rendered HTML, no wall, ~2 s; German terms | `https://www.deutschefotothek.de/gallery/freitext/{q}` |
| `bundesarchiv_bild` | api | Weimar and 1939-45 Wehrmacht material; plain HTML with embedded JSON, no wall, ~2 s; German-language queries work best | `https://bild.bundesarchiv.de/dba/de/search/?query={q}` |
| `ushmm` | manual unless `--robots ignore` | Holocaust museum photos, rights often restricted; robots.txt closes the site to scripts; if ignored: plain HTML search works ~1-2 s; facet URLs get HTTP 418 (not used) | `https://collections.ushmm.org/search/?q={q}` |
| `onb` | manual | Austrian National Library pictures; JS/session app, no stable URL or API | `https://onb.wg.picturemaxx.com/` |
<!-- /table -->

- Years are filtered on our side for `commons` (file names, descriptions) and `nac`; `fotopolska` and
  `deutsche_fotothek` have no date filter. `nac` takes 10-20 s per query.
- `api2demo` is shared and rate-limited; set `EUROPEANA_API_KEY` for heavy use.
- `fbc_dlibra` leaves out Polona records (duplicates). `bundesarchiv_bild` links to a signature search.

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
- `polona.py` is shared with the other two side skills and must stay byte-identical; the repo's
  `scripts/check-shared.sh` checks it.
- After a re-test change `status` (with its "checked" date) in the `PORTAL` dict; in the repo, `scripts/gen-tables.py`
  rewrites the table above from it.
