# Automated search — Western and diaspora portals

All checked Dec 2026 from one machine (Poland, plain Python `urllib`, polite 1 s pacing). Run with
`scripts/newspaper_search.py --name "Jan Kowalski" --years 1900-1939 --portals <id,id> --fetch-text 3`.
`--fetch-text N` saves the OCR of the top N hits to `texts/<portal>_<n>.txt` and prints the context.
Portal ids: `chronam europeana_news ddb_zeitungsportal gallica delpher (manual) trove paperspast belgicapress internet_archive`.

Contents: status table, per-portal notes, walls, what to do when a portal is walled.

## Status table

| id | needs | what works | observed speed | fetch_text | manual URL |
|---|---|---|---|---|---|
| delpher | manual unless `--robots ignore` | nothing: robots.txt closes `jsru.kb.nl` and `resolver.kb.nl` to automated clients (checked Dec 2026); Dutch press still reachable via `europeana_news` | n/a | no | delpher.nl/nl/kranten/results?query=… |
| ddb_zeitungsportal | api (key optional) | German-language press, page-level OCR hits with highlights | ~0.2 s | yes, full page OCR | deutsche-digitale-bibliothek.de/search/newspaper?query=… |
| europeana_news | api (demo key) | OCR hits across ~25 national libraries (ANNO, Delpher, Latvia, Estonia, Finland …), issue level | ~1-2 s | contexts only | europeana.eu/en/search?query=…&qf=collection:newspaper&api=fulltext |
| internet_archive | api | OCR page hits in the `newspapers` collection (Polish-American, Odsiecz, Chicago Tribune …) | ~1-3 s | yes, text around the match | archive.org/search?query=…&sin=TXT |
| belgicapress | api | Belgian press 1800-1989; counts per newspaper title only | ~0.5 s | no | belgicapress.be/pressshow.php?adv=0&all_q=… |
| trove | key `TROVE_API_KEY` | AU newspaper articles 1803-1995 (parser untested live) | n/a | yes (articletext) | trove.nla.gov.au/search/category/newspapers?keyword=… |
| chronam | api, but WALLED | US press 1770-1963 (loc.gov JSON; parser untested live) | n/a | yes (ocr.txt) | loc.gov/collections/chronicling-america/?q=… |
| gallica | api, but WALLED | FR press, SRU issue search + `texteBrut` OCR (parser untested live) | n/a | yes (texteBrut) | gallica.bnf.fr/services/engine/search/sru?… |
| paperspast | manual | NZ press 1839-1950 — Incapsula challenge | n/a | no | paperspast.natlib.govt.nz/newspapers?query=… |

## Per-portal notes

**delpher** — manual unless `--robots ignore` since Dec 2026: robots.txt closes `jsru.kb.nl` and `resolver.kb.nl`, the hosts the old adapter
used, so the runner prints the delpher.nl link instead. The user searches there (Delpher articles are single OCR'd
articles, so a name in a list or advert is found as its own article). The CQL that `--explain` prints
(`dc.date>=1900 AND dc.date<=1939`, year granularity; `dc.date within` silently returns 0) is the syntax reference.
`europeana_news` also indexes part of the Dutch press.

**ddb_zeitungsportal** — the website is behind an Anubis "not a bot" proof-of-work page and is never touched.
The Solr index (`api.deutsche-digitale-bibliothek.de/search/index/newspaper-issues/select`, field
`plainpagefulltext`, `hl=true`) answers without a key; if `DDB_API_KEY` is set it is sent as OAuth consumer key.
Solr syntax works (`OR`, `"phrases"`, `Kowalsk*`). Fraktur OCR is noisy: try `Kowalsky`, `Kowalskl`, `Kowalsfi`.
Item link `…/newspaper/item/<issueId>?issuepage=<n>`.

**europeana_news** — NOT the generic `europeana` metadata adapter. Full text is served by
`newspapers.eanadev.org/api/v2/search.json` with `profile=hits` (selectors prefix/exact/suffix). Demo key
`api2demo` works; `EUROPEANA_API_KEY` overrides it. The host has no usable date field (`qf=YEAR:` matches
nothing), so with `--years` the adapter over-fetches 100 and filters on the date in the title.
Phrases are not enforced (a hit may match only `jan`); read the snippet. `fetch_text` returns the OCR contexts the
index gave for that issue; the scan itself is at the holder's viewer (hit link).

**internet_archive** — `archive.org/services/search/beta/page_production/` with `service_backend=fts`,
`page_target=newspapers` (found Dec 2026; the same call the "Search full text" box makes). One hit = one page,
`{{{match}}}` highlights converted to `**match**`. `year:[a TO b]` works inside the query. `fetch_text` downloads
`<file_basename>_djvu.txt` (can be several MB, cached) and returns windows around the matched phrase; the
leaf number in the link (`/page/n<k>`) is the index's `page_num` and may be off by one or two — use the
printed OCR context rather than the leaf.

**belgicapress** — the site's JS posts a form to `php/restAdvSearch.php`; the reply is a JSON list of papers with
`hits`, `free`, `nonfree` counts. No snippets or OCR through this endpoint, so one Hit = one newspaper title;
`extra.search_url` re-opens the same query in the viewer. Quotes, OR and `*` are stripped by the site: plain
words only. "free" pages can be read online, "nonfree" only on KBR premises.

**trove** — free key from trove.nla.gov.au (API v3, header `X-API-KEY`); without it the run prints
`skipped (needs key TROVE_API_KEY)` plus the manual URL. Response parsing is from the v3 documentation and tested
only on a hand-written response; confirm with one live run once you have a key.

**chronam** — see Walls. Polish-American papers that live here: Dziennik Chicagoski, Kuryer Polski (Milwaukee),
Dziennik Związkowy; for those, `internet_archive` is the working fallback today.

**gallica** — see Walls. SRU query is `(gallica all "Jan Kowalski") and dc.type all "fascicule"`; hits are issues,
the OCR comes from `<ark>.texteBrut`.

**paperspast** — manual only; DigitalNZ API (free key) indexes Papers Past and could replace it later.

## Walls met (Dec 2026)

- `chronam`: loc.gov and chroniclingamerica.loc.gov return a Cloudflare "Just a moment…" challenge (403) to curl,
  Python and headless Chromium. Runner output: `chronam: WALL → open https://www.loc.gov/collections/chronicling-america/?q=…`.
- `gallica`: Cloudflare "Sorry, you have been blocked" on `/SRU`. Same WALL line with the SRU URL.
- `paperspast`: Incapsula (`_Incapsula_Resource`) challenge, also in headless Chromium.
- `ddb_zeitungsportal` website: Anubis page — avoided by using the open Solr index, not by getting past it.
Nothing was bypassed (no UA spoofing, stealth, cookies or CAPTCHA solving). A wall may be IP- or traffic-based and
could be absent from another connection; the adapters then work as written.

## Query tips

`--name "Jan Kowalski"` gives phrase queries `"Jan Kowalski"`, the genitive `"Jana Kowalskiego"` and surname
variants; German/Fraktur, Dutch and Belgian OCR rewards extra spelling variants (Kowalsky, Kowalski, Kowalskj).
Add `--place` to AND a town into the query where the portal supports it (not belgicapress counts reliably).
Slow portal? The runner retries 3x (10/30/60 s) and reports "slow — retried 3x", not "dead".
