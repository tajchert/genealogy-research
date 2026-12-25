# Automation: Poland, Central and Eastern Europe

Contents: portals table, per-portal notes, walls, manual-only portals.

Adapters in `scripts/portals/`, run by `newspaper_search.py` (`--portals id,id`; `--list` shows each portal's
`needs`). Every site status below was checked Dec 2026. Hits carry a link; `fetch_text` (where present) returns
the OCR of the hit page and is used by `--fetch-text N`. Years are filtered client-side unless noted.
Politeness: 1 s between requests per host, retries 10/30/60 s, responses cached 7 days.

## Table

<!-- table:portals -->
Checked Dec 2026. `text`: `--fetch-text` works.

| id | needs | what works | text |
|---|---|---|---|
| `polona` | api | open JSON API (metadata + full-text OCR search, page text), ~1 s per call | yes |
| `dlibra_fulltext` | api | periodicals of 10 Polish libraries; JBC/ŚBC/PBC/KPBC GraphQL open, 0.2-3 s (ŚBC slow at times); DBC/WBC/Podkarpacka HTML; WBC and DBC show a 'verifying browser' wall now and then; UMCS certificate expired; Mazowiecka closes robots.txt; MBC Małopolska is not dLibra-accessible (manual) | yes |
| `anno` | api | Austrian and Galician press 1700-1950, loss lists; open REST/JSON search + OCR snippets, 0.1-1 s; reader pages behind Turnstile | yes |
| `kramerius` | api | Czech periodicals, public pages; open Solr JSON API, OCR highlights, 0.5-3 s; page OCR via streams/TEXT_OCR | yes |
| `epaveldas` | api | Lithuanian issues, books, archive files; open JSON API (full-text flag), 0.1-15 s, no OCR snippet; ekultura.lt successor blocks scripts | - |
| `periodika` | browser | press of Latvia, articles; GWT-RPC backend, so rendered with Playwright; 5-10 s per search, no wall seen | yes |
| `libraria` | api | Polish, Yiddish, Ukrainian papers; server-rendered HTML search, ~1-3 s, OCR context per article | - |
| `digar` | manual | press of Estonia from 1675; Cloudflare challenge for scripts and headless browsers | - |
| `jpress` | manual | Jewish press in Polish, Yiddish, Hebrew, German; Cloudflare block for scripts | - |
<!-- /table -->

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
