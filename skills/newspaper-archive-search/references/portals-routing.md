# Portals: tool routing and search recipes

Contents: 1. Reading the tables · 2. Tool-routing tables · 3. Recipes with exact URLs
(tested vs documented) · 4. Search syntax per portal · 5. Politeness

Status: checked Dec 2026 from a Bash sandbox with internet (`curl -L`, desktop Chrome user agent). The sandbox
sees what a plain HTTP client sees: a 200 on a JavaScript app proves the site is up, not that results
render. Sites change; if a recipe fails twice, stop, note it, and give the user the link.

## 1. Reading the tables

- **Script searches**: `newspaper_search.py` queries these adapters itself (`--portals <id>`, or all of a country with
  `--country <code>`). What each does, its limits and its quirks: `automation-east.md`, `-de-at`, `-ru`, `-west`, `-world`.
- **Link for the user**: a bot wall, login, geoblock or robots.txt keeps scripts out, so the runner prints a one-click
  link. The user opens it and sends back a screenshot or the page citation. `delpher` and `adressbuecher` run with
  `--robots ignore`; `trove` needs a free key.
- For portals without an adapter: WebFetch reads page text, but nearly all search pages are JS apps and look empty to
  it, so the route is the browser or the user.

## 2. Tool-routing tables

<!-- table:countries -->
| Country | Script searches | Link for the user |
|---|---|---|
| `at` | anno, ddb_zeitungsportal, digipress, dlib_si, europeana_news, kramerius, libraria | hungaricana, lehmann, tessmann |
| `au` | trove | - |
| `ba` | pretraziva | nsk_hr |
| `bb`, `bs`, `cu`, `do`, `ht`, `jm`, `pa`, `pr`, `tt`, `vi` | dloc | - |
| `be` | belgicapress | delpher, gallica |
| `bg` | plovdiv | - |
| `br` | - | br_hemeroteca |
| `by` | epaveldas, nekrasovka, nlr | gwar, jpress, prlib, rusneb |
| `ca` | canadiana, internet_archive | banq |
| `ch` | digipress | ch_enewspaperarchives |
| `cy` | hephaestus | - |
| `cz` | anno, ddb_zeitungsportal, digipress, dikda, europeana_news, kramerius | adressbuecher, lehmann |
| `de` | compgen_verlustlisten, ddb_zeitungsportal, digipress, europeana_news | adressbuecher, dk_mediestream |
| `diaspora` | dlib_si, dloc, eggsa_newspapers, internet_archive | br_hemeroteca |
| `dk` | - | dk_mediestream |
| `ee`, `lv` | europeana_news, nlr, periodika | digar |
| `es` | digibis | - |
| `eu` | europeana_news | - |
| `fi` | europeana_news, fi_digi | - |
| `fr` | belgicapress, compgen_verlustlisten, europeana_news | gallica |
| `gb` | gb_gazette | gb_bna, gb_welsh |
| `gr` | efimeris_nlg | - |
| `hr` | dlib_si, pretraziva | nsk_hr |
| `hu` | anno, dikda | hungaricana, lehmann |
| `ie` | - | gb_bna |
| `il` | - | jpress |
| `is` | - | is_timarit |
| `it` | dlib_si, lastampa | tessmann |
| `lt` | epaveldas, nekrasovka, nlr | adressbuecher, jpress |
| `lu` | lu_bnl | - |
| `md` | moldavica | - |
| `me`, `mk` | pretraziva | - |
| `mx` | hndm | - |
| `nl` | belgicapress, europeana_news | delpher |
| `no` | no_nb | - |
| `nz` | nz_digitalnz | paperspast |
| `pl` | anno, compgen_verlustlisten, ddb_zeitungsportal, digipress, dlibra_fulltext, epaveldas, europeana_news, kramerius, libraria, nekrasovka, nlr, periodika, polona | adressbuecher, gwar, jpress, lehmann, prlib, rusneb |
| `pt` | - | hemeroteca_lisboa |
| `ro` | moldavica | bcucluj, hungaricana |
| `rs` | dikda, pretraziva | hungaricana |
| `ru` | nekrasovka, nlr, periodika | adressbuecher, digar, gwar, prlib, rusneb |
| `se` | se_kb | - |
| `si` | dlib_si | - |
| `sk` | dikda, kramerius | hungaricana |
| `ua` | anno, libraria, nekrasovka, nlr | gwar, hungaricana, jpress, prlib, rusneb |
| `us` | contentdm_news, dlib_si, internet_archive, open_oni, udn, unt_newspapers | chronam |
| `world` | internet_archive, trove | delpher, gallica, paperspast |
| `za` | eggsa_newspapers | - |
<!-- /table -->

