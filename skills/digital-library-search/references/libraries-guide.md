# Polish digital libraries: what they hold and how to reach them

Contents: 1 How to choose, 2 Libraries by region, 3 Document types and how to find them, 4 Limits and walls,
5 Moved addresses, 6 Closed or unreachable libraries, 7 Open APIs without an adapter.

The tables come from `assets/libraries.json` (checked Dec 2026). For the current state run
`library_search.py check`, for rows of little use for genealogy `library_search.py libraries`,
for those no script searches `libraries --by-hand`.

## 1. How to choose

- **Start with the region**: `search ... --region mazowieckie,łódzkie`. A regional library holds the local press, school
  reports, address books and parish histories of its area. Region here is where the library is, not all it covers:
  Kresy, Galicia and Silesia turn up in many libraries, so follow with a search of all of them.
- **Then nationwide**: `polona`, `crispa` and the archives below.
- **Use**: 3 = main source for genealogy, 2 = useful, 1 = now and then, 0 = not. `search` asks 1-3.
- **Access**: *script* = `library_search.py search`, `item` and `text` work there. *By hand* = open the link; the reason is
  given when there is one. Objects of closed libraries can still show up through `fbc_index` (descriptions) and `ia_texts`
  (copied scans with text).

**Kujawsko-Pomorska (`kpbc`) and FBC (`fbc`)** show a browser check on their web pages, while their search API is open
without one. The scripts search through the API; the pages behind the links are for the user to open.

**Mazowiecka Biblioteka Cyfrowa** (`mazowiecka_bc`), as an example: many lists give other addresses, the real one is
https://mbc.cyfrowemazowsze.pl. Its robots.txt closes the site to every script, so `search` prints the link and does not
ask. What scripts can do is read its descriptions in the union index:
`search '"księga adresowa"' --libraries mazowiecka_bc` (portal `fbc_index`, data up to May 2025). Open the hits by hand.

## 2. Libraries by region

<!-- table:libraries -->
### Nationwide

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Archiwum Główne Akt Dawnych w Warszawie (`agad`) | 3 | by hand | Crown Metrica scans and scanned parish and civil registers from the former eastern lands (Greek Catholic, Evangelical, Jewish, Roman Catholic Lwow archdiocese, Orthodox, roughly 1604-1945), plus place indexes, nobility and Jewish community lists. | http://agad.gov.pl/?page_id=2216 |
| Biblioteka Cyfrowa Polskiego Towarzystwa Heraldycznego (`bc_pther`) | 3 | by hand | Heraldic society's digital library: a static page with about 154 PDF/DjVu links to publications, made with PTH and TMH. | http://pther.org/PDF/biblioteka.html |
| Cyfrowe Archiwum Tradycji Lokalnej (`catl`) | 3 | script | Local tradition digital archives collected through the KARTA Centre programme (1362 objects, including parish indexes). | https://dlibra.karta.org.pl/catl/dlibra |
| e-biblioteka Uniwersytetu Warszawskiego (`crispa`) | 3 | script (`crispa`) | University of Warsaw digital library with OCR text of its digitised collection. | https://crispa.uw.edu.pl/ |
| Federacja Bibliotek Cyfrowych (`fbc`) | 3 | script (`fbc_index`), FBC site itself: bot wall | Aggregated metadata of Polish digital libraries. | https://fbc.pionier.net.pl/ |
| Genealogia w Archiwach (`genealogia_w_archiwach`) | 3 | by hand | Indexed scans of parish and civil registers from state archives, searchable by person. | https://www.genealogiawarchiwach.pl/ |
| KRONIK@ (`kronika`) | 3 | by hand | National aggregator of state archive, National Library and museum objects, including periodicals and vital-record units. | https://kronika.gov.pl/ |
| Wirtualne Archiwum Polskich Ormian (`ormianie`) | 3 | by hand | Polish Armenians: metrical books, clergy and cemetery burial search engines, unindexed register scans, old prints, newspapers, books and photos. | http://archiwum.ormianie.pl/ |
| Polonijna Biblioteka Cyfrowa (`pbc_uw`) | 3 | by hand: robots.txt closes the site | Polish diaspora press (e.g. Narodowiec, Glos Polski, Lud), books, archives and calendars. | https://pbc.uw.edu.pl/ |
| POLONA – Cyfrowa Biblioteka Narodowa (`polona`) | 3 | script (`polona`) | National Library digital collection of press, books, manuscripts, photos and maps. | https://polona.pl/ |
| Szukaj w Archiwach (`szukajwarchiwach`) | 3 | by hand: bot wall | State Archives portal: finding aids and scans of archival files, including vital records. | https://www.szukajwarchiwach.gov.pl/ |
| e-kolekcja Czasopism Polskich (`ekczp`) | 2 | by hand | e-KCzP: static list of digitised old Polish periodicals (for example Ateneum, Dziennik Lubelski 1932, Glos Podlasia 1910-1915). | https://buwcd.buw.uw.edu.pl/e_zbiory/ckcp/ |
| Księgozbiór Wirtualny Federacji Bibliotek Kościelnych FIDES (`fides`) | 2 | script | Church libraries: diocesan schematisms (Legnica), diocese and parish histories. | https://digital.fides.org.pl |
| Centralna Baza Judaików (`judaika_polin`) | 2 | by hand: bot wall | POLIN Museum online collections (successor of the Central Judaica Database). | https://kolekcje.polin.pl/ |
| Biblioteka Cyfrowa Ośrodka KARTA (incl. former Międzynarodowe Archiwum Białoruskie) (`karta`) | 2 | script | KARTA Centre: testimonies and family documents, lists of deportees, metrical certificates, underground press. | https://dlibra.karta.org.pl |
| Narodowe Archiwum Cyfrowe (`nac`) | 2 | by hand | National Digital Archive; its photo, audio and archival holdings are served by szukajwarchiwach.gov.pl and audiovis.nac.gov.pl. | https://www.nac.gov.pl/ |
| Repozytorium Cyfrowe Poloników (`repcyfr`) | 2 | by hand: bot wall | Polonica held abroad (archives, old prints, books), including court-book entries from the former Commonwealth. | https://repcyfr.pl |
| Statystyczna Biblioteka Cyfrowa (`statlibr`) | 2 | by hand | Central Statistical Library catalogue (Aleph) with the statistical digital library. | https://statlibr.stat.gov.pl/F |
| Zapisy Terroru – Repozytorium Ośrodka Badań nad Totalitaryzmami (`zapisy_terroru`) | 2 | script; bot wall at times | Witness testimonies about wartime crimes, naming victims (e.g. Warsaw 1944 pacification). | https://zapisyterroru.pl |
| Zbiory Społeczne (formerly OSA, Centrum Archiwistyki Społecznej) (`zbiory_spoleczne`) | 2 | by hand: robots.txt excludes AI agents | Open archiving system of community archives. | https://zbioryspoleczne.pl/ |
| Zbrojownia – Wojskowa Biblioteka Cyfrowa (`zbrojownia`) | 2 | script | Central Military Library: army district orders from 1920, military journals, Polish Legions material, Warsaw address books. | https://zbrojownia.cbw.wp.mil.pl |

### dolnośląskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Biblioteka Cyfrowa Uniwersytetu Wrocławskiego (`buwr`) | 3 | script | Silesian address and telephone books (Wohlau Adressbuch, Amtliches Fernsprechbuch), Wroclaw diocese clergy catalogues, village chronicles. | https://bibliotekacyfrowa.pl |
| Dolnośląska Biblioteka Cyfrowa (`dbc_wroc`) | 3 | script, slow | Lower Silesia: telephone subscriber lists, Gueter-Adressbuch, Wroclaw diocese schematisms, a parish metrical book (Wielgie), Lubomirski archive, Gazeta Tarnopolska. | https://dbc.wroc.pl |
| Cyfrowy Dolny Śląsk (`jbc_jelenia`) | 3 | script | Jelenia Gora region: local bulletins, Hirschberg address books, Schreiberhau marriage register 1875-1900, metrical extracts, school reports. | https://jbc.jelenia-gora.pl |
| Zasoby cyfrowe Zakładu Narodowego im. Ossolińskich we Wrocławiu (`ossolineum_kzc`) | 2 | by hand | Catalogue of digitised Ossolineum collections: periodicals, manuscripts, old prints, Lviv institutional archive, films, sound and drawings. | https://dbs.ossolineum.pl/kzc/ |
| Biblioteka Dziedzictwa Kulturowego i Historycznego Gminy Żarów (`zarow`) | 2 | by hand | Postcards, photos, documents, oral histories and home films of the Zarow (Saarau) area. | https://bibliotekadziedzictwa.pl/ |

### kujawsko-pomorskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Inowrocławska Biblioteka Cyfrowa (`inowroclaw`) | 3 | script | Inowroclaw: Dziennik Kujawski newspaper (most sampled records), Czapla family archive, postcards, leaflets. | https://dlibra.bmino.pl |
| Kujawsko-Pomorska Biblioteka Cyfrowa (`kpbc`) | 3 | script | Kujawy-Pomerania press, telephone subscriber lists, school reports and chronicles, Vilnensia and Polish emigration collections. | https://kpbc.umk.pl |

### łódzkie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Regionalia Ziemi Łódzkiej (`bc_wbp_lodz`) | 3 | by hand, slow | Regional digital library of Lodz land (FBC: 115699 objects). | https://bc.wbp.lodz.pl/dlibra |
| Biblioteka Cyfrowa Uniwersytetu Łódzkiego (`uni_lodz`) | 3 | script | Address books (Wilno 1935, Kingdom of Poland industry), Lodz credit society reports, a Malyn parish metrical book 1637-1875, family papers, Tygodnik Ilustrowany. | https://bcul.lib.uni.lodz.pl |
| Cyfrowa Ziemia Sieradzka (`sieradz`) | 2 | by hand: robots.txt closes the site | Sieradz land digital collection with a press section, run by the Sieradz pedagogical library. | http://cyfrowa.pbp.sieradz.pl/ |

### lubelskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Biblioteka Cyfrowa Wojewódzkiej Biblioteki Publicznej w Lublinie (`bc_lublin`) | 3 | script | Lublin press from 1831 (Kurier Lubelski, dailies to 1939), journals, statistical office publications, school chronicles, leaflets, postcards. | https://bc.wbp.lublin.pl |
| Biblioteka Cyfrowa Uniwersytetu Marii Curie Skłodowskiej (`bc_umcs`) | 3 | by hand: TLS certificate error | Maria Curie-Sklodowska University digital library (FBC: 41963 objects, last indexed 2021). | https://bc.umcs.pl/dlibra |
| Bialska Biblioteka Cyfrowa (`bialska_bc`) | 3 | script | Biala Podlaska and Radzyn press, parish and metrical books, school chronicles from 1926, gymnasium reports. | https://bbc.mbp.org.pl |
| Biblioteka Cyfrowa Katolickiego Uniwersytetu Lubelskiego (`kul`) | 2 | script, slow | Catholic University of Lublin: books to 1945 and after, journals, social life documents, special collections. | https://dlibra.kul.pl |
| Biblioteka Cyfrowa Książnicy Zamojskiej (`zamosc`) | 2 | script | Zamoyski family book collection, regional journals 1893-1945, Kroniki Wolynskie, old prints, photos, postcards. | http://cyfrowa.biblioteka.zamosc.pl |

### lubuskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Gorzowska Biblioteka Cyfrowa (`gorzow`) | 2 | script | Postcards (most of it), photos, posters, maps and Polish and German periodicals on Gorzów and its region (FBC: 4889 objects). | https://dlibra.wimbp.gorzow.pl/dlibra |
| Zielonogórska Biblioteka Cyfrowa (`zielonogorska_bc`) | 2 | script; bot wall at times | Zielona Gora library; latest additions include many 17th-century German prints. | https://zbc.uz.zgora.pl |

### małopolskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Jagiellońska Biblioteka Cyfrowa (`jagiellonska`) | 3 | script | Krakow and Galician press, Krakow address books, c.k. gymnasium annual reports, school chronicles. | https://jbc.bj.uj.edu.pl |
| Małopolska Biblioteka Cyfrowa (`mbc_malopolska`) | 3 | by hand: TLS certificate error | Malopolska regional digital library (FBC: 139882 objects, indexed 2024-08-24). | https://mbc.malopolska.pl/dlibra |
| Biblioteka Cyfrowa Małopolskiego Towarzystwa Genealogicznego (`mtg_malopolska`) | 3 | by hand | About 235 DJVU links: index of Lwow consistory metrical books, Jagiellonian University student and rector records, nobility and elector lists, official yearbooks and schematisms. | https://mtg-malopolska.org.pl/bibliotekacyfrowa.html |
| Sądecka Biblioteka Cyfrowa (`sadecka_bc`) | 3 | script | Nowy Sacz: Podhalanski Kurjer Tygodniowy and other magazines to 1945, c.k. gymnasium reports, postcards, maps. | https://sbc.nowysacz.pl |
| Tarnowska Biblioteka Cyfrowa (`tarnowska`) | 3 | script | Tarnow city library digital library: regional periodicals, diocese schematisms and other local prints. | https://dlibra.biblioteka.tarnow.pl/dlibra |
| Biblioteka Cyfrowa Biblioteki Kraków (`krakow_biblioteka`) | 2 | script | Krakow and Nowa Huta: Glos Nowej Huty (from 1958), Gazeta Bronowicka, local history journals. | https://cyfrowa.biblioteka.krakow.pl |
| Pedagogiczna Biblioteka Cyfrowa (`pbc_uken`) | 2 | by hand, slow | Pedagogical digital library of the UKEN university in Krakow (FBC: 5922 objects). | https://pbc.uken.krakow.pl/dlibra |

