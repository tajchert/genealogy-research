# Sources for today's Poland

Contents: which file next · national sources · where books physically are · place-name tools · access rules.
Status checked December 2026. If a link fails, search for the site name.

## Which file next (read only the partition of the village; borders moved, so check the specific village)

| Voivodeship (Geneteka code) | Then read |
|---|---|
| mazowieckie 07mz, Warszawa 71wa, łódzkie 05ld, lubelskie 03lb, podlaskie 10pl, świętokrzyskie 13sk; east of wielkopolskie (Kalisz, Konin, Słupca); Kujawy south of the Vistula; Zagłębie, Częstochowa | `sources-poland-russian.md` |
| wielkopolskie 15wp, pomorskie 11pm, kujawsko-pomorskie 02kp, warmińsko-mazurskie 14wm, zachodniopomorskie 16zp, lubuskie 04ls, dolnośląskie 01ds, opolskie 08op, śląskie 12sl (Upper Silesia) | `sources-poland-prussian.md` |
| małopolskie 06mp, podkarpackie 09pk, Cieszyn Silesia, East Galicia | `sources-poland-galicia.md` |

Born after ~1900 or moved after 1945: `sources-20th-century.md`. Served in the Polish Army or independence movement: `sources-poland-military.md`. Job, licence or town residence known: `sources-poland-occupations.md`. Kresy: `sources-east.md`. A "Polish" ancestor's
records may be in Lviv, Vilnius, Grodno, Moscow or Berlin, a "German" one's in a Polish archive. Greek and Roman Catholics
intermarried and appear in either book; Lutherans have separate books (Archion, state archives, FamilySearch);
Jewish records are kept by civil district.

## National sources (try these for every place)

Scripted queries: `record_sources.py --list --country PL`, `--find TEXT`.

| Source | What | Access and notes |
|---|---|---|
| **Szukaj w Archiwach**, szukajwarchiwach.gov.pl (National Digital Archive, NAC) | Scans + catalogue of ~30 State Archives, 70M+ scans: parish duplicates and civil (USC) books | Free, no login, no documented API. Search place + "akta stanu cywilnego" / "parafia". The old PRADZIAD catalogue appears through it. |
| **Geneteka**, geneteka.genealodzy.pl (Polish Genealogical Society) | Name index of births, marriages, deaths; also Ukraine, Belarus, Lithuania | Free. **Never script it** (`search-recipes.md`). Many rows link to scans; volunteer transcriptions, so verify on the scan. |
| **Metryki**, metryki.genealodzy.pl (same society) | Scans of many parish and civil books, linked from Geneteka | Free (some need login) |
| **GenBaza**, genbaza.pl/metryki | Scans, strong for former German territories and parts of the Russian partition | Free registration; the user signs in. Limits and terms: `search-recipes.md`. |
| **FamilySearch**, familysearch.org | "Poland, Church Books, 1568–1990" + catalogue of microfilmed registers, some indexes | Free login; API closed to individuals. The catalogue by place ("Poland, <województwo>, <town>") finds films of books kept in diocesan archives and otherwise offline. Some images only at FamilySearch centres. |
| **JRI-Poland**, jri-poland.org | Jewish vital-record index for all Poland | Free login |
| **Diocesan archives** | Older Catholic books not transferred to the state, especially pre-1808 and outside the Russian partition | Mostly reading room or letter; some publish inventories, a few publish scans |
| **Population registers** (księgi ludności stałej / niestałej, księgi meldunkowe; skorowidze = name indexes) | Households: relationships, birth dates and places, parents, moves; 20–30 years of a town or gmina | State Archives (town and gmina fonds), some on szukajwarchiwach; search "księga ludności" or "meldunk". The bridge when vital records are missing or a relationship is unclear. |
| **Notarial acts** (akta notarialne, from 1807-08 in the Duchy of Warsaw, later Congress Poland) | Sales, debts, dowries, divisions between heirs: name siblings, widows, relatives abroad, house numbers | State Archives, one fonds per notary, some scanned. People used the notary of the next town too. The notary's repertory lists acts by year. Use them when vital records don't join two people. |

**Route each record to the site that holds it** (availability notes in the partition file, the Geneteka row's scan link,
the metryki collection list) before searching or assigning it.

- **Geneteka lacks the parish?** Look at the parish's own website and the local genealogy or history society: some host a PDF index or a
  surname dictionary of the registers with act numbers.

## Where books physically are

- **Interwar gap**: books of 1925–1945 are the least online almost everywhere (often not transferred or scanned).
  Check *alegaty* units, sometimes online when the act books are not; otherwise plan a kwerenda early.
- **Pre-1808 everywhere**: almost always church copies only → diocesan archives; FamilySearch films are the main
  remote route.
- **Kresy civil records under 100/80 years**: Warsaw city civil registry (Archiwum Akt Zabużańskich), requested as a relative.

## Place-name tools

- **Słownik geograficzny Królestwa Polskiego** (dir.icm.edu.pl/Slownik_geograficzny): which parish (par.) and
  gmina a village belonged to in the 19th century.
- **Skorowidz miejscowości** (interwar), Galician and Prussian gazetteers, and diocesan **schematyzmy** (villages per
  parish by year): regional digital libraries (WBC, DBC, MBC) and Polona, with the `digital-library-search` skill.
- Geneteka's parish list per region ("ladder" icon): which parishes and years are indexed.
- Maps: Polish geoportal and WIG maps; German Messtischblätter for Prussian lands. A sheet from 1796-1947 with the family's
  places marked: `period_map.py` (`deliverables.md` §4).
- **Use old maps to settle a doubtful place name**: look for a labelled hamlet, mill, glassworks or manor near the other places in the act, and rank
  same-named villages by distance. Modern coordinates of vanished hamlets were up to 15 km off. A place on one
  sheet and missing from another dates it. Useful layers: `tkkp` (1839-43), `kdr` (c. 1900), `kdwr` (1914-21).

## Access rules

Births older than 100 years and marriages/deaths older than 80 years are in State Archives, open to anyone; younger
ones stay at the USC and go to relatives (`record_access.py`, `sources-20th-century.md` §3). Reading rooms are free.
Before writing to an archive or parish: `archive-requests.md`.
