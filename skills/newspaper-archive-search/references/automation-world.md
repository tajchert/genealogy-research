# Automated search: newspapers in other countries

All checked Dec 2026 from one machine in Poland with an honest user agent and at least 1.5 s between requests per site.
`needs`: `api` = the runner searches it; `manual` = the runner prints a link for the user. Pick by country:
`newspaper_search.py --name "Jan Kowalski" --country se,no,us-mi`. Which paper for which country, and the local words
for death and marriage notices: `sources-world-press.md`. What each search can filter: `advanced-search.md`.

Contents: 1. Status table · 2. Notes per portal (United States and Canada · Nordic countries, Britain, Luxembourg, Switzerland, New Zealand · Italy, Iberia, Greece, Cyprus · Central and south-eastern Europe · Latin America, Caribbean, South Africa)

## 1. Status table

| id | needs | what works | observed speed | fetch_text | manual URL |
|---|---|---|---|---|---|
| open_oni | api | page hits with OCR snippet, 4 states | 1-8 s per state | yes (OCR) | https://nebnewspapers.unl.edu/search/pages/results/?andtext={q} |
| unt_newspapers | api | issue hits, TX and OK, no snippet | a few s per request, Crawl-delay 3 | no (bot check) | https://texashistory.unt.edu/explore/collections/TDNP/browse/?q={q}&t=fulltext |
| udn | api | page and article hits with OCR | 0.6-1.6 s per request, years up to about 12 requests | yes | https://newspapers.lib.utah.edu/search?q={q} |
| contentdm_news | api | Ohio issue hits, no snippet | 1-5 s | yes (page OCR, 2 requests) | https://ohiomemory.org/digital/search/searchterm/{q} |
| canadiana | api | document hits (no page) | a few s, Crawl-delay 10 | no | https://www.canadiana.ca/search/browsable?q0.0={q} |
| banq | manual | one-click link only, not seen working | not timed | no | https://numerique.banq.qc.ca/patrimoine/recherche?q={q} |
| no_nb | api | issues, page + snippet for first 2 hits | 1-3 s | ALTO page, open issues | www.nb.no/search?q=…&mediatype=aviser |
| nz_digitalnz | api | Papers Past articles with full text, to 1945 | ~1 s | yes, stored | paperspast.natlib.govt.nz/newspapers?query=… |
| gb_gazette | api | official notices, PDF page link | 1-3 s | no | thegazette.co.uk/all-notices/notice?text=… |
| fi_digi | api | pages with snippets | ~1 s | page .txt, open ones | digi.kansalliskirjasto.fi/search?query=… |
| se_kb | api | open papers before 1920, page image link | 1-3 s | no | tidningar.kb.se/search?q=… |
| lu_bnl | api | articles, hit words only as snippet; fails at times | 1-5 s | no | eluxemburgensia.lu/search?query=… |
| dk_mediestream | manual | robots closes it; works in a browser | n/a | no | www2.statsbiblioteket.dk/mediestream/avis/search/… |
| is_timarit | manual | Cloudflare check | n/a | no | timarit.is/?q=… (not seen working) |
| ch_enewspaperarchives | manual | Cloudflare check | n/a | no | e-newspaperarchives.ch/?a=q&txq=… (not seen working) |
| gb_welsh | manual | Cloudflare check | n/a | no | newspapers.library.wales/search?query=… (not seen working) |
| gb_bna | manual | security check, paid | n/a | no | britishnewspaperarchive.co.uk/search/results?basicsearch=… |
| lastampa | api | full-text GET, 1867-2006 | a few s per page of 10 | yes (OCR) | archiviolastampa.it search GET |
| digibis | api | full-text GET on 5 Spanish libraries | 1 request per library | no | biblioteca.galiciana.gal |
| hephaestus | api | DSpace REST, digitised collections only | fast | no | hephaestus.nup.ac.cy/search?query={q} |
| tessmann | manual | nothing for scripts (bot check, robots) | - | no | digital.tessmann.it (address not opened) |
| hemeroteca_lisboa | manual | nothing for scripts (Cloudflare) | - | no | hemerotecadigital.cm-lisboa.pt (not verified) |
| efimeris_nlg | api | form POST, 7 Greek dailies 1883-1983, any word | 1-2 requests | no | efimeris.nlg.gr/ns/main.html |
| pretraziva | api | full text, snippets, dates, NOT, phrase | 0.2-1 s | yes, page | https://pretraziva.rs/pretraga?search={q} |
| dlib_si | api | full text, issue hits, few snippets | 1-10 s | no (needs browser session) | https://www.dlib.si/results/?query=%27fts%3D{q}%27 |
| dikda | api | public-domain pages, highlights | under 1 s | yes, page | https://dikda.snk.sk/search?q={q}&accessibility=public |
| moldavica | api | issue hits, no snippets | 0.3 s | no | http://www.moldavica.bnrm.md/biblielmo |
| plovdiv | api | issue hits, no snippets | 2 s | no (robots) | https://digital.libplovdiv.com/bg/v/periodicals |
| nsk_hr | manual | Cloudflare bot check | - | no | https://digitalna.nsk.hr/ (search URL not seen) |
| bcucluj | manual | browser only, 403 to scripts | - | no | https://dspace.bcucluj.ro/simple-search?query={q} |
| eggsa_newspapers | api | full text of transcribed extracts | about 1 s | yes | https://newspapers.eggsa.org/ |
| hndm | api | page hits, no snippet | 2-10 s | no (image PDF) | https://hndm.iib.unam.mx/consulta/busqueda/avanzada/ |
| dloc | api | OCR phrase hits with snippets | about 1 s | no | https://dloc.com/results?fulltext={q} |
| br_hemeroteca | manual | browser only | not timed | no | https://memoria.bn.gov.br/DocReader/DocReader.aspx |

