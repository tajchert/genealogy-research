# Union index and open APIs for old books and articles

All facts below were checked live in Dec 2026. Numbers are result counts from those checks. Send a plain User-Agent and wait
1 s between requests to one host. "Wall" means a browser-check page: report it, give the user the link, never solve it.

| Adapter | What it searches | OCR text | Best for | 4 requests at once |
|---|---|---|---|---|
| `fbc_index` | 8.69 M objects of Polish digital libraries | no, metadata only | which library has what on a place | fine, 0.1-0.2 s |
| `ia_texts` | Internet Archive, incl. 1.09 M copies from Polish libraries | yes | full text, also of walled libraries | no: slow and errors |
| `crispa` | University of Warsaw Library | yes | Warsaw press, books, prints | no: 19-30 s each |
| `bibliotekanauki` | Polish scholarly journals and books | yes | modern articles on places, families, parishes | fine, 0.2 s |
| `bn_bibs` | National Library catalogue and bibliography | no, records only | articles inside periodicals, postcards, death notices | fine, 0.15 s |

## FBC index (`fbc_index`)
Reachable by script: `https://fbc.pionier.net.pl/index/select` (Solr, JSON), without a check. The web pages and
`/index/schema` show a browser check; `/robots.txt` sometimes does too, so `--robots strict` may leave FBC out (checked Dec 2026).

```bash
curl -G 'https://fbc.pionier.net.pl/index/select' --data-urlencode 'q="księga adresowa" AND (Siedlce OR Lublin)' \
  --data-urlencode 'fq=single_date:[1900-01-01T00:00:00Z TO 1939-12-31T23:59:59Z]' -d wt=json -d rows=5
# libraries that have something on a place, largest first
curl -G 'https://fbc.pionier.net.pl/index/select' -d q=Siedlce -d wt=json -d rows=0 -d facet=true \
  -d facet.field=europeana_dataProvider -d facet.mincount=1
```

- **Metadata only.** A person is found only when named in a title or description. Pick libraries and titles here, then
  search the OCR in the library itself.
- **Write every AND.** The default is AND, but one OR switches it off: `"księga adresowa" (Siedlce OR Lublin)` gives
  245,335 results, with the AND written out 6. The adapter does this for its own queries.
- Works: phrases, `NOT`/`-`, `*`, `?`, `~1` (fuzzy), `"a b"~3` (near). Accents and case are ignored.
- Surnames are stemmed (Kowalski = Kowalskiego, 95,959), place names only partly (Siedlce 9,007, Siedlcach 7,385): give the
  forms as an OR group.
- `rows` above 99 silently becomes 20; page with `start`. `cursorMark` is ignored.
- Dates: day precision, but objects dated by year count as 1 January, and 2.2 M objects have no date (1.9 M of them in
  Polona). Any date filter drops the undated ones.
- Types (`tech_type`): czasopismo 5.1 M, artykuł 1.2 M, książka 660 k. Newspapers cannot be told from other periodicals.
  Death notices, calendars and address books are often "dokument życia społecznego" (type `other`).
- **Stale.** Nothing after May 2025. Newest object per library: Jagiellońska 2021-03, WBC Poznań 2022-09, Śląska 2023-01,
  Polona 2023-04, RCIN 2024-03, KPBC 2024-06; Podkarpacka, Radomska and Świętokrzyska 2018. No hit does not mean the
  library lacks it.
- Old Polona addresses (`polona.pl/item/<number>`) in the index sometimes give 404: search Polona by title instead.

## Internet Archive (`ia_texts`)
Reachable by script, no key. The collection `polishpublicdomain` has 1,094,631 items copied with OCR from Polish libraries:
Jagiellońska 812,000, Łódź regional 93,000, KPBC 65,000, Pomorska 34,000, RCIN 23,000, KUL 20,000, Elbląg 18,500,
UMCS 13,000, Dolnośląska 11,000. None were found from Śląska, WBC Poznań, Małopolska, Mazowsze or Polona.

**Read a scan whose library shows a wall** (Jagiellońska, KPBC): look its dLibra address up in the archive.
`ia_texts.find_copy(http, library_url)` does both steps. The address there has no `www`; UMCS uses `http`.

```bash
curl -G 'https://archive.org/advancedsearch.php' -d rows=2 -d output=json -d 'fl[]=identifier' \
  --data-urlencode 'q=original_url:"https://jbc.bj.uj.edu.pl/dlibra/doccontent?id=533121"'
curl 'https://archive.org/metadata/jbc.bj.uj.edu.pl.NDIGCZAS027002_81063687/files'   # *_djvu.txt = OCR, *.pdf = scan
# issues of one title in one year (metadata)
curl -G 'https://archive.org/advancedsearch.php' -d rows=50 -d output=json -d 'fl[]=identifier' -d 'fl[]=title' \
  --data-urlencode 'q=collection:polishpublicdomain AND title:"Lubelski Dziennik Wojewódzki" AND date:[1935-01-01 TO 1935-12-31]'
# full text
curl -G 'https://archive.org/services/search/beta/page_production/' -d service_backend=fts -d page_type=search_results \
  -d hits_per_page=5 -d page=1 -d aggregations=false \
  --data-urlencode 'user_query="Kowalski" AND "Siedlce" AND language:(Polish OR pol) AND year:[1900 TO 1939]'
```