### mazowieckie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Mazowiecka Biblioteka Cyfrowa (`mazowiecka_bc`) | 3 | by hand: robots.txt closes the site | Mazovia: armorials, archives, occupation-era and Warsaw Uprising press, official publications, iconography, ephemera. | https://mbc.cyfrowemazowsze.pl |
| Radomska Biblioteka Cyfrowa (`radomska_bc`) | 3 | script | Radom press (Dziennik Radomski 1944-45), gazettes, telephone books, school chronicles, Radom State Archive collection. | https://bc.radom.pl |
| Płocka Biblioteka Cyfrowa (`plocka_bc`) | 2 | script | Plock: Korespondent Plocki, 1872 governorate service list, parish church descriptions, Smolenski and Maciesza legacies, old prints. | http://www.tnp.org.pl/biblioteka |
| Biblioteka Cyfrowa Politechniki Warszawskiej (`pw`) | 2 | script | Warsaw address guides of the 1860s-70s, address book of Polytechnic alumni, technical journals, strike bulletins. | https://bcpw.bg.pw.edu.pl |
| Biblioteka Cyfrowa Uniwersytetu w Siedlcach (`uws_siedlce`) | 2 | by hand | Repository of the Siedlce university library (formerly UPH): old law gazettes, books, regimental histories, émigré and other periodicals (FBC: 1464 objects). | https://bc.uws.edu.pl/ |
| Cyfrowe Archiwum Woli (`wolskie_regionalia`) | 2 | script | Social digital archive of Warsaw's Wola district, run by the Wola public library. | https://wolskieregionalia.bpwola.waw.pl/dlibra |

### opolskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Opolska Biblioteka Cyfrowa (`opolska_bc`) | 3 | script | Upper Silesia: Oppeln address books (1937), Gymnasium Oppeln annual reports, Gazeta Gornoszlaska 1876, postcards. | https://obc.opole.pl |
| Zbiory Cyfrowe Centralnego Muzeum Jeńców Wojennych w Opolu w Łambinowicach-Opolu (`cmjw`) | 2 | by hand | Online collections of the Central Museum of Prisoners of War in Lambinowice and Opole, on prisoner-of-war camps. | http://cyfrowezbiory.cmjw.pl/ |
| Kędzierzyńsko-Kozielska Biblioteka Cyfrowa (`kedzierzyn`) | 2 | by hand: robots.txt excludes AI agents | Kedzierzyn-Kozle local papers (Glos Kedzierzyna-Kozla, Gazeta Slawiecicka, Trybuna Kedzierzynskich Azotow, 7 DNI). | https://dlibra.mbpkk.pl |

### podkarpackie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Krośnieńska Biblioteka Cyfrowa (`kbc_krosno`) | 3 | by hand: TLS certificate error | Krosno regional digital library (8920 objects). | https://kbc.krosno.pl/dlibra |
| Podkarpacka Biblioteka Cyfrowa (`podkarpacka_bc`) | 3 | script | Galicia and Rzeszow: school reports, address books and registers, telephone subscriber lists, newspapers, parish chronicles and metrical extracts. | https://www.pbc.rzeszow.pl |
| Sanocka Biblioteka Cyfrowa (`sanocka_bc`) | 3 | script | Sanok: district official journal, Galician Szematyzm, C.K. Gymnasium annual reports, local newspapers, village histories. | https://sanockabibliotekacyfrowa.pl |
| Kolbuszowska Biblioteka Cyfrowa (`kolbuszowa`) | 2 | script | Kolbuszowa: Przeglad Kolbuszowski, Ziemia Kolbuszowska, Wiesci Ranizowskie, Wiadomosci Kolbuszowskie (1938), parish histories. | http://cyfrowa.bibliotekakolbuszowa.pl |
| Przemyska Biblioteka Cyfrowa (`przemysl_bp`) | 2 | script | Przemysl postcards, photo archive, Nasz Przemysl magazine, Krasicki family letters. | http://pbc.przemysl.pl |
| Stalowolska Biblioteka Cyfrowa (`stalowa_wola`) | 2 | script | Stalowa Wola press: Sztafeta, Socjalistyczne Tempo (works newspaper), Tygodnik Nadwislanski, Feta. | http://bc.mbpstalowawola.pl:81 |
| Tarnobrzeska Biblioteka Cyfrowa (`tarnobrzeg`) | 2 | script | Tarnobrzeg: Tygodnik Nadwislanski, Solidarity papers, parish choir chronicle, local authors, manuscripts. | http://tbc.tarnobrzeg.pl |
| Biblioteka Cyfrowa Towarzystwa Przyjaciół Nauk w Przemyślu (`tpn_przemysl`) | 2 | by hand | Society of Friends of Learning in Przemysl: a table of several hundred books on Przemysl and Galicia. | http://bc.tpn.przemysl.pl/ |

### podlaskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Podlaska Biblioteka Cyfrowa (`podlaska_bc`) | 2 | by hand: robots.txt excludes AI agents | Podlasie: periodicals, medical journals to 1939, Bialystok State Archive documents, Lomza lyceum collection. | https://pbc.biaman.pl |

### pomorskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Bałtycka Biblioteka Cyfrowa (`baltycka_bc`) | 3 | script | Slupsk and Middle Pomerania press (Powiatowy Kurier Slupski, Kurier Slupski 1947), Gdynia and Stolp address books, school chronicles. | https://bibliotekacyfrowa.eu |
| Pomorska Biblioteka Cyfrowa (`pomorska_bc`) | 3 | script | Gdansk and Pomerania: Gazeta Gdanska and other press, serials, school chronicles, ephemera, cartography. | https://pbc.gda.pl |
| Archiwum Muzeum Stutthof (`stutthof_zbiory`) | 2 | by hand | Online collections of the Stutthof Museum (concentration camp memorial); individual records not inspected. | https://zbiory.stutthof.org/ |
| Tczewska Biblioteka Wirtualna (`tczew`) | 2 | by hand | Tczew photos, postcards, chronicles, archival items, the complete Kociewski Magazyn Regionalny and residents' memoirs. | https://skarbnica.tczew.pl/ |

### śląskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Śląska Biblioteka Cyfrowa (`sbc`) | 3 | script; never in parallel | Silesian Digital Library, the Silesia region's main library (FBC: 532585 objects). | https://sbc.org.pl/dlibra |
| Biblioteka Cyfrowa AJD (`bc_ujd`) | 2 | by hand: bot wall | - | https://cyfrowa.bu.ujd.edu.pl/ |
| Biblioteka Cyfrowa Uniwersytetu Śląskiego (`bc_us`) | 2 | script | University of Silesia digital library (29737 objects). | https://www.bc.us.edu.pl/dlibra |
| Zbiory Muzeum Śląskiego (`mzuk_slaskie`) | 2 | by hand | Silesian Museum collection portal; the museum site also publishes a list of Silesian insurgents. | https://zbiory.muzeumslaskie.pl/ |

### świętokrzyskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Cyfrowa Biblioteka Diecezjalna w Sandomierzu (`sandomierz_bdiec`) | 3 | script | Sandomierz diocese: parish metrical books (e.g. Mniszek baptisms 1694-1721), parish chronicles, archdeaconry archives, Sandomierzanin 1912-13. | https://bc.bdsandomierz.pl |
| Świętokrzyska Biblioteka Cyfrowa (`swietokrzyska_bc`) | 3 | script | Kielce region: Kurier Kielecki (1940), landowners address book, Radom district telephone book, parish chronicle and metrical notes. | https://sbc.wbp.kielce.pl |
| Biblioteka Cyfrowa Uniwersytetu Jana Kochanowskiego (`ujk`) | 2 | script | Kielce region: parish population and marriage studies (Klimontow, Nowy Korczyn), chamber reports, regional press. | https://bibliotekacyfrowa.ujk.edu.pl |

### warmińsko-mazurskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Elbląska Biblioteka Cyfrowa (`elblag`) | 3 | script | Elblag periodicals, telephone subscriber lists, catalogues of East Prussian and Danzig parish registers, pre-1939 dailies. | https://dlibra.bibliotekaelblaska.pl |
| Iławska Biblioteka Cyfrowa (`ilawska`) | 2 | by hand: TLS certificate error | Ilawa regional digital library (FBC: 3257 objects). | https://ibc.ilawa.pl/dlibra |
| Warmińsko-Mazurska Biblioteka Cyfrowa (list also: Biblioteka Cyfrowa UWM) (`wmbc_olsztyn`) | 2 | script | Warmia and Mazury collections from Olsztyn-area libraries and museum, Hosianum seminary library, private collections, Kurjer Wilenski. | https://wmbc.olsztyn.pl |

### wielkopolskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Leszczyńska Biblioteka Cyfrowa (`lbc_leszno`) | 3 | by hand: TLS certificate error | Leszno regional digital library (FBC: 2333 objects). | https://lbc.leszno.pl/dlibra |
| Wielkopolska Biblioteka Cyfrowa (`wielkopolska_bc`) | 3 | script; bot wall at times | Greater Poland: Kurier Poznanski and other press, telephone subscriber lists (incl. Galicia), parish magazines, credit society reports. | https://www.wbc.poznan.pl |
| Muzeum Okręgowe w Lesznie (`muzeum_leszno`) | 2 | by hand | Digital collection of the District Museum in Leszno. | https://kolekcjacyfrowa.muzeumleszno.pl/collection/ |

### zachodniopomorskie

| Library (id) | Use | Access | Holds | Address |
|---|---|---|---|---|
| Zachodniopomorska Biblioteka Cyfrowa Pomerania (`pomerania_szczecin`) | 3 | script | Pomeranian periodicals to 1945, German parish-register duplicates (1820s-1840s), Kurier Szczecinski, local legislation. | https://zbc.ksiaznica.szczecin.pl |
| Archiwum Państwowe w Szczecinie (`ap_szczecin`) | 2 | by hand | Page of the State Archive in Szczecin that only points to its digitised materials on szukajwarchiwach.gov.pl. | https://www.szczecin.ap.gov.pl/pl/materialy-zdigitalizowane |
<!-- /table -->

## 3. Document types and how to find them

The number is how many descriptions in the FBC index had these words (Dec 2026). Descriptions name the book, not the people in
it: find the book with `--metadata-only`, then look for the surname with `text <link> --find Kowalski`.
The last column is what such publications usually contain, not a promise about a given copy.

