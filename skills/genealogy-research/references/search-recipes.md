# Search recipes

Contents: 1. Tool routing (what works from where) · 2. Geneteka — hand-off, paced browser, decoys ·
3. szukajwarchiwach · 4. metryki.genealodzy.pl / GenBaza · 5. FamilySearch · 6. Regional indexes ·
7. 20th-century databases (browser recipes) · 8. Other portals · 9. Sources with real APIs ·
10. Bot checks and politeness · 11. Name variants · 12. Logging

Status from real sessions, December 2026. Sites change: if a recipe fails twice, stop, note it, and
hand the step to the user with a link.

## 1. Tool routing

Outside Poland start with `sources-catalogue.md`: tested sources worldwide, with queries `record_sources.py` runs.
The table below covers the sites used most from Polish research.

WebFetch = WebFetch or a web-only helper. Browser = the built-in browser / Claude in Chrome with
JavaScript. User = only the person can do it (login, CAPTCHA, human-paced search). Bash/curl: this
environment may reach only allowlisted hosts (in one session GitHub raw and PyPI worked — e.g. historical
border GeoJSON for maps — but no archive or genealogy site); test once per host, don't retry per call.
WebSearch is weak for names (dynamic indexes, bot walls, namesakes): use it for context, history and finding
fonds, and use the portals for names. A compressed PDF the fetch tool can't read: download it and run
`pdftotext`, noting the path.

| Site | WebFetch | Browser (JS) | User | Notes |
|---|---|---|---|---|
| Geneteka | ✗ decoy rows | scripted ✗; paced in the user's browser only in `ignore` mode | ✓ | Hand-off by default (§2) |
| szukajwarchiwach fonds page | ✓ | ✓ | | Unit lists and unit pages: browser only ("Portlet tymczasowo niedostępny" via WebFetch) |
| szukajwarchiwach scans | ✗ | ✓ | CAPTCHA | `scan-viewers.md`; Imperva check after bursts (§10) |
| metryki.genealodzy.pl images | ✗ (metbox3 unreachable) | ✓ | | `scan-viewers.md` |
| metryki.genbaza.pl | ✗ | ✓ | login | |
| FamilySearch catalogue page by ID | ✓ sometimes | ✓ | | Catalogue *search* fails via WebFetch; werelate.org mirrors catalogue entries (film numbers without login) |
| FamilySearch images / records | ✗ (robots) | ✓ after login | login | Padlocked films = FamilySearch centre only |
| AGAD inventories | ✓ XML (`agad.gov.pl/inwentarze/KLwo301new.xml` and siblings) | ✓ | | Tells which books exist |
| TsDIAL catalogue PDFs | ✓ | | | Fond 618 op. 2 Roman Catholic; fond 201 Greek Catholic |
| des.genealogy.net | ✓ GET | | | `record_sources.py --show de-des-all`: `firstname` and `page` work, project searches take more fields |
| IPN inventory | ✓ via `site:inwentarz.ipn.gov.pl` search + `/print/pdf/node/<id>` | | | |
| Indeks Represjonowanych | ✗ | ✓ (JS search) | | Host `indeksrepresjonowanych.pl` |
| straty.pl | ✗ | ✓ in-page POST (§7) | | |
| Arolsen | finding-aid pages `/en/archive/<sig>` ✓ | ✓ name index | accept terms for documents | |
| OBD Memorial / Pamyat Naroda | ✗ | ✓ (may hang) | | |
| grobonet (grave finders) | ✗ | ✓ | CAPTCHA after bursts | e.g. `siedlce.grobonet.com/wyszukiwarka/wyniki?name=` |
| BillionGraves / Find a Grave | ✗ (robots names Claude-User) | only in `ignore` mode | ✓ link | |
| BBC dLibra (Bialska Biblioteka Cyfrowa) | single PDFs ✓, search ✗ | ✓ | | Parish originals for Biała |
| bazhum.muzhp.pl, repozytorium.uwb.edu.pl | ✓ PDFs | | | Local history articles |
| Polona, MBC, PBC, Lubelska BC and other digital libraries | ✗ | ✓ | | Search and page text by script: `digital-library-search` skill |
| MyHeritage, Geni, moikrewni, forebears | ✗ bot wall | ✓ partly | | Leads only |
| WikiTree API | ✓ with an honest User-Agent | ✓ | | `record_sources.py --show int-wikitree`; a sandbox may refuse the host |
| GOV / GenWiki / GEDBAS | GOV `/api/` and GEDBAS ✓; GOV pages and GenWiki ✗ | ✓ | | `record_sources.py --show de-gov`, `de-gedbas` |
| Krakovsky uploads (uk.wikisource) | ✓ MediaWiki API | ✓ | | `record_sources.py --show ua-wikisource` |
| Lubgens, SGGEE | ✗ | ✓ | | |
| nashipredki.com, Yandex Archive | ✓ / ✗ | ✓ | | Moscow archive inventories, handwriting-search |
| nazwiska-polskie.pl | ✓ | | | Surname distribution — origin heuristic |

