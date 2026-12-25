# dLibra: what the servers answer

Proved with live requests, checked Dec 2026. The code is `scripts/dlibra_client.py`; read this when a library stops
answering, or for a search the scripts don't offer. Contents: overview, dLibra 7, dLibra 6, dLibra 5, reading the
text, page pictures, Polona objects, OAI-PMH, load and walls.

## Overview

| | dLibra 7 | dLibra 6 | dLibra 5 |
|---|---|---|---|
| Recognise it | `POST /graphql` answers JSON | `/dlibra/results?q=` returns HTML with `objectbox` | `/dlibra/results?action=SearchAction` |
| Search | GraphQL, several queries per request | HTML results page | HTML, two requests in one session |
| Scanned text searched | yes (`type=-6`), with a snippet | yes (`type=-6`), no snippet | yes (`queryType=-1`), no snippet |
| `AND OR NOT ( )`, `"phrase"`, `"a b"~5`, `Kowalsk*`, `Kowalski~1` | yes | yes | yes |
| Type, language filter | yes | yes | no |
| Date filter | yes, to the day | only some hosts (dbc, wbc) | no |
| Title filter | yes | yes | no: the client checks the first 45 hits |
| Page of the hit | no: read the file | no: read the file | no: read the file |

Matching is stemmed on dLibra 7 and 6: Kowalski also finds Kowalskiego and Kowalska. **dLibra 5 does not stem** (four hosts:
Kowalski 1,821, Kowalskiego without Kowalski another 249 in `stalowa_wola`): write `(Kowalski OR Kowalskiego)`. The client
does this itself only for a name searched close together (`"Jan Kowalski"~3`, which `--name` uses). A filter the library lacks is checked by the client
on the hits; `not_checked` in a hit names what could not be decided.

## dLibra 7: GraphQL

Tried on jbc.bj.uj.edu.pl, pbc.gda.pl, bibliotekacyfrowa.pl, kpbc.umk.pl, zbc.ksiaznica.szczecin.pl.

```bash
curl -s https://jbc.bj.uj.edu.pl/graphql -H 'Content-Type: application/json' -d '{"query":
 "query($r:RequestInput){components(requestInput:$r){searchResults{totalResultsCount searchResults{elementId publicationId contentHighlight T:attributeValues(rdfName:\"Title\") D:attributeValues(rdfName:\"Date\")}}}}",
 "variables":{"r":{"page":"results","language":"pl","params":[{"name":"q","value":"Kowalski"},
  {"name":"action","value":"SimpleSearchAction"},{"name":"type","value":"-6"},{"name":"p","value":"0"},{"name":"ipp","value":"5"},
  {"name":"qf1","value":"Type:czasopismo"},{"name":"qf2","value":"Date_range:19000101~19391231"}]}}}'
```

- `type`: `-6` everywhere, `-2` descriptions, `-1` text only. `-5` ignores the query.
- `ipp` up to 500 was accepted; `p` counts from 0.
- Several queries in one request: aliases `a0:components(requestInput:$r0){...} a1:...`. Nine took 1.3 s. A query the
  server refuses comes back as null and the others still answer.
- Filters `qf1`, `qf2`, ...: the same field twice means OR, different fields mean AND.
  - `Date_range:19000101~19391231`; open ends `~19141231` and `19000101~` work.
  - `Language:pol` (ISO 639-2).
  - `root_id:<id>`: one newspaper title (Gazeta Lwowska in JBC is 152129).
  - `Type:<the library's own name>`; names differ ("czasopismo", "czasopisma"). bibliotekacyfrowa.pl uses `DetailedType`.
- Names of types and date fields: ask `searchFilter{facetItems{fieldName values{value}} rangeFacets{fieldName}}` along
  with a real query (0.2-0.7 s). With `q=*` JBC needs 14-16 s.
