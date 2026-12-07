# Automation: Russia (Russian-empire newspapers, calendars, gubernia vedomosti)

Contents: portals table, per-portal notes, walls, routing for pamyatnye knizhki / adres-kalendari / gubernskie
vedomosti (Siedlce, Lublin, Warsaw first), pre-1918 orthography, WWII rows (manual only).

Adapters in `scripts/portals/`, run by `newspaper_search.py` (`--portals id,id`; `--list` shows each portal's
`needs`). Every site status below was checked Dec 2026. Hits carry a link; `fetch_text` (where present) returns
the OCR of the hit page and is used by `--fetch-text N`. Politeness: 1 s between requests per host, retries
10/30/60 s, responses cached 7 days. Geoblocks and JavaScript checks count as walls: no proxy, VPN, header trick or
challenge solving. The adapter raises a wall error with the one-click URL and the user opens it in their own browser.

## Table

| id | needs | what works | speed | manual URL (the user opens it) |
|---|---|---|---|---|
| `nekrasovka` | api | Elektronekrasovka (Moscow): OCR full text of Russian/Soviet newspapers, journals and books 1564-2017, one hit per page; `fetch_text` = page OCR | 0.3-1.5 s | `https://electro.nekrasovka.ru/books?query={q}&order=book_create,desc&page=1` |
| `nlr` | api | NLR catalogue (Primo, St Petersburg): which titles and years exist and their call numbers; records only, no OCR | 0.3-1 s | `https://primo.nlr.ru/primo-explore/search?query=any,contains,{q}&tab=default_tab&search_scope=default_scope&vid=07NLR_VU1&lang=ru_RU` |
| `prlib` | manual | none (JavaScript security check before every search) | - | `https://www.prlib.ru/search?key={q}` |
| `rusneb` | manual | none (403 "turn off the VPN" geoblock) | - | `https://rusneb.ru/search/?q={q}` |
| `gwar` | manual | none (TLS handshake stalls outside Russia) | - | `https://gwar.mil.ru/heroes/?last_name={q}` |

The prlib and gwar URL patterns could not be verified from here (the sites are walled); rusneb's is the
documented search path. If one lands on a blank form, tell the user to type the name into the site's own box.

## nekrasovka

- JSON API behind the React SPA: `POST https://api.electro.nekrasovka.ru/api/search/books`, found by logging the
  SPA's XHR. Body: `query`, `filter` (`dates` `[from, to]` in whole years, `languages` ISO 639-2), `order`, `limit`,
  `offset`. `fetch_text`: `GET /api/books/<id>/pages?limit=1&offset=<page-1>` (HTML with `<br />`, cleaned).
- Proved by count comparison on "Седлец" (227 hits): `date_year` (1900-1939: 23), `wildcard` (`Седле*` 3657, a
  prefix match), `sort` (`book_year` asc/desc; the default order is "date added", no relevance order),
  `language` (`Варшава` pol 2, eng 21, ukr 5).
- Not supported, so post-filtered: phrase, AND/OR/NOT, group, near. All words are ANDed (`Седлец Варшава` 3), quotes
  change nothing, operators are read as words and give 0 hits. Other sort types answer HTTP 500.
- No OR, so an any-group of forms with no shared stem (`Львов / Лемберг / Лвів`) is fanned out: one request per form,
  at most 4, merged round-robin and de-duplicated. A null OCR text is empty text; an unexpected response shape is a
  FetchError (reported per portal, never a crash).
- Holdings are mostly Moscow and Soviet-era titles. For the Warsaw gubernia only one issue of "Варшавский
  дневник" (1901) was found; Siedlce and Lublin vedomosti and calendars are not here.

## nlr

- Two plain GETs, no cookie: `/primo_library/libweb/webservices/rest/v1/guestJwt/07NLR?isGuest=true&lang=ru_RU&viewId=07NLR_VU1`
  returns an anonymous token (the one every visitor gets), then `.../primo-explore/v1/pnxs` with
  `Authorization: Bearer <token>`. `viewId` is required (without it: HTTP 500).
  The token URL carries a 12-hour cache bucket `t=`; with `--offline` and `--record` it is fixed at `t=0`, so a recorded
  fixture replays on any day.
- Proved on "Седлец" (496 records): `phrase` (`"Седлец Варшава"` 86 -> 1), `boolean` OR (2163), `group`, `not`
  (`NOT` works, `AND NOT` gives 0), `wildcard` (`Седлецк*` 3707), `date_year` (facet
  `facet_searchcreationdate,exact,[1900 TO 1917]`: 142), `title` (`;title,contains,календарь`: 32), `language`
  (`facet_lang`), `sort` (`date` / `dateAsc`). Not supported: near, fuzzy.
