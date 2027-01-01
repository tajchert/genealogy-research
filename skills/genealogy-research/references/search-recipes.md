# Search recipes for the Polish core sites

Contents: tool routing · Geneteka (hand-off, paced browser, decoys) · szukajwarchiwach · metryki and GenBaza · FamilySearch ·
regional indexes · automation modes, bot checks and politeness · name variants · logging.

Status from real sessions, December 2026. If a recipe fails twice, stop, note it, and hand the step to the user with a link.
Other sites (20th-century databases, Arolsen, IPN, GOV, MyHeritage, APIs): `search-other-sites.md`. Tested sources,
Poland included: `sources-catalogue.md` (start there for other countries).

## Tool routing

WebFetch = WebFetch or a web-only helper. Browser = the built-in browser / Claude in Chrome with JavaScript. User = only the
person can do it. Bash/curl may reach only allowlisted hosts: test once per host, don't retry per call. WebSearch is weak for
names (dynamic indexes, bot walls, namesakes): use it for context, history and finding fonds, and the portals for names. A
compressed PDF the fetch tool can't read: download it, run `pdftotext`, note the path.

| Site | WebFetch | Browser (JS) | User | Notes |
|---|---|---|---|---|
| Geneteka | ✗ decoy rows | scripted ✗; paced in the user's browser only in `ignore` mode | ✓ | Hand-off by default (below) |
| szukajwarchiwach fonds page | ✓ | ✓ | | Unit lists and unit pages: browser only ("Portlet tymczasowo niedostępny" via WebFetch) |
| szukajwarchiwach scans | ✗ | ✓ | CAPTCHA | `scan-viewers.md`; Imperva check after bursts (below) |
| metryki.genealodzy.pl images | ✗ (metbox3 unreachable) | ✓ | | `scan-viewers.md` |
| genbaza.pl/metryki | ✗ | ✓ one tab, human pace | login, download | Terms and limits below |
| FamilySearch catalogue page by ID | ✓ sometimes | ✓ | | Catalogue *search* fails via WebFetch; werelate.org mirrors catalogue entries (film numbers without login) |
| FamilySearch images / records | ✗ (robots) | ✓ after login | login | Two kinds of locks (below) |
| BBC dLibra (Bialska Biblioteka Cyfrowa) | single PDFs ✓, search ✗ | ✓ | | Parish originals for Biała |
| Polona, PBC, Lubelska BC and other digital libraries | ✗ | ✓ | | Search and page text by script: `digital-library-search` skill, which knows the closed ones (Mazowiecka BC: user only) |
| Lubgens | ✗ (403) | ✓ | ✓ | Form, caps and spelling traps: "Regional indexes" |
| SGGEE | ✗ | ✓ | | |

## Geneteka

**Never script it.** WebFetch, curl, in-page `fetch()` of `api/getAct.php` and scripted form submits return scrambled decoy
rows (two sessions) and get the shared IP throttled; routing round it through the user's in-app browser got the user's own
connection throttled. Those four methods stay banned in every mode.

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
   hits".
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
`from_date`, `to_date`, `exac=1` exact (default fuzzy). On a single parish's page `rid` is a number, different for births, marriages and deaths:
copy each from the parish list; a wrong one silently shows another register.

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

## szukajwarchiwach

- **Search links with your words in them are unreliable** (29-30 Dec 2026): the portal ignored the words, and showed "Portlet is temporarily
  unavailable" or the *previous* search's results. Open `/wyszukiwarka`, type the words, and check that the result page's box shows them.
  The error page is `retry`, never a zero. The search reads titles, descriptions and tags, not the text of scans.
- Inside one fonds a link did work (ID = number at the end of the fonds address):
  `/zespol?p_p_id=Zespol&p_p_lifecycle=0&_Zespol_id_zespolu=<ID>&_Zespol_nameofjsp=jednostki&_Zespol_sygnatura=&_Zespol_tytul=<WORD>&_Zespol_data_od=<YEAR>&_Zespol_data_do=<YEAR>`.
- Parish and civil books by place: `/wyszukiwanie-akt-metrykalnych` lists fonds with years and scan counts. Tell apart: no fonds, fonds without scans,
  page didn't load. A film locked on FamilySearch is often open here: match parish, type and years.
- Find the fonds: the site's own search box (in the browser), or WebSearch
  `site:szukajwarchiwach.gov.pl "<parish>" akta stanu cywilnego` / "parafia rzymskokatolicka w <X>" /
  "Standesamt <German name>". Fonds pages work by WebFetch.
- Units and scans: browser only — use `assets/browser/szukaj.js` (`scan-viewers.md`): list all units
  of a fonds once (`_Zespol_delta=200`), map unit → scan hashes once, then read images from
  `photos.szukajwarchiwach.gov.pl/<hash>_max` (thumbnails `_mid`).