| Look for | Query | In FBC | Usually gives |
|---|---|---|---|
| Address books | `'"księga adresowa"'` | 869 | residents, trades, owners by town and year |
| German address books | `Adressbuch` | 524 | the same for Silesia, Pomerania, Greater Poland, Prussia |
| Telephone books | `'("spis abonentów" OR "książka telefoniczna")'` | 100 | subscribers with address |
| Clergy and office lists | `'(schematyzm OR szematyzm)'` | 609 | parishes and priests; Galician officials, teachers |
| Calendars | `kalendarz --years 1880-1914` | 316,870 (any calendar) | local firms, offices, address parts; always add a place |
| Armorials | `herbarz` | 832 | noble families; compilations, so a lead only |
| School reports | `'sprawozdanie (gimnazjum OR gimnazyum)'` | 3,179 | pupils by class, teachers |
| School chronicles | `'("kronika szkoły" OR "kronika szkolna")'` | 436 | village events, teachers, pupils |
| Parish registers and extracts | `'("księga metrykalna" OR "akta metrykalne" OR metryki)'` | 2,410 | acts and indexes; most scans are in the archives |
| Death notices | `'(nekrolog OR klepsydra)'` | 34,852 | often catalogued with the name of the dead person |
| Casualty lists | `'"lista strat"'` | 2,493 | wounded, killed, missing soldiers |
| Official gazettes | `'"dziennik urzędowy"'` | 164,717 | court summons, name changes, missing persons |
| Memorial books | `'"księga pamiątkowa"'` | 2,330 | members of schools, regiments, societies |
| Postcards | `'(pocztówka OR "karta pocztowa")'` | 68,990 | views of the village or street |

- Add the place as an OR group of its forms: `(Radom OR Radomia OR Radomiu)`. Old spelling matters: szematyzm, gimnazyum,
  Królestwo Galicyi.
- `--type` helps less than it seems: address books, calendars and leaflets are often filed under "other". Leave it out when
  nothing comes back.

**Read address books and name lists by section.** Full-text search misses names, most of all in Fraktur. Find the right heading
(town, street, trade), then read the whole section on the page images against every family surname, in-laws included.
- Printed page and scan number differ: work out the offset once.
- Quote the entry as printed. A name with a trade is a lead: the same place and trade can't both find the person and confirm them.
- Log a negative as edition, section and pages read.
- Books of 1939–1945 use German place and street names.

## 4. Limits and walls

- The scripts keep one request a second to a host and ask different libraries in parallel. Runs on one
  computer take turns at each host, so a second run gains nothing: put many queries in one `batch`.
- `sbc` (Śląska) stopped answering for about an hour after 4 parallel requests: one run at a time. It was also silent in
  several runs on the day this was written, so check the "not searched" list for it. `rybnik` is marked serial too.
- **Bot walls** ("Verifying Browser", Cloudflare, Incapsula) come and go: `wielkopolska_bc` and `zielonogorska_bc`
  answered one run and showed the wall minutes later. dLibra libraries are asked once; when the wall shows, the script stops and gives
  the link. Try later or open it by hand. Never solve or get round a wall.
- **Certificate errors**: some libraries let their certificate expire. The scripts don't switch the check off. Try again
  another day (`check <id>`); you decide whether to open the page in the browser.
- **robots.txt**: libraries that close the site, or name AI agents, are not asked unless the user chose `--robots ignore`.
- **No answer is not "nothing there".** At the end ask the silent libraries again, one at a time (`check <id>`), and list those still
  silent. A slow library stays on the list.
- `kul` asks robots for 10 s between requests and often answers late: single searches only.

## 5. Moved addresses