Portals without an adapter:

| Portal | Route | Notes |
|---|---|---|
| FBC `fbc.pionier.net.pl` | Browser/User; index by script in `digital-library-search` | One search over the Polish digital libraries; browser check at times. |
| RCIN `rcin.org.pl` | Script in `digital-library-search`, else Browser | Bot wall at times (seen Dec 2026): the script stops there; its other routes are `fbc_index` and `ia_texts`. |
| Other dLibra libraries (Zielona Góra, Szczecin, Academica …) | Script in `digital-library-search` | Same URL scheme everywhere (§3). |
| ZEFYS `zefys.staatsbibliothek-berlin.de` | Browser | Folded into the DDB newspaper portal: start there. |
| Compact Memory (Frankfurt) | Browser/User | German-Jewish periodicals. |
| RetroNews `retronews.fr` | Browser/User | Mostly paid; free search shows snippets. |
| Illinois Digital Newspaper Collections `idnc.library.illinois.edu` | User/Browser | 403 to scripts. |
| `pamyat-naroda.ru` | User | 403 to scripts; never via proxy. |
| Newspapers.com, GenealogyBank, MyHeritage, Findmypast, Ancestry | User | Paid; free search shows counts or snippets only. |
| Fulton History `fultonhistory.com` | User | NY State papers incl. Polish-American; clumsy search. |

- Much Czech material after 1900 is "reading room only" (DNNT labels) in `kramerius`.
- `nlr` tells which Russian titles and years exist, `nekrasovka` has the OCR text.
- Papers Past itself is walled; `nz_digitalnz` has the same articles to 1945.
- Old `web.nli.org.il/.../JPress` links are gone (410): use `jpress`.
- MBC Małopolska `mbc.malopolska.pl`: certificate expired 2026-12-22, so scripts cannot connect (checked Dec 2026). Use its own
  search box in a browser, after the certificate warning.

## 3. Recipes (exact URLs)

**Europeana newspapers API (tested, 200, JSON).** Metadata records; `europeana_news` searches the full text. Public demo key works but is rate limited; get a free key for
more.
```
https://api.europeana.eu/record/v2/search.json?wskey=api2demo&query=Kowalski&qf=collection:newspaper&rows=5
https://api.europeana.eu/record/v2/search.json?wskey=api2demo&query=Kowalski&qf=collection:newspaper&qf=YEAR%3A%5B1920+TO+1939%5D&rows=5
```
`totalResults` 1384 for "Kowalski"; 11 with the 1920-1939 filter (Łódź and Poznań issues). Each hit has
`title` (paper + date + issue number), `dataProvider`, `guid` (item page) and `edmIsShownAt` (host library page).
Many hits come from indexed text, not just titles. "Siedlce" gave 0: a real zero for that collection, not an error.
`scripts/newspaper_links.py --fetch` wraps this.