- **The date filter drops every object without a date field.** In pbc.gda.pl whole newspapers have none ("Głos
  Wybrzeża, 1950.02.20 nr 51"). The client also reads the first 100 hits of the undated query and keeps those whose
  title has a fitting year (`date_from_title`). zbc.ksiaznica.szczecin.pl has no date filter at all.
- Title words: `action=AdvancedSearchAction&type=-3&val1=q:<query>&val2=AND:Title:"Gazeta Lwowska"`; several titles as
  `Title:("Gazeta Lwowska" OR Czas)`. Title words are stemmed too: Czas also gives Czasopismo. `Title:` inside `q`
  finds nothing.
- Sorting is by text (`sf=Date`, ascending only), so it isn't offered.
- One object: page `publication` with the parameter `id` = edition id gives `publicationPage{metadata ...}`; its files:
  page `graphql`, `contentFiles{filesTreeJson(editionId:"171316")}`.
- Every match inside one object: page `graphql`,
  `contentSearch{contentSearchHighligts(editionId:"171316",search:"<base64 of results?q=Kowalski&action=SimpleSearchAction&type=-6&p=0>")}`
  (the misspelling is theirs). Snippets only, without page numbers.

## dLibra 6: results page

Tried on pbc.biaman.pl, dbc.wroc.pl, cybra.lodz.pl, sbc.nowysacz.pl, www.wbc.poznan.pl.

```
https://dbc.wroc.pl/dlibra/results?q=Kowalski&action=SimpleSearchAction&type=-6&p=0&ipp=50&qf1=Type:czasopismo&qf2=Language:pol
https://sbc.nowysacz.pl/dlibra/results?action=AdvancedSearchAction&type=-3&cont=Kowalski&val1=Title:Gazeta&p=0
```

- `type` and `qf` as in dLibra 7. `Date_range` works only where the page has `data-field="Date_range_values"` (dbc; wbc
  calls it `CreationPublicationDate_range`), not on biaman, cybra and nowysacz: there the client filters 200 hits.
- Type filters work even where the page lists no types (biaman). The client then uses the types seen in the first hits
  plus the usual names.
- Title: `cont` holds the words for the text, `val1=Title:...` has **no** `AND:` before it. A date in `val` gives 0.
- Item page: `/dlibra/publication/edition/<id>` with Dublin Core `<meta name="DC.title">` tags.

## dLibra 5: a session first

Tried on eight hosts, among them dlibra.mbpkk.pl, dlibra.bmino.pl, cyfrowa.biblioteka.zamosc.pl and pbc.przemysl.pl.
The first request stores the search in the session and the second one shows it. Without the first the answer is
HTTP 500.

```bash
U='http://cyfrowa.biblioteka.zamosc.pl/dlibra/results?action=SearchAction&queryType=-1&query=Kowalski&dirids=1'
curl -s -c jar "$U&skipSearch=true" -o /dev/null; sleep 1; curl -s -b jar "$U&skipSearch=false" | grep 'var total'
```

- Use a new session for every query: an old one shows the previous results.
- `queryType`: `-1` text, `-2` descriptions, `-3` both, but newspaper issues are folded into groups.
- 15 results a page; next page `&search:pageindex=1` in the same session. The client reads up to 3 pages.
- Results show no date and no type. The client uses a year in the title; otherwise the hit is `not_checked`.
- Item page: `/dlibra/docmetadata?id=<edition id>`, with Dublin Core `<meta>` tags. dlibra.bmino.pl writes dates as `17.9.1902`.

## Reading the text

- `/Content/<edition id>/` redirects to the main file in all three generations; `?format_id=N` picks another format.
- **Never `/Content/<id>/download` or `/Content/<id>/zip`**: robots.txt closes both (jbc, bc.radom.pl, sbc.nowysacz.pl). The
  viewer's download button leads there; the client refuses such links.
- A `/publication/<id>` link is not an edition. The client opens the page and takes its only edition, or lists the ids.
- `editionAccessType` (dLibra 7) other than `AVAILABLE` means the library limits access; `item` shows it. No limited object
  was met in the checks.
- A ZIP is unpacked: its PDF files, else its DjVu files, in number order.
- `[scan N]` is the position in the object, not the printed page number.
- One file per page: 40 pages a run (`--max-pages`); two failures in a row end the run, and what was read is kept. The line
  "Searched pages 1-40 of N only" names the gap and the `--pages` to ask next. Files stay in the cache folder.
- PDF with a text layer: `pdftotext`. DjVu: `djvutxt` (one file, or one file per page in dLibra 7).
- A DjVu page may refer to shared files that are missing, and `djvutxt` then refuses it. Keeping only the `INFO` and
  `TXTz`/`TXTa` parts of the file makes it readable (pbc.gda.pl 46626); the client does that.
- OCR may put gaps between letters ("K o w alski"). `text(..., find=...)` tries the exact word, then the word with gaps.
- Proved: jbc 171316, pbc.gda 46626 (7), pbc.biaman 6277, sbc.nowysacz 1488, dbc 19899 (6), dlibra.mbpkk 77,
  dlibra.bmino 372211849 (5). Pictures only, no text: kpbc 92131.

## Page pictures

`page <link> N` saves one PNG or JPG per page through the same `/Content/<edition id>/` route.

- PDF: `pdftoppm -r 300`, not `pdfimages`: a page is often a blurred colour layer plus a sharp mask, and neither is readable alone.
- DjVu: `ddjvu`. A one-page file may name shared files (`INCL` chunks); they lie in the same folder and are fetched too.
- Under 1000 px across there is a warning: look for a better scan before reading a name.
- Tried: jbc 171316 (DjVu, 2568 x 3478 px), sbc.nowysacz 1488 (PDF, 1347 x 2312 px).

## Polona objects

- `?page=` in a link counts from 0, scans from 1: `?page=6` is `[scan 7]`.
- Page list: `https://polona.pl/api/search-service/search/iiif/<object id>/manifest.json` (IIIF 3; the client reads IIIF 2
  too). A canvas label is the printed page. Full size: `<image>/full/max/0/default.jpg` (3013 x 4053 px).
- Text: the text search can't be limited to an object. The client limits it to the title and keeps the object's own hits; `*`
  lists every page with text. `(a OR b)` next to other words is refused: give each combination its own `--find`.
- polona.pl has no robots.txt: the address answers with the site's own page.

## OAI-PMH

`<host>/dlibra/oai-pmh-repository.xml`, the same in all generations. It lists records; it doesn't search.

```
https://sbc.nowysacz.pl/dlibra/oai-pmh-repository.xml?verb=ListRecords&metadataPrefix=oai_dc&from=2024-01-01
https://sbc.nowysacz.pl/dlibra/oai-pmh-repository.xml?verb=ListMetadataFormats
```

- 20 records or 50 identifiers a page, 1-4 s each; go on with `resumptionToken`. `from`/`until` are the dates a record
  **changed**, not issue dates. Collections are `set`s.
- Identifiers are `oai:<repositoryIdentifier>:<edition id>`; the repository part can be an old IP address (przemysl).
- A whole library is long: 128 437 records in bibliotekacyfrowa.pl are over 6 400 requests. Use sets and dates.

## Load and walls

- One request a second to a host, hosts in parallel. Four small requests at once were answered normally by jbc,
  pbc.gda, bibliotekacyfrowa.pl, biaman and cybra, and slowly by dbc (0.2 s became 6.9 s).
- dbc and wbc now and then, and JBC's OAI after a few requests, show "High Load - Verifying Browser". That is a wall:
  the script stops and gives the link. Try again later or open it yourself.
- kpbc.umk.pl and fbc.pionier.net.pl show a browser check on their web pages, while the search API is open without one: GraphQL
  and OAI-PMH at kpbc, Solr at fbc. The scripts ask only the API; links to the pages are for the user to open.
- Cloudflare (dlibra.mbpkk.pl) adds a script, `challenge-platform/scripts/jsd`, to normal result pages. That is not a wall, and
  `portal_common.detect_wall` does not take it for one.
- An error page can come with HTTP 200; the client does not keep it in the cache.
- Links in an answer (`externalContent`, redirects) are followed only over http(s) to the library's own host or to another
  registry library open to scripts. Others are given as `external_link` for the user to open.
- Many hosts disallow `/dlibra/results` in robots.txt for every robot; `--robots strict` then skips dLibra 6.