## 2. Geneteka — hand-off, paced browser, coverage, decoys

**Never script it.** In two separate sessions Geneteka returned scrambled decoy rows to WebFetch,
curl, in-page `fetch()` of `api/getAct.php` and scripted form submits; five helpers sharing one IP
got throttled within ~200 queries, and routing round it through the user's in-app browser got the
user's own connection throttled. Those four methods stay banned in every mode.

Decoy signature (if you ever see automated output): `recordsTotal` arriving as a quoted number around
30–39k; random names and parishes unrelated to the query; a bare "Archiwum" note and no scan link;
real and fake rows mixed. Treat **all** automated rows in that session as void and say so.

**Who runs the searches:** `strict` and `explicit` → the hand-off below (the default). `ignore` → the agent
may also drive Geneteka itself, only like this: in the user's own logged-in browser, one tab, human pace
(several seconds per search, typing into the form and clicking "Szukaj" like a person), one agent at a
time, never helpers in parallel. Start every batch with a **control link** (a query with a known hit); if
its row is missing or scrambled, treat the batch as void and fall back to the hand-off. Stop at the first
CAPTCHA, throttle page or empty-for-everything answer and switch to the hand-off.

**The hand-off that works:**
1. Check coverage first: on the region page, the parish list ("ladder" icon) shows which parishes and
   years are indexed. An absence in a parish that isn't indexed (e.g. Biała Podlaska) means nothing.
2. Build a **numbered** link table: `geneteka_url.py --batch searches.tsv --start-no 1` (one line per
   search: label|surname|given|surname2|given2|region|type|from|to; couple searches = surname2 = mother's
   maiden name), or the quick matrix `--surnames … --regions … --types BSD --markdown`. Continue numbering
   across rounds with `--start-no`. Give a surname-only link next to every link with a given name — a
   given-name filter once hid every result for "Anna Wróbel".
3. Ask the user to open each link in their own browser (click "Szukaj" if empty), **set "Pokaż 100" (or
   more) before printing**, check "Pozycje od … do … z N" and print every page if N exceeds one page, save
   as PDF **named by the link number** (uploads get random prefixes), and agree up front that "no PDF = zero
   hits". (A round was lost once because only page 1 of multi-page results was printed.)
4. Parse and reconcile: `parse_geneteka_pdf.py *.pdf --links links.md --json rows.json` (pdftotext, with a
   pdfplumber fallback; also reads pasted text). It recovers each query and "Pozycje … z N", warns when
   fewer rows were parsed than the count, and lists numbered links with no PDF. Log every query, including
   zero hits — and remember a zero only counts for parishes/years Geneteka indexes.