- Ask for both language codes: Siedlce has 214 results with `Polish`, 18,078 with `pol`.
- No Polish stemming: give name forms as an OR group. Accents are ignored.
- `year:` drops items without a year, among them many official gazettes. Run once without years too.
- Common words take 10-20 s, and many such requests fail at once with "HTTP 502" (inside a 200 or a 400 answer). The same
  request keeps failing; a small change, such as another `hits_per_page`, usually works. The adapter does this, up to 5 tries.

## CRISPA, University of Warsaw (`crispa`)
Reachable by script; needs `Accept: application/json`. robots.txt disallows only the PDF display and data download.

```bash
curl -G 'https://crispa.uw.edu.pl/api/search/object/text' -H 'Accept: application/json' \
  --data-urlencode 'phrase="Jan Kowalski"' -d page=0 -d size=5 -d sampled=false
curl 'https://crispa.uw.edu.pl/api/object/248070/text'        # OCR of the whole object, with page numbers
curl 'https://crispa.uw.edu.pl/api/dlibra/edition/ID'         # old e-bUW edition number -> CRISPA object
```

- One phrase per query. Bare words are ORed, and two phrases are read as one. Words are stemmed (Kowalski finds
  Kowalskiego); accents matter. Totals stop at 10,000.
- No year filter for text search. The adapter reads the first 150 hits and filters them, so with a common phrase it can
  miss years: add a rarer word to the phrase, or use Polona.
- Phrases take under 1 s, common single words 7-30 s. Send one request at a time.

## Biblioteka Nauki (`bibliotekanauki`)
Reachable by script (JSON POST); robots.txt disallows only the `/search` pages.

```bash
curl 'https://bibliotekanauki.pl/api/search' -H 'Content-Type: application/json' -d '{"searchCriteria":
  {"generalSearchString":"\"Siedlce\" \"Łuków\"","openResources":false,"publicationTypes":[],"researchDataLink":false},
  "paginationCriteria":{"pageNumber":1,"pageSize":5,
  "sortingCriteria":{"fieldName":"score","direction":"DESC"}}}'
```

- Quote every word to AND them: quoted Siedlce Łuków 333, bare 8,454. `-word` excludes; no wildcard or OR group.
- Searches the full text of articles, with stemming. PDF: `https://bibliotekanauki.pl/articles/<id>.pdf`.
- The years are publication years of modern journals, not the period an article is about.
- Harvesting: `https://bibliotekanauki.pl/api/oai/articles?verb=Identify` (OAI-PMH).

## National Library records (`bn_bibs`)
Reachable by script, CC0 data. It stands in for OMNIS and katalogi.bn.org.pl, whose search pages robots.txt disallows.

```bash
curl -G 'https://data.bn.org.pl/api/institutions/bibs.json' -d limit=20 -d boolean=true -d subjectPlace=Siedlce \
  --data-urlencode 'kind=artykuł'                    # or: 'publicationYear=1929|1930'
```

- Parameters are ANDed. With `boolean=true`, `|`, `-`, `( )` and `*` work inside a value (but not `|` in `kind`).
- Words are matched as written: Łuków is not Lukow. Family headings exist: `subject=Kowalscy (rodzina)`.
- Records only. For an article, the host periodical and page are in MARC 773; find that issue in Polona or FBC.
- No total count; results come in record order. Weak for old newspaper titles.

## Polona: books and other printed material (`polona`)
The adapter's library mode searches the scanned text of books too (checked Dec 2026). For Siedlce: "Książki" 8,618 pages,
periodicals and press 62,910, "Druki ulotne" 989, "Rękopisy" 122 (POST to
`https://polona.pl/api/search-service/fulltext/polona/fulltext/0/3?query=Siedlce&sort=RELEVANCE` with the category filter).
Early printed books, maps and "dokumenty życia społecznego" gave 0 in full text: search those by metadata.

## Not automated
- **RCIN** (rcin.org.pl): institutes of the Polish Academy of Sciences. No adapter of its own: `dlibra` asks it and
  stops at the bot wall, which comes at times (home page and OAI, Dec 2026); robots.txt disallows results for `*`. Then use
  `fbc_index` with provider "Repozytorium Cyfrowe Instytutów Naukowych" (249,717, to March 2024), `ia_texts`, or a browser.
- **Czasopisma PAN** (journals.pan.pl): wall or timeout. FBC has 33,977 records (to December 2021); else a browser.
- **BazHum** (bazhum.muzhp.pl): contents and PDFs of humanities journals. No API found, robots.txt disallows search results.
  User opens it and browses by journal; many of the same articles are in Biblioteka Nauki.
- **Academica** (academica.edu.pl): National Library lending service. No API seen, requests timed out: browser only.
- **Wolne Lektury** (wolnelektury.pl): open `/api/books/` lists literary classics but ignores search words. Little use here.
- **Polska Bibliografia Regionalna**: bibliografiaregionalna.pl did not resolve and no API was found. Ask the user to open the
  regional bibliography on the voivodeship library's site; `bn_bibs` with a place covers part of it.
- **Google Books**: the API answers HTTP 429 without a key. Give the user a link (not tested):
  `https://www.google.com/search?tbm=bks&q="Jan+Kowalski"+Siedlce`.
