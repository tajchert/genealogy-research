# Automated search: newspapers in other countries

All checked Dec 2026 from one machine in Poland with an honest user agent and at least 1.5 s between requests per site.
`needs`: `api` = the runner searches it; `manual` = the runner prints a link for the user. Pick by country:
`newspaper_search.py --name "Jan Kowalski" --country se,no,us-mi`. Which paper for which country, and the local words
for death and marriage notices: `sources-world-press.md`. What each search can filter: `advanced-search.md`.

Contents: 1. Status table · 2. Notes per portal (United States and Canada · Nordic countries, Britain, Luxembourg, Switzerland, New Zealand · Italy, Iberia, Greece, Cyprus · Central and south-eastern Europe · Latin America, Caribbean, South Africa)

## 1. Status table

<!-- table:portals -->
Checked Dec 2026. `text`: `--fetch-text` works.

| id | needs | what works | text |
|---|---|---|---|
| `open_oni` | api | Nebraska, North Carolina, Georgia, South Carolina; open JSON search with full page OCR on four state sites | yes |
| `unt_newspapers` | api | Texas and Oklahoma press; open OpenSearch feed, issue hits without excerpts; manual URL not seen working | - |
| `udn` | api | Utah press, pages and articles; open JSON API with OCR text; dates by bisection; manual URL not seen working | yes |
| `contentdm_news` | api | Ohio newspapers; open CONTENTdm search API, issue hits, page OCR on request | yes |
| `canadiana` | api | early Canadian print, few newspapers; HTML search, document-level hits; robots bans Claude training/crawler agents | - |
| `banq` | manual | Quebec press; Radware bot page for scripts; manual URL not seen working | - |
| `no_nb` | api | Norwegian press; open JSON API; about half the issues readable outside Norwegian libraries | yes |
| `nz_digitalnz` | api | Papers Past articles; open API with full article text, newest hits 1945 | yes |
| `gb_gazette` | api | UK official notices, link to the PDF page; open JSON search over London, Edinburgh and Belfast Gazettes | - |
| `fi_digi` | api | Finnish press, pages with snippets; open JSON search and page text; recent decades locked | yes |
| `se_kb` | api | Swedish dailies, link to the page image; open JSON search, public-domain papers before 1920 only | - |
| `lu_bnl` | api | Luxembourg press, articles; open JSON search, server sometimes fails for minutes | - |
| `dk_mediestream` | manual | Danish press, Der Nordschleswiger included; robots.txt closes the site to scripts; the URL works in a browser without login | - |
| `is_timarit` | manual | Icelandic, Faroese and Greenlandic press; Cloudflare security check for scripts and the automated browser; manual URL not seen working | - |
| `ch_enewspaperarchives` | manual | Swiss press; Cloudflare check for scripts and the automated browser; manual URL not seen working | - |
| `gb_welsh` | manual | Welsh papers to about 1919; Cloudflare check for scripts and the automated browser; free in your own browser; manual URL not seen working | - |
| `gb_bna` | manual | British and Irish press; security check for scripts; reading pages needs a paid account | - |
| `lastampa` | api | La Stampa 1867-2006; scriptable GET, full-text OCR, free, no login | yes |
| `digibis` | api | 5 Spanish regional libraries; scriptable GET, full-text OCR, free, no login | - |
| `hephaestus` | api | Cypriot press, digitised collections only; public DSpace REST API; full-text indexing not verified | - |
| `tessmann` | manual | South Tyrol press; robots.txt bars Claude-SearchBot and scripts get a bot check; address not opened | - |
| `hemeroteca_lisboa` | manual | Portuguese press; Cloudflare check for scripts; browse titles and years by hand | - |
| `efimeris_nlg` | api | 7 Greek dailies 1883-1983; scriptable form POST, Greek words only, any-word match, no text in results | - |
| `pretraziva` | api | Serbian press; open HTML search, full-text snippets and page text, 0.2-1 s | yes |
| `dlib_si` | api | Slovenian press; open HTML search, issue hits with some OCR snippets, 1-10 s | - |
| `dikda` | api | Slovak press; open Kramerius API, public-domain pages only, OCR highlights and page text, <1 s | yes |
| `moldavica` | api | Moldovan and Bessarabian titles; open full-text search over old periodicals, issue-level hits without snippets | - |
| `plovdiv` | api | Bulgarian periodicals; open JSON search over OCR text, issue-level hits without snippets, 2 s; Cyrillic | - |
| `nsk_hr` | manual | Croatian press; Cloudflare bot check; open in your own browser and type the search | - |
| `bcucluj` | manual | Romanian and Transylvanian press; full-text search works in a browser only (scripts get HTTP 403) | - |
| `eggsa_newspapers` | api | South African notices; open Elasticsearch behind the site's search box, transcribed notices, 1-2 s | yes |
| `hndm` | api | Mexican press; open advanced-search GET, OCR full text, page hits without snippets, 2-10 s | - |
| `dloc` | api | Caribbean press; full-text phrase search works from scripts, date, title and language filters ok | - |
| `br_hemeroteca` | manual | Brazilian press; browser only (counter filled by JavaScript, CAPTCHA add-on); one title per search | - |
<!-- /table -->