**Czech Kramerius Solr (tested, 200).** `https://kramerius5.nkp.cz/search/api/v5.0/search?q=Kowalski&rows=2&wt=json`
returns page-level documents (`PID`, `rok`, `parent_pid`); open the item at
`https://www.digitalniknihovna.cz/` (or the host's UI) by PID. Text may be withheld for rights reasons.

**dLibra hosts (URL scheme tested = 200; results render in a browser).**
`https://<host>/dlibra/results?q=<query>&action=SimpleSearchAction&type=-6&p=0`. Example:
`https://jbc.bj.uj.edu.pl/dlibra/results?q=Kowalski&action=SimpleSearchAction&type=-6&p=0`. Hosts: `digital-library-search`.

**Polona.** By script: `--portals polona`; it counts open items only, so a zero says nothing about protected (mostly later)
issues. In a browser: `https://polona.pl/search/?query=Kowalski+Siedlce&filters=public:1` (public-domain/open items only;
200, JS). Set the date facet and "Czasopisma/periodicals" type in the UI.

**FBC (all Polish dLibra at once).** `https://fbc.pionier.net.pl/search#/results?q=Kowalski` (200, JS).

**ANNO.** `https://anno.onb.ac.at/anno-suche#searchMode=simple&query=%22Kowalski%22&from=1` (hash URL, JS).
Browse a paper by date without searching: `https://anno.onb.ac.at/cgi-content/anno?aid=gwa` (200; `aid` is the
title code shown in each title's URL).

**Deutsches Zeitungsportal.** `https://www.deutsche-digitale-bibliothek.de/search/newspaper?query=Kowalski` (200).

**Compact Memory.** `https://sammlungen.ub.uni-frankfurt.de/cm/search/quick?query=Kowalski` (200).

**Estonia / Illinois (Veridian).** `https://dea.digar.ee/?a=q&r=1&results=1&txq=Kowalski&dafyq=1900&datyq=1910`;
`https://idnc.library.illinois.edu/?a=q&r=1&results=1&txq=Zgoda` (403 to curl; Veridian's standard URL form: not
verified in a browser).

**Gallica (browser).** `https://gallica.bnf.fr/services/engine/search/sru?operation=searchRetrieve&version=1.2&query=(gallica all "Narodowiec")`.
Add ` and dc.type all "fascicule"` for periodical issues. Polish emigrant press in France: `heritage.bnf.fr/france-pologne`
(200) lists Polish-language titles and what is on Gallica; the Polish Library in Paris has Narodowiec issues that
appear in Polish digital libraries (e.g. `pbc.uw.edu.pl`, robots.txt closed to scripts).

**Chronicling America (browser).** `https://www.loc.gov/collections/chronicling-america/?q=Kowalski&dates=1900/1910`.
Polish-language Chicago titles (Illinois Newspaper Project notes): Dziennik Chicagoski (sn83045747), Dziennik
narodowy (sn83045097), Telegraf (sn00062200), Zgoda and its women's/men's editions, Głos Polek (sn79007943).
Publication span is not the digitised span: open each title's page to see which issues exist. Dziennik
Związkowy 1908-17 is held by CRL (member libraries only).

**Trove / Papers Past / BNA / Delpher (browser, user).**
`https://trove.nla.gov.au/search/category/newspapers?keyword=Kowalski&dateFrom=1900-01-01&dateTo=1910-12-31`;
`https://paperspast.natlib.govt.nz/newspapers?query=Kowalski&start_date=01-01-1900&end_date=31-12-1910`;
`https://www.britishnewspaperarchive.co.uk/search/results/1900-1910?basicsearch=kowalski`;
`https://www.delpher.nl/nl/kranten/results?query=Kowalski&coll=ddd`. All are patterns from each site's own search
URLs, not testable from curl.

## 4. Search syntax (from portal help pages and use; verify on first query)

| Portal | Phrase | Wildcard | Proximity / other |
|---|---|---|---|
| dLibra (Polish libraries) | `"jan kowalski"` | `*` and `?` in full-text | AND/OR/NOT; no fuzzy; full-text is searched only if the item is OCR'd (check the "w treści" option) |
| Polona | quotes | limited | search "Wszystko" vs "Tekst" scope in the UI |
| ANNO | quotes | `*` | "Ähnlichkeit/fuzzy" toggle helps with Fraktur OCR |
| DDB newspapers | quotes | `*` | filter by title/place/date in the left column |
| Trove | quotes | `*` | `"word1 word2"~5` proximity; OCR text is user-correctable |
| Chronicling America / loc.gov | quotes | `*` | `"word1 word2"~5` proximity |
| Papers Past | quotes | `*` (min 3 letters) | |
| BNA / Delpher | quotes | `*` `?` | Delpher `"a b"~5` |
| Gallica | `gallica all "x"` | `*` | `dc.date`, `dc.title`, `dc.type` fields |
| Veridian (DIGAR, IDNC) | quotes | `*` | "any/all of the words" radio buttons |

## 5. Politeness

- One query per human decision; no looping a portal with name lists. Europeana demo key: stay under a few
  dozen requests per session.
- Never try to bypass Cloudflare, CAPTCHA or login. A bot-wall portal is a hand-off: numbered link, ask for
  a screenshot or the page citation.
- Don't download whole issues in bulk; save the one page you cite.
