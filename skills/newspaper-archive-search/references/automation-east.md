# Automation: Poland, Central and Eastern Europe

Contents: portals table, per-portal notes, walls, manual-only portals.

Adapters in `scripts/portals/`, run by `newspaper_search.py` (`--portals id,id`; `--list` shows each portal's
`needs`). Every site status below was checked Dec 2026. Hits carry a link; `fetch_text` (where present) returns
the OCR of the hit page and is used by `--fetch-text N`. Years are filtered client-side unless noted.
Politeness: 1 s between requests per host, retries 10/30/60 s, responses cached 7 days.

## Table

| id | needs | what works | speed | manual URL (the user opens it) |
|---|---|---|---|---|
| `dlibra_fulltext` | api | full-text search over periodicals in 10 dLibra libraries at once; OCR context from dLibra 7 | 1-5 s per library, dead ones wait out the 75 s grace | `https://jbc.bj.uj.edu.pl/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0` |
| `anno` | api | ÖNB ANNO full text 1700-1950 (Galicia in Austrian papers), snippets with page number; `fetch_text` = snippets of top 5 hits | 1-3 s | `https://anno.onb.ac.at/anno-suche#searchMode=simple&query={q}` |
| `kramerius` | api | Czech Digital Library, public periodical pages, OCR highlights; `fetch_text` = full page OCR | 0.5-3 s | `https://ndk.cz/search?q={q}&availability=public` |
| `epaveldas` | api | Lithuanian ePaveldas full-text flag; issues, books and archive files; no OCR context | 0.1-15 s (first call slow) | `https://www.epaveldas.lt/search?query={q}` |
| `periodika` | browser | periodika.lv (Latvia) article hits with OCR line; needs Playwright | 5-10 s | `https://periodika.lv/#searchResults:%23{q}` |
| `libraria` | api | libraria.ua Lviv Polish/Yiddish/Ukrainian papers, article hits with OCR context | 1-3 s | `https://libraria.ua/search/?Search={q}` |
| `digar` | manual | none (Cloudflare challenge) | - | `https://dea.digar.ee/?q={q}` |
| `jpress` | manual | none (Cloudflare block) | - | `https://www.nli.org.il/en/newspapers/jpress?query={q}` |

Polona (national library, Poland) is in `portals/polona.py`, written in the foundation wave.

## dlibra_fulltext

- Libraries: JBC, ŚBC, PBC (Gdańsk), UMCS Lublin, bibliotekacyfrowa.eu, Kujawsko-Pomorska (dLibra 7 GraphQL
  at `/graphql`); Mazowiecka, Dolnośląska, Podkarpacka, WBC at `www.wbc.poznan.pl` (dLibra 6 HTML result pages).
- Each library runs in its own thread. After the first answer the rest get 75 s; libraries still retrying are
  listed on stderr as skipped. A year is taken from the date field, or from the title when the date is empty.
- Both generations search the scanned text and are filtered to periodicals (GraphQL only, `Type:czasopismo`).
  GraphQL libraries return `contentHighlight` (OCR context); HTML result pages give titles and dates, no snippet.
  `fetch_text` returns the OCR context of the hit.
- Years: the GraphQL libraries, DBC and WBC filter on the server (`qf` `Date_range:19000101~19391231`, WBC
  `CreationPublicationDate_range`). The filter drops objects without a date field, so a second, undated query is
  filtered here. Mazowiecka and Podkarpacka are filtered here only (over-fetch x2).
- Walls and failures seen: WBC and DBC now and then show "High Load - Verifying Browser" (skipped, not bypassed);
  `mbc.cyfrowemazowsze.pl` closes its robots.txt (skipped unless `--robots ignore`); UMCS Lublin has an expired
  certificate (skipped, verification stays on); ŚBC is slow at times.
- Query syntax: words ANDed, `"phrase"`, `*` wildcard, `AND OR NOT ( )`, `"a b"~5`, `Kowalski~1`.
- For books, other document types and many more libraries use the `digital-library-search` skill.

## anno

- REST behind the ANNO search page: `/anno-suche/rest/search/simple` (or `/complex` when years are given),
  then `/snippet` for the first 5 hits (page number, OCR context, link to the page).
- Reader pages (`anno.onb.ac.at/cgi-content/anno`) sit behind a Cloudflare Turnstile for scripts: the adapter
  links `data.onb.ac.at/ANNO/...` instead, which opens in the user's browser. OCR of whole pages is not fetched.
- Gothic type (Fraktur) OCR is noisy; search spelling variants.

## kramerius

- Kramerius 5 Solr API (`kramerius5.nkp.cz`): `text_ocr` query with `dostupnost:public` and periodical models.
  Other Kramerius instances (MZK, regional libraries) answer 301/403 to scripts: use the manual link.
- Habsburg-era Czech papers print Galician and Polish news; OCR is Czech/German, so match on place names.

## epaveldas

- Open JSON endpoint behind the SPA (found by logging XHR): `POST /vepis-api/internal/find` with
  `full: true, includeFullText: true`. Results are objects (issue, book, archive file) without OCR context:
  open the link and read the page. Records for Polish localities are mostly archive files (LCVA) and Lithuanian
  interwar papers.
- The portal announced a move to `ekultura.lt`, which answers 403 to scripts: browser only.

## periodika

- GWT app (GWT-RPC, not usable as an API). The adapter renders the search page with Playwright and reads the
  result list. `needs: "browser"`: skipped when Playwright is missing. First page (20 hits) only.
- Newspapers: Latvian, German (Riga), Russian; Polish railway tariffs and gazettes match place names often.

## libraria

- Server-rendered HTML (`/search/?Search=...`), one block per article with issue number, date, page and OCR
  context. Cloudflare's passive check did not challenge plain requests. Article pages load images, no text
  endpoint, so no `fetch_text` (the snippet is the context). Ten hits per page, first page only.

## Walls and manual portals

- DIGAR (`dea.digar.ee`): Cloudflare "Just a moment..." for curl and headless Chromium. `search` raises
  `WallError` with the search link; the runner reports it as manual.
- JPress: Cloudflare "Attention Required". Same treatment.
- Rule: we never solve, bypass or spoof a challenge. Give the user the link and note it in the log.