<!-- table:moved -->
| Id | Old address | Now |
|---|---|---|
| `arsenal_zamosc` | https://muzeumarsenal.pl/katalog/index.html | https://muzeumarsenal.pl/zbiory/ |
| `bc_pther` | http://pther.net/PDF/biblioteka.html | http://pther.org/PDF/biblioteka.html |
| `bc_us` | https://www.ciniba.edu.pl/biblioteki-cyfrowe-1 | https://www.bc.us.edu.pl/dlibra |
| `catl` | https://catl.archiwa.org/ | https://dlibra.karta.org.pl/catl/dlibra |
| `cyfrowa_etnografia` | http://cyfrowaetnografia.pl/dlibra.html | https://cyfrowaetnografia.pl |
| `ecs` | https://nowezbiory.ecs.gda.pl/collections/browse | https://ecs.gda.pl/zbiory/ |
| `ekczp` | http://buwcd.buw.uw.edu.pl/e_zbiory/ckcp/CKCP.html | https://buwcd.buw.uw.edu.pl/e_zbiory/ckcp/ |
| `mufo` | https://zbiory.mhf.krakow.pl/ | https://zbiory.mufo.krakow.pl/ |
| `muzeum_cieszyn` | http://www.katalog.muzeumcieszyn.pl/ | https://katalog.muzeumcieszyn.pl/ |
| `muzeum_leszno` | http://muzeumleszno.pl/imuzeum/collection/ | https://kolekcjacyfrowa.muzeumleszno.pl/collection/ |
| `muzeum_podlaskie` | http://31.135.201.98/zbiorym/ | https://muzeumpodlaskie.pl/nasze-muzeum/muzeum-cyfrowe/ |
| `mzuk_slaskie` | https://muzeumslaskie.pl/pl/zbiory/ | https://zbiory.muzeumslaskie.pl/ |
| `ossolineum_kzc` | http://bazy.oss.wroc.pl/kzc/view.php | https://dbs.ossolineum.pl/kzc/ |
| `repozytorium_pk` | http://suw.biblos.pk.edu.pl/ | https://repozytorium.biblos.pk.edu.pl/ |
| `rolnicza_bc` | http://mars.cbr.edu.pl:8080/ | https://mars.cbr.edu.pl/dlibra |
| `stutthof_zbiory` | http://archives.stutthof.org/ | https://zbiory.stutthof.org/ |
| `tarnowska` | https://www.omnia.ie/ | https://dlibra.biblioteka.tarnow.pl/dlibra |
| `wolskie_regionalia` | http://www.przewodnik.wola.waw.pl/page/1524,cyfrowe-archiwum-woli.html | https://wolskieregionalia.bpwola.waw.pl/dlibra |
| `zbiory_spoleczne` | https://osa.archiwa.org/ | https://zbioryspoleczne.pl/ |
<!-- /table -->

## 6. Closed or unreachable libraries

Their descriptions may still be in FBC (`--portals fbc_index`), with links that may no longer open.

<!-- table:gone -->
| Id | Library | Old address | What happened |
|---|---|---|---|
| `chbc` | Chełmska Biblioteka Cyfrowa | http://cyfrowa.chbp.chelm.pl/dlibra | not reachable. cyfrowa.chbp.chelm.pl, chbp.chelm.pl and chbp.pl do not resolve (also via 8.8.8.8). cyfrowa.bpchelm.pl is a different (pedagogical) library. Try FBC records. |
| `wejherowska` | Wejherowska Biblioteka Cyfrowa | https://www.omnia.ie/index.php | not reachable. omnia.ie is behind a bot wall; biblioteka.wejherowo.pl/dlibra gives 404 and the library site links only catalogues. |
| `bc_ormianska` | Cyfrowa Biblioteka Ormiańska | http://fundacjaormianska.pl/biblioteka | not reachable. biblioteka.fundacjaormianska.pl says 'Coming Soon'; bibliotekaormianska.pl is taken over by spam (do not visit). Related, different owner: archiwum.ormianie.pl (Polish Armenians virtual archive with parish register search; OAI https://ormianie.pl/oai/). |
| `bc_upjp2` | Biblioteka Cyfrowa Uniwersytetu Papieskiego | http://bc.upjp2.edu.pl/dlibra | not reachable. bc.upjp2.edu.pl timed out twice or more. Not the same: repozytorium.upjp2.edu.pl (DSpace 7.5, 995 items) and caak.upjp2.edu.pl (Krakow archdiocese digital archive, worth trying). |
| `drawsko` | Drawsko-Pomorska Biblioteka Cyfrowa | https://dlibra.kulturadrawsko.pl/dlibra | not reachable. dlibra.kulturadrawsko.pl timed out twice; kulturadrawsko.pl works but links no digital library (archived 'zasoby on-line' page gives 403). |
| `lbw_lublin` | Lubelska Biblioteka Wirtualna | http://lbw.lublin.eu/primo_library/libweb/action/search.do | not reachable. lbw.lublin.eu does not resolve; biblioteka.lublin.eu shows a server error or default page. Partner Teatr NN's biblioteka.teatrnn.pl/dlibra is behind a Cloudflare challenge. |
| `tarnowsko_galicyjska` | Tarnowsko-Galicyjska Biblioteka Cyfrowa | http://bc.cyfrowagalicja.pl/ | not reachable. Domain is parked (redirects to a marketplace); third-party registry sites say the Cyfrowa Galicja association was struck off in 2020. |
| `bbc_uw` | Bibliologiczna Biblioteka Cyfrowa | http://bbc.uw.edu.pl/dlibra | not reachable. Timed out several times at different times (curl, WebFetch); web search found no successor. |
| `du_uchodzstwo` | Repozytorium Dziennik Ustaw RP na Uchodźstwie | https://www.ecs.gda.pl/title,Jezyk,pid,506,lang,1.html | not reachable. ECS page gives 404; eprints.hist.pl does not resolve. Web search suggests the Sejm/government legal databases publish exile gazettes (not verified). |
| `kk_solidarnosc` | Cyfrowe Archiwum KK NSZZ Solidarność | http://solidarnosc.org.pl:8080/ | not reachable. :8080 times out on repeated attempts; main solidarnosc.org.pl works. |
| `miiws_historia_mowiona` | Historia mówiona Muzeum II Wojny Światowej w Gdańsku | https://historiamowiona.muzeum1939.pl/ | not reachable. historiamowiona.muzeum1939.pl timed out twice or more, although muzeum1939.pl still links it; ask the museum. |
| `orh_lectorium` | Otwarte Repozytorium Nauk Historycznych | http://repozytorium.lectorium.edu.pl/ | not reachable. repozytorium.lectorium.edu.pl and .pl refused the connection several times. List entries 126 and 127 give the same address. |
| `aan_galeria` | Archiwum Akt Nowych | http://www.aan.gov.pl/galeria | now in `szukajwarchiwach` (https://www.szukajwarchiwach.gov.pl/) |
| `ap_bialystok_galeria` | Archiwum Państwowe w Białymstoku | http://www.bialystok.ap.gov.pl/galeria | now in `szukajwarchiwach` (https://www.szukajwarchiwach.gov.pl/) |
| `ap_olsztyn_baza` | Archiwum Państwowe w Olsztynie | http://olsztyn.ap.gov.pl/baza/szukaj.php | now in `szukajwarchiwach` (https://www.szukajwarchiwach.gov.pl/) |
| `ap_przemysl_skany` | Archiwum Państwowe w Przemyślu | http://www.przemysl.ap.gov.pl/skany/ | now in `szukajwarchiwach` (https://www.szukajwarchiwach.gov.pl/) |
| `archiwum_osieckiej` | Publiczne Archiwum Cyfrowe Agnieszki Osieckiej | http://archiwumagnieszkiosieckiej.pl/ | now in `polona` (https://polona.pl/) |
| `morska` | Morska Biblioteka Cyfrowa | http://mbc.fundacjamorska.org | now in `sbc` (https://sbc.org.pl/dlibra) |
<!-- /table -->

