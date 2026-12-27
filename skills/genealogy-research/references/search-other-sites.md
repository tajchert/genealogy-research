# Search recipes for other sites

Contents: tool routing · 20th-century databases · Archion, Matricula and other portals · MyHeritage · sources with APIs.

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
| MyHeritage | ✗ | ✗ terms ban AI tools | ✓ | Leads only; see MyHeritage below |
| Geni, moikrewni, forebears | ✗ bot wall | ✓ partly | | Leads only |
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

## MyHeritage

**User only, in every automation mode** (terms of 14 Oct 2026, section 2.6, checked Dec 2026): AI agents may not access the site
or use its functions, and members may not give AI tools access to their account, even to search for themselves. The
account can be closed. Tell the user this, also when they are signed in. Instead:
- Hand over a short list (person, gap, what to look for). The user searches or reviews Smart Matches (other trees) and Record
  Matches (collections), then names the lead; find the original record elsewhere and cite that.
- The user exports their own tree as GEDCOM; work on the file offline.

**Photos**: `OBJE FILE` URLs in a GEDCOM export (myheritageimages.com) expire (403). Run
`gedcom_photos.py tree.ged --json photos.json --skip-living` to list each photo once with the people on
it and a safe file name. The user downloads the photos they need from their own site by hand, using that list;
don't script it. Skip photos showing living people unless asked. Check PDFs and photo backs — one "photo" was the back of a print with names and a date.

### Uploading a tree to MyHeritage

The user uploads the file by hand; you only prepare and check it. Observed with one import of 530 people (Dec 2026); that
file came from a project's own exporter, so check the first upload from these scripts more closely.

- **An import makes a new tree.** It never merges into the existing one, whose photos, confirmed matches and hand edits stay
  behind ([help](https://www.myheritage.com/help/en/articles/12851241-can-i-move-my-family-tree-from-one-family-site-to-another)).
  For a few corrections, give the user a list to type in instead.
- **Plan limit**: the free plan allows 250 people across all trees of the site
  ([help](https://www.myheritage.com/help/en/articles/12852458-what-is-the-myheritage-basic-subscription)). Ask which plan they have first.
- **Start from a fresh export**, so edits made on the site since the last one are kept: `gedcom_patch.py export.ged --apply
  findings.json -o upload.ged`, then `--validate`. `findings_to_gedcom.py` alone leaves out everyone who is only in the user's tree.
- **Photos**: keep the `OBJE` lines of that fresh export. Their links expired after about a week, so upload before then.
- **The file that was accepted** used GEDCOM 5.5.1 in UTF-8 with a BOM, `1 DEST MYHERITAGE` in the header, `1 DEAT Y` for the dead without a
  known date, `2 _MARNM` for married names, `2 _AKA` for other spellings.
- **Clean it for strangers**: other members can see the dead and copy them as facts. Leave out `lead` people and links, move `[?]`
  from names to a note, drop working notes. For the living, a given name is enough.
- **Ids change**: people added by an import got new ids (`@IP_JOZEF@` came back as `@I29@`), in file order. After the upload take
  a new export and refresh `existing_gedcom_id`, matching on names and parents, before the next `--apply`.
- **Check, then clean up**: the user compares the number of people, looks at accented letters and a photo or two, and deletes the old
  tree only when the new one is right.

The steps on the site: [how to import a GEDCOM](https://www.myheritage.com/help/en/articles/12852096-how-do-i-upload-import-a-gedcom-file-to-my-family-site-on-myheritage).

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