- Check a year → unit table before handing it out: open the first and last unit and confirm the years on the title pages.
- Citation: fonds number/unit signature, unit URL, scan number.
- No scans online → note archive and signature for an offline request.
- **Failing scans** (29-31 Dec 2026): at times about one in four answered 502, at random. That is an outage, not a bot check: try the same scan again after
  15 s, 1 min, 5 min, then log `retry`. Only for a plain 502 on a scan: a challenge page, 401 or 403 is `blocked`, with no retry. A tiny picture saying "PLIK NIEDOSTĘPNY" comes with HTTP 200: check the size before calling a scan read.
  The site's own "Pobierz" ZIP stops without an error at the first scan it can't get: count the files.

## metryki.genealodzy.pl, GenBaza

- metryki.genealodzy.pl: collection `id<N>`; files per year and type at `/id<N>-sy<year>-kt<1|2|3>`
  (1 births with index files `SkU-NN`, 2 marriages `SkM-NN`, 3 deaths `SkZ-NN`); act files named by act
  range (`077-078.jpg`). Images only in the browser (`assets/browser/metryki.js`). Often holds the
  *parish* copy when szukajwarchiwach has the state duplicate — use it when the gutter hides a word.
  Checked Dec 2026 (browser): no bot wall over many sessions; full-page images fetched one at a time, 4–6 s
  apart, all came through. The year's index (skorowidz) is usually the last file of that year.
  Marriage papers (alegaty), where present: `index.php?op=pg&id=<N>&sy=7000&kt=<year>`. Early civil registers may have a different collection id.
- **GenBaza** (genbaza.pl/metryki, browser only). robots.txt read Dec 2026: AI tools may read pages, one request every 10 s;
  scan images, downloads and search results are closed to them. Terms read 25 Dec 2026: section 7 allows reading,
  also with AI tools, at a person's pace and forbids serial downloading and stored copies of listings (every page has a hidden footer line saying so);
  section 6 lets the user keep single scans of the people they look for, credited to GenBaza with a link. Without login the day's limit (HTTP 402) came after
  12-27 scans.
  - Before the first scan tell the user about section 7 and the footer line. `strict`: the user opens the scans. `explicit`:
    you open a scan page only after the user agrees, one named act at a time. Never request `/obraz/` or `/pobierz/`
    addresses directly.
  - The user signs in first. The daily-limit page is not a negative.
  - One tab, 10 s or more between pages, only look-ups for a named act. No inventory, no saved listings. The "Pobierz skan"
    button is for the user to click.
  - Route: voivodeship → state archive (one page lists its parishes) → parish (table of years) → year folder; suffix `al` =
    marriage papers. `/<n>` after the folder address opens scan n; `#zoom=Z&x=X&y=Y` (x, y as fractions) zooms: set
    `location.hash`, don't drag. Folder addresses hold a random token: take them from the listing. Holdings are partial, so
    check the list before proposing a book.
  - **Privacy**: a signed-in user's scan pages carry a watermark with their e-mail, IP address and the date. Crop or cover it before a picture goes
    into a book, a report or a message, and tell the user.
  - The index is usually at the end of each section (births, marriages, deaths). A missing section or page is a gap, not a negative.

## FamilySearch

- The user signs in in the browser pane (never type their password). Then use
  `assets/browser/familysearch.js` to list a film's images and open them full size.
- Catalogue addresses (reported working Dec 2026, signed in): `/en/search/catalog/results?q.place=<place>`,
  `/en/search/catalog/koha:<id>`, `/search/film/<DGS>`. Try the German or Russian place name too, and open both "Church
  records" and "Civil registration". Note film/DGS numbers and padlocks.
  werelate.org mirrors many catalogue entries and gives film numbers without login.
- Two kinds of locks: "view at a FamilySearch centre/affiliate library", and "unavailable for online viewing at this time",
  with no centre offered. Send the user to a centre only when the page offers it; otherwise offer the archive's own copy (the
  catalogue note often names the archive) or a request letter. Checked Dec 2026 (browser, after login): **an image count in the catalogue
  does not mean the images are open.** Check the padlock (or one image) before planning work on a film. Keep **one ranked
  list of locked films** for a centre visit (biggest gain first, with the film, image range and what to look for).
- **A catalogue entry is not a map of the film.** Image counts and year ranges from the catalogue or a helper's estimate
  can be far off. Check the first and last image, write down the verified ranges separately from assumed ones, and note
  duplicate frames. DGS numbers are zero-padded to 9 digits in URLs.
- **The same book may be filmed twice**, one film locked and the other open, or with left and right pages apart. Films can be missing from the parish's
  catalogue entry: in an indexed collection (e.g. Silesia church records, 4110912) a record shows its film, and the record search takes `q.filmNumber=<DGS>`.
  Titles can be wrong: read the first frames (archive cover, place) before browsing.