## 7. Open APIs without an adapter

They answered scripts in Dec 2026. One request a second; `Kowalski` stands for the query. KRONIK@ needs the header
`Accept: application/json`; `cbdu` is OAI-PMH, which lists records and does not search.

<!-- table:apis -->
| Service | Request |
|---|---|
| KRONIK@ (`kronika`, other) | `https://kronika.gov.pl/search/?search=Kowalski&page_size=20 (Accept: application/json); https://kronika.gov.pl/objects/{id}/` |
| Zbiory Cyfrowe Muzeum Narodowego w Krakowie (`mnk_zbiory`, dmuseion) | `https://api-zbiory.mnk.pl/api/search/Object/page/1?maxPerPage=20&filter[phrase]=Kowalski` |
| Cyfrowe Muzeum Narodowe w Warszawie (`mnw`, dmuseion) | `https://cyfrowe-api.mnw.art.pl/api/search/Object/page/1?maxPerPage=20&filter[phrase]=Kowalski` |
| Zbiory Muzeum Śląskiego (`mzuk_slaskie`, dmuseion) | `https://api-zbiory.muzeumslaskie.pl/api/search/Object/page/1?maxPerPage=20&filter[phrase]=Kowalski` |
| Wirtualne Muzea Małopolski (`wmm`, dmuseion) | `https://api.muzea.malopolska.pl/api/search/Object/page/1?maxPerPage=20&filter[phrase]=Kowalski` |
| Repozytorium Uniwersytetu im. Adama Mickiewicza (`repo_amu`, dspace) | `https://repozytorium.amu.edu.pl/server/api/discover/search/objects?query=Kowalski` |
| Repozytorium Uniwersytetu Mikołaja Kopernika (`repo_umk`, dspace) | `https://repozytorium.umk.pl/server/api/discover/search/objects?query=Kowalski` |
| Repozytorium Uniwersytetu Rzeszowskiego (`repo_ur`, dspace) | `https://repozytorium.ur.edu.pl/server/api/discover/search/objects?query=Kowalski` |
| Repozytorium Uniwersytetu Kazimierza Wielkiego (`repo_ukw`, dspace) | `https://repozytorium-api.ukw.edu.pl/server/api/discover/search/objects?query=Kowalski` |
| PAUart – Katalog Zbiorów Artystycznych i Naukowych Polskiej Akademii Umiejętności (`pauart`, other) | `POST http://pauart.pl/api/search {"query":"Kowalski","docType":"artwork","pageRequest":{"pageNumber":0,"pageSize":20}}` |
| Cyfrowa Biblioteka Druków Ulotnych Polskich i Polski Dotyczących z XVI, XVII i XVIII wieku (`cbdu`, eprints) | `https://cbdu.ijppan.pl/cgi/oai2` |
<!-- /table -->

More hosts of the same kinds: `library_search.py libraries --platform dmuseion,dspace --json` (field `api`).