## 2. Notes per portal

### United States and Canada

- open_oni: GET /search/pages/results/?format=json&andtext=&ortext=&phrasetext=&date1=&date2=&rows=20.
  SC wants MM/DD/YYYY, the others ISO days; the wrong style is silently ignored. No wildcard, no NOT ("-x" is AND x).
  The adapter searches Polish letters both as typed and folded (an OR slot or a second query).
  Wildcard terms are left out, or the search fails if nothing else remains. lccn=sn83045201 is Gwiazda Zachodu.
  GA rejects rows=2 with 429. SC robots disallows /search/ and *.txt for "*" (not for Claude agents by name).
- unt_newspapers: OpenSearch feed, ?q=&format=json. The word OR is an AND; sort and date parameters are ignored;
  only date:YYYY inside q filters. Without --years of 3 or fewer, only the first 300 hits are filtered by year.
  OCR and HTML search sit behind an Altcha challenge. robots bans ClaudeBot, Crawl-delay 3. region us-ok gives the Oklahoma link.
- udn: api.lib.utah.edu/udn/v1/docs/search/{query URL-encoded twice}. Default operator is OR, so always write AND.
  Strip diacritics. No date filter or field syntax (500). Docs typed birth, death, wedding, obituary: check the type.
  -word becomes AND NOT; a search of excluded words alone is refused. --fuzzy adds ~1 to single words.
- contentdm_news: /digital/api/search/searchterm/a!b/field/../mode/../conn/..; date term 19000101-19391231.
  No NOT (ignored). An OR group of multi-word forms sends only the first form, as a phrase, and reports it.
  Page text comes from /digital/bl/dmwebservices/ (not disallowed by robots). Holds few newspapers outside Ohio.
- canadiana: only the first word of a box counts. Put each word in its own box (q0.0, q1.0); columns (q0.1) are OR.
  The adapter splits raw text into boxes, reads (A OR B), and adds spellings without Polish letters.
  Crawl-delay 10. robots bans ClaudeBot, Claude-Web and anthropic-ai and disallows /search for "*"; Claude-User is not named.
  Mostly books and periodicals to about 1920. The site announces a new beta platform, so this may change.
- banq: search and detail pages answer scripts with a Radware bot page.
- Polish queries: search surname alone too; OCR splits words at line ends and Polish forms decline.

### Nordic countries, Britain, Luxembourg, Switzerland, New Zealand

- no_nb: GET api.nb.no/catalog/v1/items, filter=mediatype:aviser. The word NOT is broken, use -term.
  Polish letters are not folded (adapter searches both). Title names go in quotes. About half of the issues are open (viewability ALL).
- nz_digitalnz: GET api.digitalnz.org/records.json, and[category][]=Newspapers. `date=` is ignored, use and[date];
  `*` as a date bound gives HTTP 500; two titles need or[collection][].
- gb_gazette: GET thegazette.co.uk/all-notices/notice/data.json. A single-day range redirects and loses the
  page size (adapter uses the path form). Kowalsk* is not a wildcard. robots asks Crawl-delay 10.
- fi_digi: POST /rest/binding-search/search/binding with the full body. Language codes upper case (SWE, FIN).
  A wrong value returns HTML. robots disallows *search* and page-*.txt for `*` (not for our agents by name).
- se_kb: GET data.kb.se/search, genreForm=Dagstidningar. isPartOf = exact case ("Dagens nyheter"), no quotes. `|` is not OR; sort is silently ignored.
  Page links of the form data.kb.se/…/part/1/page/N answer "Gone", so hits link to the IIIF page image.
- lu_bnl: GET viewer.eluxemburgensia.lu/api/viewer2/search, contains=true. No OR or NOT, no stem search. The broken 200
  answer is dropped from the cache (Http.forget).

### Italy, Iberia, Greece, Cyprus