- `q=...;sdate,between,...` answers 500, so years go through the facet. `1900|,|1917` is OR of two years, not a range.
- A hit is a catalogue record (kind `other`; `extra.type` book, newspaper, book_multivolume ...). The title and
  call number say where to look; digitisation is not implied. Use it to learn what exists, then open the title on
  the host portal.

## Routing: pamyatnye knizhki, adres-kalendari, gubernskie vedomosti

Siedlce was the seat of the Siedlce gubernia (created 1867) of the Kingdom of Poland (Privislinsky krai). Its vedomosti
and calendars are catalogued in St Petersburg; nearby gubernias are Lublin and Warsaw. Check these first.
NLR holdings verified Dec 2026 (title query on the catalogue; `nlr` adapter, `titles=[...]`):

| What | Years in NLR | NLR record ids |
|---|---|---|
| Седлецкие губернские ведомости | 1867 (7 Jan) - 1913 (24 Aug) | 07NLR_LMS010312882, 07NLR_LMS010965881 |
| Люблинские губернские ведомости | 1869 - 1915 | 07NLR_LMS010963910, 07NLR_LMS010311159 |
| Варшавские губернские ведомости | 1867 - 1915 | 07NLR_LMS010308985, 07NLR_LMS010961310 |
| Седлецкая губерния: Памятная книжка и адрес-календарь | 1875 - 1913 (about 40 records, volumes e.g. 1897, 1899, 1907) | multivolume 1875-1913 |
| Памятная книжка Люблинской губернии | 1869 - 1914 (about 39 records, e.g. 1873, 1884, 1900, 1905) | 07NLR_LMS004676508 |

A title search for a Warsaw gubernia calendar or an "адрес-календарь Привислинского края" returned 0 records;
that is "not found in the catalogue under that title", not proof that none exists.

- Where the digital copies are: **not found / unverified.** The NLR records show that the volumes exist, not that
  they are online. Polona and dLibra (via `newspaper_search.py`) found no "Седлецкие губернские ведомости". Give the
  user NLR, rusneb and prlib manual links for the title, and suggest Polish libraries (Polona, Mazowiecka,
  UMCS Lublin) for the Polish-language official gazettes of the Kingdom; say so in the report instead of guessing.
- What these sources hold for a family: the vedomosti carry official appointments, vacancies, auctions and
  notices; the pamyatnye knizhki and adres-kalendari list officials, clergy and teachers by name. The yearly volume
  for the year before the event is the one to read. Ordinary townspeople seldom appear in either.
- Which title: Siedlce town (Седлец, also Седльце, Сѣдлецъ) belongs to the Siedlce gubernia from 1867; towns of the
  Lublin and Warsaw gubernias go to the Lublin and Warsaw titles. Check the year: borders changed over time.

## Pre-1918 orthography

The reform of 1917-18 dropped ѣ (yat), і (i), ѳ, ѵ and the hard sign ъ after a final consonant. OCR keeps the
old spelling, so search both forms: Elektronekrasovka "Сѣдлецъ" 36 hits, "Седлец" 227, "Седльце" 16; NLR "Сѣдлецъ"
238 records vs "Седлец" 496 (catalogue titles are modern, descriptions are not). Use `Седле*` for the stem, and
`any=[["Седлец","Сѣдлецъ","Седльце"]]` in the advanced query. Surnames: a final -ъ after a consonant, ѣ and і in the
stem ("Бѣлявскій" for "Белявский"). Non-Cyrillic names from Poland appear transliterated, with spelling
variants; try the Polish form too.

## Manual-only rows: WWII and soldiers (not scripted)

- **Pamyat Naroda** (pamyat-naroda.ru): Soviet WWII personnel, awards and loss records. Scripts get a 403 (checked
  Dec 2026). The user searches it themselves; there is no adapter.
- **OBD Memorial** (obd-memorial.ru): the same record families as Pamyat Naroda. The home page loads; the search URL
  pattern was not verified. No adapter; the user searches by name, birth year and place.
- `gwar` above is the Ministry of Defence's own database and is geoblocked.
- Search these with the Russian (Cyrillic) spelling of the name, and try several transliterations.

## Walls met

prlib: JavaScript security check (`/challenge-ru.html`). rusneb: 403 geoblock page. gwar: TLS stall (geoblock).
pamyat-naroda: 403. All reported as manual links. nekrasovka and nlr need no key or login.
