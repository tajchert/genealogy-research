# Portals: tool routing and search recipes

Contents: 1. How to read the status columns · 2. Tool-routing table · 3. Recipes with exact URLs
(tested vs documented) · 4. Search syntax per portal · 5. Politeness

Browser and plain HTTP observations are from Dec 2026. For scripted queries, start with
`newspaper_search.py --list` for the installed adapters and their requirements. A JavaScript shell from
the public search page says nothing about whether a documented API or the page image works.

## 1. Reading the table

- **curl**: HTTP status a plain client got. `200` = answers; `403/challenge` = bot wall (Cloudflare etc.);
  `dead` = no connection in 12 s (could be the sandbox, not the site: say "unverified" in reports);
  `401` = needs an API key.
- **Route**: Script (bundled adapter), Browser (interactive site), User (manual handoff). Log which
  route failed. A challenge ends automated use of that route. Use the one-click handoff for a wall.

## 2. Tool-routing table

| Portal | curl | Route | Notes |
|---|---|---|---|
| Polona `polona.pl` | 200 (JS app) | Script (`polona`), Browser | API full-text/OCR search. Hits identify a scan and include a IIIF manifest (§3). |
| FBC `fbc.pionier.net.pl` | 200 (JS app) | Browser/User | Federated catalogue hits link to the host library. The bundled FBC adapter handles photos. |
| dLibra hosts (JBC `jbc.bj.uj.edu.pl`, MBC Mazowsze `mbc.cyfrowemazowsze.pl`, ŚBC `sbc.org.pl`, WBC `wbc.poznan.pl`, Pomorska `pbc.gda.pl`, Lublin `bc.wbp.lublin.pl`, RCIN `rcin.org.pl`, Podkarpacka `pbc.rzeszow.pl`, Zielona Góra `zbc.uz.zgora.pl`, Szczecin `zbc.ksiaznica.szczecin.pl`, Academica `academica.edu.pl`, UW `pbc.uw.edu.pl`) | 200 | Script (`dlibra_fulltext`) for supported hosts, Browser/User elsewhere | See `automation-east.md` for the adapter's library list and partial coverage. MBC Małopolska `mbc.malopolska.pl` uses its own search box. |
| ANNO `anno.onb.ac.at` | 200 (JS app) | Script (`anno`), User for restricted reader pages | Search REST API and page snippets for Austrian, Galician and Bukovinian press. |
| Deutsches Zeitungsportal (DDB) | 200 (page loads) | Script (`ddb_zeitungsportal`) | The adapter queries the public Solr index. |
| ZEFYS `zefys.staatsbibliothek-berlin.de` | 200 root, subpages 404 | Browser | Folded into the DDB newspaper portal: start at DDB. |
| Compact Memory (Frankfurt) | 200 | Browser/User | German-Jewish periodicals. |
| Czech `digitalniknihovna.cz`, `ndk.cz`, Kramerius hosts | 200 (JS) | Script (`kramerius`), Browser | Solr (§3). Much post-1900 material is "reading room only" (DNNT labels). |
| Lithuania `epaveldas.lt` | 200 (JS) | Script (`epaveldas`), Browser | Search API returns item-level hits. |
| Latvia `periodika.lv` | 200 (JS) | Script with Playwright (`periodika`), Browser | |
| Estonia `dea.digar.ee` | 403 | User/Browser | Veridian system; works in a normal browser. |
| Ukraine `libraria.ua` | 200 | Script (`libraria`), Browser | Article hits include snippets and page links. |
| Russia: NLR catalogue `primo.nlr.ru`, Nekrasovka `electro.nekrasovka.ru` | 200 (Dec 2026) | **Script** (`nlr`, `nekrasovka`) | See `automation-ru.md`. NLR gives catalogue records (which titles/years exist), Nekrasovka gives OCR. |
| Russia: `prlib.ru`, `rusneb.ru`, `gwar.mil.ru`, `pamyat-naroda.ru` | JS check / 403 VPN page / TLS stall / 403 (Dec 2026) | User | Geoblocked or challenged; one-click links only, never via proxy. |
| CompGen Verlustlisten `des.genealogy.net` | 200 (Dec 2026) | **Script** (`compgen_verlustlisten`) | Prussian WWI loss lists. See `automation-de-at.md`. |
| CompGen Adressbücher `adressbuecher.genealogy.net` | 200, but robots.txt `Disallow: /` (Dec 2026) | User (`adressbuecher` prints the link; runs with `--robots ignore`) | German city address books; robots.txt closes the whole site to automated clients. |
| DigiPress (BSB) `digipress.digitale-sammlungen.de` | 200 (Dec 2026) | **Script** (`digipress`) | Bavarian and other German papers, full text. |
| Lehmann (Wienbibliothek), Hungaricana | proof-of-work page / 403 (Dec 2026) | User | Vienna address books 1859–1942; Hungarian archives and libraries. |
| Gallica `gallica.bnf.fr` | 403 Cloudflare (SRU too) | User/Browser | The SRU API is fine in a browser; scripts get the challenge page. |
| RetroNews `retronews.fr` | 200 (JS) | Browser/User | Mostly paid subscription; free search results show snippets. |
| Chronicling America | `chroniclingamerica.loc.gov` redirects to `loc.gov`; `loc.gov` 403 Cloudflare to curl | User/Browser | The JSON API (`?fo=json`) is also challenged. |
| Illinois Digital Newspaper Collections `idnc.library.illinois.edu` | 403 | User/Browser | Veridian system. |
| Canadiana `canadiana.ca` | 200 (JS) | Browser/User | |
| Trove `trove.nla.gov.au` | 200 (JS); API v3 `api.trove.nla.gov.au/v3/result` 401 | Browser/User | API needs a free key (user registers). |
| Papers Past | 200 but "Making sure you're not a bot" page to curl | User/Browser | |
| British Newspaper Archive | 403 | User | Search free, reading pages paid. |
| Delpher, `jsru.kb.nl`, `resolver.kb.nl` | robots.txt closes the hosts to automated clients (Dec 2026) | User (`delpher` prints the link; runs with `--robots ignore`) | The adapter uses SRU. |
| Belgicapress `belgicapress.be` | UI timed out | Script (`belgicapress`) | Search endpoint returns counts by title. |
| Hemeroteca Digital Brasileira `bndigital.bn.gov.br/hemeroteca-digital/` | 403 | User/Browser | |
| JPress / NLI `nli.org.il/en/newspapers/` | 403 | User/Browser | Old `web.nli.org.il/.../JPress` links are gone (410). |
| Europeana | 200; API 200 | Script (`europeana_news`) | Federated newspaper search (§3). |
| Newspapers.com, GenealogyBank, MyHeritage, Findmypast, Ancestry | 200/403 | User only | Paid; free search shows counts or snippets only. |
| Fulton History `fultonhistory.com` | 200 | User | NY State papers incl. Polish-American; Google-style search, clumsy. |

## 3. Recipes (exact URLs)

**Europeana newspapers API (tested, 200, JSON).** Public demo key works but is rate limited; get a free key for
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
`https://jbc.bj.uj.edu.pl/dlibra/results?q=Kowalski&action=SimpleSearchAction&type=-6&p=0`. Hosts: see §2.

**Polona.** For OCR hits, run `newspaper_search.py --name "Jan Kowalski" --portals polona --json hits.jsonl`.
Each hit's `iiif_manifest` identifies the issue and `extra.pageIndex` is the zero-based scan index.
For an open issue, use the matching canvas's advertised image URL to save and read the complete page.
Check the page heading and printed number, especially when covers or supplements offset the scan index.
The manual search is `https://polona.pl/search/?query=Kowalski+Siedlce&filters=public:1`.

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
appear in Polish digital libraries (e.g. `pbc.uw.edu.pl`).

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