- lastampa: needs q_l=all, else keywords are ignored. Mixing OR with other words ORs everything; parentheses return
  the whole archive; one date bound alone gives 0 (adapter fills the other). Fold Polish letters to ASCII
  (Walesa 4084, Wałęsa 0). 10 results a page. http only.
- digibis: GET consulta/resultados_ocr.do, first 50 records per library. OR/NOT/AND do not work; use stem*
  (Kowals* 183, Kowalski 121). Dates are years only. Aragón with a date range returned no count once (reported as
  a failed library). Galiciana's form page has a bot check; the result URL was served normally except once.
- hephaestus: scoped to the "Digitized collections" community (no theses: Kowalski OR Loizou 26 unscoped, 0
  scoped; Λοΐζου 38 and 11). f.dateIssued=[a TO b],equals. Accents ignored. Full-text indexing not verified.
- efimeris_nlg: POST ns/search.asp. Words are ORed, so send one surname in Greek letters; no phrase. Both date
  bounds needed (one alone is HTTP 500). Hits give paper, date, page and a viewer link, no text. No total.
- La Stampa and Hephaestus have no wildcard: Kowal* is dropped when other words remain.
- Polish names do not occur in Greek-script papers; search them in Greek spelling.
- robots: the Spanish DIGIBIS hosts list training crawlers only (ClaudeBot, Claude-Web). tessmann bars
  Claude-SearchBot; giornalidelpiemonte.it bars everyone.

### Central and south-eastern Europe

- pretraziva: GET /pretraga?search=&results=10|100&dateFrom=&dateTo=&path=. Latin = Cyrillic, diacritics folded.
  Traps: `A AND (B OR C)` counts like `A`; wildcards lose hits
  (stems are dropped, or searched literally with a note). Serbia, 19th century on; German titles too.
- dlib_si: GET /results/?query='fts=a@AND@fts=b@AND@date=193*'. `date` takes one year or decade; ranges give 0:
  one request per year up to five years, else per decade, at most the latest five; open ranges send no date (noted).
  `a@OR@b@AND@date=` silently drops `a`. Diacritics are exact: both spellings only for a one-term query without date.
  TXT and PDF links are in extra; TXT opens only inside a browser session.
- dikda: Kramerius 7, /search/api/client/v7.0/search, `text_ocr:(...)`. Only public pages; the adapter reports how
  many more are closed. `hl.fragsize` gives HTTP 400. The kramerius adapter is fixed to NKP, hence a separate one.
- moldavica: Greenstone, old Bessarabian titles. Quoted phrases give 0; diacritics exact (cedilla ş ţ).
  No wildcards (stems dropped or searched literally, noted).
- plovdiv: POST /api/object/search. Search in Cyrillic (Иванов 19 675, Ivanov 94). Year filters in the request are
  ignored or empty it; with years the adapter reads up to 1 000 issues by year and filters.
  An unbalanced quote answers {} (false zero), so it is refused. PDFs are closed by robots.txt.
  The manual URL lists matching periodical titles, not issues.
- nsk_hr, bcucluj: run by hand. BCU DSpace showed 51 results for Kowalski; its robots.txt closes /simple-search
  and /discover for `*`, and scripts get 403.

### Latin America, Caribbean, South Africa

- eggsa_newspapers: POST to the site's Elasticsearch proxy. Transcribed notices (births, marriages, deaths,
  shipping, court), about 40 papers, mostly 19th century Cape and Natal. Smith 1354, Kowalski 0. Years are
  filtered on the page title only (upload dates on the site are not paper dates). Some notices are recent:
  extracts under 100 years old are left out unless they read as death notices (no year: recent_unknown).
  Raw queries take AND, OR, NOT (Smith OR Jones 1517). The browser link only fills the search box.
- hndm: GET advanced search. Mexican papers 1700s-2000s (also US, French, English-language ones printed in
  Mexico). Kowalski 300, 1900-1910 27, "Jan Kowalski" 3. About a quarter of hits open on site only.
  No snippet: open the page image to confirm. Narrow by years first.
- dloc: every query is one exact phrase, word order matters (Jan Kowalski 0, John Kowalski 4). Search the
  surname alone, then "Given Surname" and "Surname Given". No operators, wildcard or sort. Newspapers only.
  The adapter sends one term (phrase or surname) and reports the rest as not sent.
  Cuba, Dominican Republic, Puerto Rico, Panama Canal Zone, Virgin Islands, Bahamas and more. Kowalski 235.
- br_hemeroteca: one link searches one title and decade (longer ranges are reported as not applied). Default is Correio da Manhã (Rio) 1901-1969.