URL parameters (for the builder): `op=gt`, `lang=pol|eng`, `bdm` and `rid` = `B` births, `S`
marriages, `D` deaths; `w` = region (01ds dolnośląskie · 02kp kujawsko-pomorskie · 03lb lubelskie ·
04ls lubuskie · 05ld łódzkie · 06mp małopolskie · 07mz mazowieckie · 71wa Warszawa · 08op opolskie ·
09pk podkarpackie · 10pl podlaskie · 11pm pomorskie · 12sl śląskie · 13sk świętokrzyskie ·
14wm warmińsko-mazurskie · 15wp wielkopolskie · 16zp zachodniopomorskie · 21uk Ukraina · 22br Białoruś
· 23lt Litwa · 25po Pozostałe); `search_lastname`, `search_name`, `search_lastname2`, `search_name2`,
`from_date`, `to_date`, `exac=1` exact (default fuzzy).

Search strategy (links or paced browser): fuzzy surname ± 10–15 years in the region and neighbouring ones;
couple searches for children; marriages; deaths last. Geneteka indexes contain errors (a death once
indexed as a birth) — verify on the scan.
- Results come 50 rows per page by default: read "Pozycje od … do … z N" and page through (or raise the
  page size) until every row is seen.
- Run each surname twice, exact (`exac=1`) and fuzzy; fuzzy catches spelling drift, exact keeps a common
  name readable.
- A wide result (hundreds of rows): narrow by region, years, type or a given name, but keep one
  surname-only run so the narrowing doesn't hide the target.
- A row without a scan link can still be genuine (many indexes have no scans online); the decoy signature
  above is about whole sessions of nonsense rows, not single rows without links.

## 3. szukajwarchiwach

- Find the fonds: the site's own search box (in the browser), or WebSearch
  `site:szukajwarchiwach.gov.pl "<parish>" akta stanu cywilnego` / "parafia rzymskokatolicka w <X>" /
  "Standesamt <German name>". Fonds pages work by WebFetch.
- Units and scans: browser only — use `assets/browser/szukaj.js` (`scan-viewers.md`): list all units
  of a fonds once (`_Zespol_delta=200`), map unit → scan hashes once, then read images from
  `photos.szukajwarchiwach.gov.pl/<hash>_max` (thumbnails `_mid`).
- A year → unit table is only as good as its check: open the first and last unit and confirm the years on
  the title pages before handing the table out. A table off by one year cost a whole helper round.
- Citation: fonds number/unit signature, unit URL, scan number.
- No scans online → note archive and signature for an offline request.

## 4. metryki.genealodzy.pl, metryki.genbaza.pl

- metryki.genealodzy.pl: collection `id<N>`; files per year and type at `/id<N>-sy<year>-kt<1|2|3>`
  (1 births with index files `SkU-NN`, 2 marriages `SkM-NN`, 3 deaths `SkZ-NN`); act files named by act
  range (`077-078.jpg`). Images only in the browser (`assets/browser/metryki.js`). Often holds the
  *parish* copy when szukajwarchiwach has the state duplicate — use it when the gutter hides a word.
  Checked Dec 2026 (browser): no bot wall over many sessions; full-page images fetched one at a time, 4–6 s
  apart, all came through. The year's index (skorowidz) is usually the last file of that year.
- metryki.genbaza.pl: free account; the user signs in; browse archive → fonds → year.

## 5. FamilySearch

- The user signs in in the browser pane (never type their password). Then use
  `assets/browser/familysearch.js` to list a film's images and open them full size.
- Catalogue: click through Places (URL parameters are unreliable); note film/DGS numbers and padlocks.
  werelate.org mirrors many catalogue entries and gives film numbers without login.
- Padlocked films ("view at a FamilySearch centre/affiliate library") — say so, offer the archive's own
  copy or a request letter instead. Checked Dec 2026 (browser, after login): **an image count in the catalogue
  does not mean the images are open.** All nine films in one brief turned out padlocked. Check the padlock (or
  one image) before planning work on a film. Keep **one ranked list of locked films** for a centre visit
  (biggest gain first, with the film, image range and what to look for).