## 2. Notes per portal

### United States and Canada

- open_oni: GET /search/pages/results/?format=json&andtext=&ortext=&phrasetext=&date1=&date2=&rows=20.
  SC wants MM/DD/YYYY, the others ISO days; the wrong style is silently ignored. No wildcard, no NOT ("-x" is AND x).
  The adapter searches Polish letters both as typed and folded (an OR slot or a second query).
  Wildcard terms are left out, or the search fails if nothing else remains. lccn=sn83045201 is Gwiazda Zachodu.
  GA rejects rows=2 with 429. SC robots disallows /search/ and *.txt for "*" (not for Claude agents by name).
- unt_newspapers: OpenSearch feed, ?q=&format=json. The word OR is an AND; sort and date parameters are ignored;
  only date:YYYY inside q filters. Without --years of 3 or fewer, only the first 300 hits are filtered by year.
  OCR and HTML search sit behind an Altcha challenge. robots bans ClaudeBot. region us-ok gives the Oklahoma link.
- udn: api.lib.utah.edu/udn/v1/docs/search/{query URL-encoded twice}. Default operator is OR, so always write AND.
  Strip diacritics. No date filter or field syntax (500). Docs typed birth, death, wedding, obituary: check the type.
  -word becomes AND NOT; a search of excluded words alone is refused. --fuzzy adds ~1 to single words.
- contentdm_news: /digital/api/search/searchterm/a!b/field/../mode/../conn/..; date term 19000101-19391231.
  No NOT (ignored). An OR group of multi-word forms sends only the first form, as a phrase, and reports it.
  Page text comes from /digital/bl/dmwebservices/ (not disallowed by robots). Holds few newspapers outside Ohio.
- canadiana: only the first word of a box counts. Put each word in its own box (q0.0, q1.0); columns (q0.1) are OR.
  The adapter splits raw text into boxes, reads (A OR B), and adds spellings without Polish letters.
  robots bans ClaudeBot, Claude-Web and anthropic-ai and disallows /search for "*"; Claude-User is not named.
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
