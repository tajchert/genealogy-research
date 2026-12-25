# Search recipes for other sites

Contents: tool routing · 20th-century databases · Archion, Matricula and other portals · MyHeritage photos · sources with APIs.

Read when a search goes beyond the core sites in `search-recipes.md` (its automation modes, politeness and logging rules
apply here too). Status from real sessions, December 2026.

## Tool routing

Columns as in `search-recipes.md`; "catalogue" = query it with `record_sources.py`. Bash/curl, in one session: GitHub raw and PyPI worked (e.g. historical border GeoJSON
for maps), no archive or genealogy site did.

| Site | WebFetch | Browser (JS) | User | Notes |
|---|---|---|---|---|
| AGAD inventories | ✓ XML (`agad.gov.pl/inwentarze/KLwo301new.xml` and siblings) | ✓ | | Tells which books exist |
| TsDIAL catalogue PDFs | ✗ 403 to a script (checked Dec 2026) | ✓ | ✓ link | Fond 618 op. 2 Roman Catholic; fond 201 Greek Catholic |
| des.genealogy.net | ✓ GET | | | `record_sources.py --show de-des-all`: `firstname` and `page` work, project searches take more fields |
| IPN inventory | catalogue | ✓ | | `record_sources.py --show pl-ipn-inventory`; one description as PDF: `/print/pdf/node/<id>` |
| Indeks Represjonowanych | catalogue | ✓ | | `record_sources.py --show pl-indeks-represjonowanych` |
| straty.pl | catalogue | ✓ | | `record_sources.py --show pl-straty`; POST form |
| Arolsen | finding-aid pages `/en/archive/<sig>` ✓ | ✓ name index | accept terms for documents | |
| OBD Memorial / Pamyat Naroda | ✗ | ✗ security page | ✓ link | `sources-east.md` |
| grobonet (grave finders) | catalogue | ✓ | CAPTCHA after bursts | `record_sources.py --show pl-grobonet`; towns also at e.g. `siedlce.grobonet.com/wyszukiwarka/wyniki?name=` |
| BillionGraves / Find a Grave | ✗ (robots names Claude-User) | only in `ignore` mode | ✓ link | |
| bazhum.muzhp.pl, repozytorium.uwb.edu.pl | ✓ PDFs | | | Local history articles |
| MyHeritage, Geni, moikrewni, forebears | ✗ bot wall | ✓ partly | | Leads only |
| WikiTree API | ✓ with an honest User-Agent | ✓ | | `record_sources.py --show int-wikitree`; a sandbox may refuse the host |
| GOV / GenWiki / GEDBAS | GOV `/api/` and GEDBAS ✓; GOV pages and GenWiki ✗ | ✓ | | `record_sources.py --show de-gov`, `de-gedbas` |
| Krakovsky uploads (uk.wikisource) | ✓ MediaWiki API | ✓ | | `record_sources.py --show ua-wikisource` |
| nashipredki.com | ✗ CAPTCHA (checked Dec 2026) | | ✓ | Moscow archive inventories |
| Yandex Archive | ✗ | ✓ | | Handwriting-search |
| nazwiska-polskie.pl | ✓ | | | Surname distribution — origin heuristic |

## 20th-century databases

The Polish ones answer a plain request (checked Dec 2026). Take URL and parameters from the catalogue
(`record_sources.py --show ID`), under the automation mode the user chose.

- **straty.pl** (`pl-straty`): POST form `szukaj-osoby.php`; details by posting `id<N>=1`. A common surname alone answers
  "too many results": add a given name or birthplace. Surname not found: search
  the village of birth alone (`--place`; a town is too many).
- **Indeks Represjonowanych** (`pl-indeks-represjonowanych`): search by surname; rows link to a detail page.
- **Arolsen**: the name index is readable without accepting the terms; opening documents needs the user
  to accept them (`record_sources.py --show de-arolsen`). No online hit ≠ no record (send an inquiry).
- **OBD Memorial**: give the user the link `obd-memorial.ru/html/search.htm?f=<surname>&n=<given>`; don't try to pass its
  security page.
- **Cemeteries**: grobonet national + local subdomains, parish/municipal locators — see
  `sources-20th-century.md`. Treat as derivative (Probable).

## Archion, Matricula and other portals

- Archion: German place name; the user buys a pass and signs in.
- Matricula: country → diocese → parish → register; free.
- Czech portals: regional archive by place → "Matriky".
- Lithuanian EAIS: parish name in Lithuanian (genitive).

## MyHeritage photos

**MyHeritage photos**: `OBJE FILE` URLs in a GEDCOM export (myheritageimages.com) expire (403). Run
`gedcom_photos.py tree.ged --json photos.json --skip-living` to list each photo once with the people on
it and a safe file name. Ask the user to sign in to MyHeritage in the browser pane; for each photo id open
`https://www.myheritage.<tld>/photo-1<photoId>_<siteKey>_<siteKey>/x` (the siteKey is in any photo-page
URL of the user's site), take the full-size URL matching `sites-cf.mhcache.com/e/1/…` (unescape `\/`),
and save with `DL.batch` (`assets/browser/download.js`, gap ≥ 2.5 s). Skip photos showing living people
unless asked. Check PDFs and photo backs — one "photo" was the back of a print with names and a date.

## Sources with real APIs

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