- **A catalogue entry is not a map of the film.** Image counts and year ranges from the catalogue or a
  helper's estimate were wrong (a "421-image" film had 905; ranges shifted by 13–24 images). Check the first
  and last image, write down the verified ranges separately from assumed ones, and note duplicate frames. DGS
  numbers are zero-padded to 9 digits in URLs.
- "Image Restricted" on a film image: try the collection's index search (e.g. Lublin RC books,
  `familysearch.org/en/search/collection/1867931`), then the archive's own copy, or the parish **alegaty**
  unit for the year on szukajwarchiwach — birth extracts filed for a marriage carry the marriage act number.

## 6. Regional indexes

BaSIA (basia.famula.pl, links to scans), Poznan Project (marriages 1800–1899), PTG Gdańsk, Lubgens,
Geneo (JZI), Galicia Genealogy: each has its own form — browser, or give the user the link.

## 7. 20th-century databases (browser recipes)

- **straty.pl**: in-page `fetch('szukaj-osoby.php',{method:'POST',body:new URLSearchParams({nazwisko,imie,ur_miejsce:'',zam_miejsce:'',szukaj:'Szukaj'})})`;
  details by posting `id<N>=1`.
- **Indeks Represjonowanych**: `indeksrepresjonowanych.pl/wyszukiwanie` (JS search) — browser or user.
- **Arolsen**: the name index is readable without accepting the terms; opening documents needs the user
  to accept them. No online hit ≠ no record (send an inquiry).
- **OBD Memorial**: GET `obd-memorial.ru/html/search.htm?f=<surname>&n=<given>` (may hang).
- **Cemeteries**: grobonet national + local subdomains, parish/municipal locators — see
  `sources-20th-century.md`. Treat as derivative (Probable).

## 8. Other portals

- Archion: German place name; the user buys a pass and signs in.
- Matricula: country → diocese → parish → register; free.
- Czech portals: regional archive by place → "Matriky".
- Lithuanian EAIS: parish name in Lithuanian (genitive).

