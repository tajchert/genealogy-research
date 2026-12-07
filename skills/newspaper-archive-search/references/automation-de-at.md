# Automated search — German, Austrian and Hungarian sources (loss lists, address books, press)

All checked Dec 2026 from one machine (Poland, plain Python `urllib`, 1 s pacing). Run with
`scripts/newspaper_search.py --name "Adolf Wróbel" --place Kattowitz --portals <id> --fetch-text 2`.
Portal ids: `compgen_verlustlisten adressbuecher digipress lehmann hungaricana` (+ `anno --title Verlustliste`).
Hits from the two CompGen name indexes have `kind: list-entry` with the fields in `extra`
(name, place, regiment, list, status, year, page, gov_id).

Contents: status table, per-portal notes, German place names (`--place-forms`), walls, what to do when walled.

## Status table

| id | needs | what works | speed | fetch_text | manual URL |
|---|---|---|---|---|---|
| compgen_verlustlisten | api | German army casualty lists 1914-19 (Prussian and other state lists): name, place of origin, unit, status, page + scan | ~0.15 s | yes (entry page + scan link) | des.genealogy.net/eingabe-verlustlisten/search/index?lastname=… |
| adressbuecher | api | transcribed city directories (Danzig, Breslau, Posen, Stettin, Königsberg, Berlin …): occupation, street, year, book page | ~0.25 s | yes (book, page, scan) | adressbuecher.genealogy.net/search?name=… |
| digipress | api | BSB full-text press 1500-1950, OCR snippets with highlights, issue level | ~0.9 s | snippets only | digipress.digitale-sammlungen.de/search/extended?content=… |
| lehmann | manual | Vienna address books 1859-1942 (Wienbibliothek Digital): proof-of-work wall | n/a | no | digital.wienbibliothek.at/search/quick?query=… (untested) |
| hungaricana | manual | Hungarian press, yearbooks, address books: HTTP 403 for scripts | n/a | no | library.hungaricana.hu/hu/search/results/?query=… (untested) |
| anno `--title Verlustliste` | api | Austro-Hungarian loss lists 1914-19 (Galicia, Bukovina, Hungary: all of the Habsburg army) | ~0.3 s | yes (snippets) | anno.onb.ac.at/anno-suche |

## Which source for which question

- Soldier in the German army 1914-19 (Silesia, Posen, West Prussia, Prussian partition): `compgen_verlustlisten`.
- Soldier in the Austro-Hungarian army (Galicia, Austrian Silesia, Bukovina): ANNO issues titled "Verlustliste":
  `newspaper_search.py --name "Jan Kowalski" --portals anno --title Verlustliste --years 1914-1919`.
  ANNO finds the issue; the OCR snippet shows the line (name, birth year, place, regiment, status).
- Where a family lived, trade, neighbours, in a German-speaking city: `adressbuecher` (then the Meldekartei / parish).
- Vienna residents 1859-1942: `lehmann` (manual) or ANNO full text.
- A name in the press, anywhere German-language: `digipress` (with `ddb_zeitungsportal` and `anno`).

## Per-portal notes

**compgen_verlustlisten** — plain GET of the search form; ALL fields must be present even blank (a missing blank field
returns no table). 50 rows per page. Name search is exact on folded ASCII: send `Wrobel`, not `Wróbel` (the adapter
folds ł→l, ó→o, ż→z); `Wrob*` is a wildcard. The given name must match the German form (`Johann`, not `Jan`), so with
a Polish given name the adapter first tries it and falls back to the surname alone. The place (`Ort`) matches whole
words of the German place string ("Neudorf, Kattowitz" matches Kattowitz): use the 1914 German name (`--place-forms`).
Date: one year (`1915`) or a decade (`191*`); other ranges are not expressible and are post-filtered. Live counts:
Wrobel 1 227, Wrobel + Kattowitz 87, Wrobel 1915 319. The detail page `/search/show/<id>` carries the page number,
issue and date, and the printed page scan is `files.genealogy.net/verlustlisten/<page>.jpeg` (`image_url`).
The lists are a volunteer transcription: spelling is as printed, so also try `Wrob*` and `Wroblewski`.

**adressbuecher** — plain GET `/search?name=&givenName=&occupation=&placeName=…`; 50 rows per page. Names fold to ASCII
as above; `Wrob*` works, a trailing `*` on a whole word adds nothing; occupation needs the exact printed word.
No date field: the year is on every row and `--years` filters on it in the adapter. The site sits behind Anubis, which
challenges any "Mozilla/…" user agent with a proof-of-work page; the adapter identifies itself as a tool instead and
raises WallError if it is still challenged. The entry page has an error-report form with a captcha: never used.
Live counts: Wrobel 1 050, Wrobel + Danzig 46, Wrobel + Adalbert 2.

**digipress** — the same Anubis note applies. `/search/extended?content=…` takes Lucene text: `"phrase"`, `AND`, `OR`,
`NOT`, `( )`, `Siedl*`, `"a b"~5`, plus `place` (place of publication), a full from/until date and
`sort=chroasc|chrodesc`. Always send both ends of a date range (a from alone is read as that single year). Proved with
"Siedlce": 1 560 hits; phrase "Siedlce Lublin" 6; AND 530; NOT Lublin 1 030; ~5 106; 1914-18 19; 20-30 Nov 1864 7.
One hit = one issue with the page of the first OCR snippet (`?page=N`); words are in Fraktur OCR (ſ for s): search the
plain spelling. No title filter (its field name was not found) and no language filter: use `--title` on ANNO instead.

**lehmann** — Wienbibliothek Digital (Visual Library) answers 200 with a "Verifying your browser" proof-of-work page
(difficulty 21). Not solved; the adapter prints the search URL for your browser. The URL form is the Visual Library's
standard quick search and was not testable behind the wall: if it lands on the start page, type the name into the box.

**hungaricana** — HTTP 403 even for the start page. Manual URL only (form untested).

## German place names — `--place-forms`

`newspaper_search.py --name … --place Lwów --place-forms` asks GOV (gov.genealogy.net, the CompGen historical
gazetteer) for the historical names of the place and searches all of them as one OR group:
`(Lwów OR Lemberg OR Львів OR Lviv)`. The same helper from the shell: `python3 scripts/gov_places.py Katowice`
→ `Katowice, Kattowitz`. Notes:
- The SOAP call `searchByName` on `gov.genealogy.net/services/ComplexService` is the only name search GOV has. Many
  names are shared by unrelated places, so the helper keeps the highest type tier (city before village), anchored on the
  most populous object plus same-named objects within 25 km. A place GOV does not know returns just the given form.
- Checked: Siedlce → `Siedlce` only; Warszawa → Warschau, Варшава, Varsovie; Lwów → Lemberg, Львів, Lviv;
  Kraków → Krakau, Cracow; Gdańsk → Danzig; Poznań → Posen; Katowice → Kattowitz.
- It is opt-in: without the flag nothing changes (the Polish declined forms such as `Siedlc*` are handled as before).
  If GOV cannot be reached the runner warns on stderr and searches the given name only.
- The CompGen indexes need the German form as printed in 1914: for those, search `--place Kattowitz --place-forms`
  or give the German name directly.

## When walled or empty

`lehmann` and `hungaricana` print the URL: open it in your browser and report what you find (`--findings` log it
with the URL). An empty CompGen result usually means a spelling difference: try `Wrob*`, drop the given name, drop the
place, or search the German first-name form (Johann for Jan, Franz for Franciszek, Stanislaus for Stanisław).
Checked Dec 2026 — re-test before relying on a status.