- Full-text search covered no Polish or Prussian parish books when tried (Dec 2026): a zero there says nothing about them. It is good for US papers: search the
  home *village*, and neighbours' naturalisations and draft cards appear.
- Images opened in quick succession (1-3 s apart) ended in HTTP 429: stop, wait, then open one at a time.
- Indexed collections cover parishes unevenly and can label places wrongly: before logging a zero, run the coverage test
  (`methodology.md`).
- "Image Restricted" on a film image: try the collection's index search (e.g. Lublin RC books,
  `familysearch.org/en/search/collection/1867931`), then the archive's own copy, or the parish **alegaty**
  unit for the year on szukajwarchiwach — birth extracts filed for a marriage carry the marriage act number.

## Regional indexes

BaSIA (basia.famula.pl, links to scans; robots.txt closes its search, so give the user the link), Poznan Project (marriages 1800–1899), PTG Gdańsk, Lubgens,
Geneo (JZI), Galicia Genealogy: the others each have their own form: browser, or give the user the link.

**Lubgens** (regestry.lubgens.eu, checked Dec 2026; `record_sources.py --show pl-lubgens`), for any family in the Lublin region:
- Tick births, marriages, deaths **and** `uwagi`: remarks hold parents and maiden names, so one surname also finds
  daughters' marriages and their children.
- Search every spelling separately. A count of 500 is the cap, not the total: narrow by years.
- A zero counts only for parishes and years in the coverage table (`viewpage.php?page_id=1053`).
- A row is an index entry only: open the act before calling the fact proven (`methodology.md`).

## Automation modes, bot checks and politeness

**Automation approach** (`meta.automation`, asked once; the side skills' scripts take it as `--robots`):
- `strict`: before fetching a site, read its `robots.txt` and terms; if either disallows automated access to the
  page, hand the user the URL instead. Expect mostly link tables.
- `explicit` (default): fetch unless `robots.txt` names `Claude-User`/`Claude-Code`/`Claude-SearchBot` (or this
  tool) for that path, or is `User-agent: *` + `Disallow: /`.
- `ignore`: don't check `robots.txt` or terms; the user has taken responsibility.
- The mode also binds requests you write by hand and links found by another skill. Page closed to you? Say so and give the link.
- New portal in `strict` or `explicit`: read its robots.txt (in `strict` its terms too) before the first batch of pages, not after.
- All modes: no CAPTCHA solving, no logging in for the user, no paywall or geoblock workarounds, no scripted
  Geneteka access (only the paced browser use above, and only in `ignore`), polite pacing.

- **szukajwarchiwach (Imperva/Incapsula)**: the check appears after ~40 rapid page loads, 100+
  thumbnails at once, or probing sequential unit ids. Rules: list units once per fonds; map each needed
  unit once (300–500 ms between pages) and cache it; then work from the image server; contact sheets
  ≤ 60 thumbnails. When a fetch returns the challenge page (`'BLOCKED'` in the helper), **stop and ask the
  user right away** to tick the box in the browser pane (desktop app: show the pane), then open a fresh
  tab if the old one stays stuck.
- szukajwarchiwach scan lists and its image server fail separately. Save every list you get; when lists time out, log `retry` and
  go on with images already mapped.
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

## Name variants

- Polish surname by sex/status: Kowalski / Kowalska; Nowak / Nowakowa (wife) / Nowakówna (daughter).
- Spelling drift: w↔v, i↔y↔j, ch↔h, rz↔ż, ó↔u, single/double consonants, dropped diacritics; German
  forms (Hofman / Hoffman / Hoffmann; sz→sch, cz→tsch); Ukrainian -enko/-eńko/-eńka; Russian
  transliteration (Гофманъ → Hofman, -скій → -ski).
- Latin given names → Polish (`reading-latin.md`); nicknames.
- Geneteka's fuzzy mode covers many of these in the user's searches.
- **One variant list per surname**, made once (Polish, German, Cyrillic, Hebrew-style spellings) and kept in
  `findings.json` notes. Run it as one structured pass per portal rather than separate trips per spelling.
- **Cyrillic and Russian portals**: search the Cyrillic form of a Polish name for Russian-partition acts.
  OCR'd Russian portals need old and new orthography (with and without the final ъ, ѣ vs е), several
  given-name forms (Józef/Iosif/Osip) and patronymic variants, and exact phrases in quotes.
- **Similar-looking German and Polish forms can be separate name families** (e.g. Hofman vs
  Hofer). Check that a form actually occurs in the target region's indexes before building a link on it.

## Logging

Log every query in `findings.json` → `log` (source, region, type, names, years, mode, hits, coverage
checked, by whom), including zero results. A zero gets `negative`: `full`, `partial`, `non_informative` or
`retry` (`findings-schema.md`). Scan-by-scan negatives: year · unit · scans · entries seen
under the letter · unread rows.
Before accepting a zero from an index, run the same search where you know there are entries (other years, a common surname).