- **MyHeritage photos**: `OBJE FILE` URLs in a GEDCOM export (myheritageimages.com) expire (403). Run
  `gedcom_photos.py tree.ged --json photos.json --skip-living` to list each photo once with the people on
  it and a safe file name. Ask the user to sign in to MyHeritage in the browser pane; for each photo id open
  `https://www.myheritage.<tld>/photo-1<photoId>_<siteKey>_<siteKey>/x` (the siteKey is in any photo-page
  URL of the user's site), take the full-size URL matching `sites-cf.mhcache.com/e/1/…` (unescape `\/`),
  and save with `DL.batch` (`assets/browser/download.js`, gap ≥ 2.5 s). Skip photos showing living people
  unless asked. Check PDFs and photo backs — one "photo" was the back of a print with names and a date.

## 9. Sources with real APIs

Ids in the last column are for `record_sources.py`; about a hundred more are in the catalogue.

| Source | Endpoint | Reality check |
|---|---|---|
| Deutsche Digitale Bibliothek / Archivportal-D | `https://api.deutsche-digitale-bibliothek.de/2/q/openapi` (free key) | Untested from the sandbox |
| Gallica (BnF) | `https://gallica.bnf.fr/SRU?version=1.2&operation=searchRetrieve&query=(gallica all "Nowak")`; IIIF manifests | Untested from the sandbox |
| INSEE deaths (France, 1970+) | deces.matchid.io (UI + API) | Works: `fr-matchid` |
| Open Archives (NL/BE/DE) | openarchieven.nl API | Works: `nl-openarchives` |
| GOV gazetteer | gov.genealogy.net/api/ | Works: `de-gov` |
| WikiTree | public read-only API | Works: `int-wikitree` |
| Krakovsky scans (Wikimedia) | MediaWiki API | Works: `ua-wikisource`, `ua-commons-files` |

## 10. Bot checks and politeness

**Automation approach** (`meta.automation`, asked once; the side skills' scripts take it as `--robots`):
- `strict`: before fetching a site, read its `robots.txt` and terms; if either disallows automated access to the
  page, hand the user the URL instead. Expect mostly link tables.
- `explicit` (default): fetch unless `robots.txt` names `Claude-User`/`Claude-Code`/`Claude-SearchBot` (or this
  tool) for that path, or is `User-agent: *` + `Disallow: /`.
- `ignore`: don't check `robots.txt` or terms; the user has taken responsibility.
- All modes: no CAPTCHA solving, no logging in for the user, no paywall or geoblock workarounds, no scripted
  Geneteka access (only the paced browser use in §2, and only in `ignore`), polite pacing.

- **szukajwarchiwach (Imperva/Incapsula)**: the check appears after ~40 rapid page loads, 100+
  thumbnails at once, or probing sequential unit ids. Rules: list units once per fonds; map each needed
  unit once (300–500 ms between pages) and cache it; then work from the image server; contact sheets
  ≤ 60 thumbnails. When a fetch returns the challenge page (`'BLOCKED'` in the helper), **stop and ask the
  user right away** to tick the box in the browser pane (desktop app: show the pane), then open a fresh
  tab if the old one stays stuck.
- **grobonet**: CAPTCHA after bursts — same hand-off.
- **Parallel helpers share one IP**: budgets are per session, not per helper. One owner per site.
- Never use the user's own browser to get round throttling.
- **Timeouts and errors are not results** (`retry`): on a navigation timeout or HTTP 503/429, retry once with
  a longer timeout, then log `retry` (not a negative) and come back later.
- **Blocked is different** (geo-block, bot check): don't retry. Checked Dec 2026: Russian and Belarusian
  portals answered 403 from outside those countries. One check per site, then a todo with `needs` on a
  "needs user (own connection)" list with a priority. Never try other domains or proxies to get round it. A
  domain that doesn't resolve is dead, not blocked: check DNS before listing it.
- Don't leave a bot-check page as the selected tab (close it or navigate away); it confused later steps.
  Before asking the user to clear a check, confirm the challenge is really on screen.

## 11. Name-variant strategy

- Polish surname by sex/status: Kowalski / Kowalska; Nowak / Nowakowa (wife) / Nowakówna (daughter).
- Spelling drift: w↔v, i↔y↔j, ch↔h, rz↔ż, ó↔u, single/double consonants, dropped diacritics; German
  forms (Hofman / Hoffman / Hoffmann; sz→sch, cz→tsch); Ukrainian -enko/-eńko/-eńka; Russian
  transliteration (Гофманъ → Hofman, -скій → -ski).
- Latin given names → Polish (reading-records.md §4); nicknames.
- Geneteka's fuzzy mode covers many of these in the user's searches.
- **One variant list per surname**, made once (Polish, German, Cyrillic, Hebrew-style spellings) and kept in
  `findings.json` notes. Run it as one structured pass per portal rather than separate trips per spelling.
- **Cyrillic and Russian portals**: search the Cyrillic form of a Polish name for Russian-partition acts.
  OCR'd Russian portals need old and new orthography (with and without the final ъ, ѣ vs е), several
  given-name forms (Józef/Iosif/Osip) and patronymic variants, and exact phrases in quotes.
- **Similar-looking German and Polish forms can be separate name families** (e.g. Hofman vs
  Hofer). Check that a form actually occurs in the target region's indexes before building a link on it.

## 12. Logging

Log every query in `findings.json` → `log` (source, region, type, names, years, mode, hits, coverage
checked, by whom), including zero results. A zero gets `negative`: `full`, `partial`, `non_informative` or
`retry` (`findings-schema.md`). Scan-by-scan negatives: year · unit · scans · entries seen
under the letter · unread rows.
