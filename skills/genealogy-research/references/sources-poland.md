# Sources for today's Poland

Contents: 1. National sources · 2. By region (voivodeship) · 2a. Russian-partition administrative units ·
2b. Galicia: two rites, same-name villages · 2c. Upper Silesia · 2d. Availability notes (checked in sessions) · 3. Where books physically are ·
4. Place-name tools · 5. Access rules & offline requests

Status checked December 2026. Sites change — if a link fails, search for the site name.

## 1. National sources (try these for every Polish place)

| Source | What | Access | Machine access | Notes |
|---|---|---|---|---|
| **Szukaj w Archiwach** – szukajwarchiwach.gov.pl (National Digital Archive, NAC) | Scans + catalogue from ~30 Polish State Archives; parish duplicates and civil (USC) books for the whole country | Free, no login | No documented API; page viewer, per-image download | The official backbone. 70M+ scans published. Legacy PRADZIAD catalogue now appears through it. Search by place name + "akta stanu cywilnego" / "parafia". |
| **Geneteka** – geneteka.genealodzy.pl (Polish Genealogical Society, PTG) | Name index of births/baptisms, marriages, deaths; tens of millions of entries; sections for Ukraine, Belarus, Lithuania | Free | **None: never script it.** Hand-off links, or the paced browser in `ignore` mode (`search-recipes.md` §2) | Many rows link to scans. Volunteer transcriptions — verify against the scan. |
| **Metryki** – metryki.genealodzy.pl (PTG) | Scans of many parish/civil books, linked from Geneteka | Free (some need login) | None | |
| **Metryki.GenBaza** – metryki.genbaza.pl | Scans, strong for former German territories and parts of Russian partition | Free registration | None | User must log in themselves. |
| **FamilySearch** – familysearch.org | "Poland, Church Books, 1568–1990" images + catalogue of microfilmed Polish registers, some indexes | Free login | API closed to individuals | Catalogue search by place ("Poland, <województwo>, <town>") finds microfilms of books whose originals are in diocesan archives and are otherwise offline. Some images viewable only at FamilySearch centres/affiliate libraries. |
| **JRI-Poland** – jri-poland.org | Jewish vital-record index for all Poland | Free | None | |
| **Diocesan archives** (archiwum diecezjalne / archidiecezjalne) | Original parish books not transferred to state archives | Varies; mostly reading room or by letter | None | Older Catholic books are often here, especially pre-1808 and outside the Russian partition. Some publish inventories and a few publish scans. |
| **Population registers** (księgi ludności stałej / niestałej, księgi meldunkowe, with name indexes = skorowidze) | Households with relationships, birth dates and places, parents' names, moves in and out; a continuous 20–30-year view of a town or gmina | State Archives (town and gmina fonds); some units on szukajwarchiwach, many reading room only | None | The bridge when vital records are missing or a relationship is unclear: one register placed a supposed father and son in one household and ruled out "brothers". Search the fonds for "księga ludności" or "meldunk". |

## 2. By region

Partitions are approximate — borders moved; check the specific village.

| Voivodeship (Geneteka code) | Historical | Best online sources beyond the national ones |
|---|---|---|
| **wielkopolskie** (15wp) | Mostly Prussian (Posen); east part Russian (Kalisz, Konin, Słupca) | **BaSIA** basia.famula.pl (4M+ entries linked to scans, crowdsourced by WTG "Gniazdo"); **Poznan Project** poznan-project.psnc.pl (marriages 1800–1899 — best tool to find an emigrant's parish); Archion for Lutherans (Posen province books at EZA Berlin). |
| **pomorskie** (11pm) | Prussian (West Prussia), Kashubia | **PTG – Pomorskie Towarzystwo Genealogiczne** ptg.gda.pl indexes (Catholic + some civil); Pelplin and Gdańsk diocesan archives; Archion (West Prussia Lutheran books). |
| **kujawsko-pomorskie** (02kp) | Prussian (West Prussia, Bromberg) / Russian (Kujawy south of Vistula) | Geneteka; szukajwarchiwach (AP Bydgoszcz, Toruń); Archion for Lutheran. |
| **warmińsko-mazurskie** (14wm) | Prussian (East Prussia; Warmia Catholic, Masuria Lutheran) | Archion (East Prussia books at EZA Berlin); Olsztyn State Archive digital images; Warmia archdiocesan archive. Many Masurian Lutheran books are lost — check Archion's metadata. |
| **zachodniopomorskie** (16zp) | Prussian (Pomerania) | Pommerscher Greif e.V. source search (German society, index of where Pomeranian records survive); Archion; Koszalin-Kołobrzeg diocesan archive (holds some Protestant books too). |
| **lubuskie** (04ls) | Prussian / Brandenburg / Silesia | Zielona Góra diocesan archive (publishes a list of its metrykalia, incl. Protestant and some Standesamt books from former German parishes); Archion; szukajwarchiwach (AP Zielona Góra, Gorzów). |
| **dolnośląskie** (01ds), **opolskie** (08op) | Prussian Silesia (Habsburg before 1742) | szukajwarchiwach (AP Wrocław, Opole); Wrocław archdiocesan archive; Archion (Silesia Lutheran books at EZA Berlin); FamilySearch. |
| **śląskie** (12sl) | Prussian Upper Silesia / Austrian Cieszyn Silesia / Russian (Zagłębie, Częstochowa) | Geneteka; szukajwarchiwach (AP Katowice); Czech Opava archive for Cieszyn Silesia neighbours; Częstochowa archdiocese — FamilySearch collection + genealodzy.czestochowa.pl indexes (login). |
| **mazowieckie** (07mz), **Warszawa** (71wa) | Russian (Congress Poland) | Geneteka (very dense coverage); szukajwarchiwach (AP Warszawa and branches, AP Płock, Siedlce); Warsaw is its own Geneteka region. Civil-religious duplicates from 1808/1826 widely online. |
| **łódzkie** (05ld) | Russian | Geneteka; szukajwarchiwach (AP Łódź); Łódź archdiocesan microfilm scans viewable only in AP Łódź reading rooms. Large Lutheran (German) and Jewish populations in Łódź. |
| **lubelskie** (03lb) | Russian (Lublin, Chełm; Greek Catholic/Orthodox in the east) | **Lubgens** lubgens.eu; Geneteka; szukajwarchiwach (AP Lublin, Zamość, Chełm). **Biała Podlaska** RC parish (św. Anna) is *not* in Geneteka: state duplicates AP Lublin fonds 35/1645 (szukajwarchiwach, 1810–1923); parish originals in Bialska Biblioteka Cyfrowa (BBC dLibra). The Lublin Lutheran parish covered the whole province; its 1810–67 baptism index is online (lublin.luteranie.pl). |
| **podlaskie** (10pl) | Russian (Łomża, Suwałki, Białystok – Grodno gov.) | **Geneo / JZI** jzi.org.pl (Suwałki–Łomża indexes); Geneteka; Łomża diocesan archive; Łomża **Lutheran** register transcripts 1839–1899 on FamilySearch (catalogue koha:55003, "filmed backwards", index per year) — the Kolno–Łomża border zone had Masurian Lutheran migrants from Johannisburg (Pisz), so check East Prussian books (Archion) for the generation before; Węgrów Lutheran books were destroyed in WWI; Sadoleś filial on metryki (id2284, incl. alegaty). Białystok/Bielsk side = Grodno governorate, a different record system (sources-east.md). |
| **świętokrzyskie** (13sk) | Russian (Kielce, Radom) | Geneteka; szukajwarchiwach (AP Kielce, Radom); metryki.genbaza.pl has much Kielce material. |
| **małopolskie** (06mp) | Austrian (West Galicia); Kraków | Geneteka; szukajwarchiwach (AP Kraków); Kraków and Tarnów diocesan archives (mostly offline); Galicia Genealogy galicia-gen.com (Tarnów area). Galician books are tabular Latin → easy to read. |
| **podkarpackie** (09pk) | Austrian (Galicia); Greek Catholic villages in the east and south | Galicia Genealogy; Geneteka; szukajwarchiwach (AP Rzeszów, Przemyśl — Przemyśl holds many Greek Catholic books); Przemyśl RC archdiocesan archive; Gesher Galicia for Jewish. Families resettled in 1947 (Akcja Wisła) came largely from here — see §2b and sources-20th-century.md. |

## 2a. Russian-partition administrative units (for reading acts and finding archives)

- Congress Poland governorates after 1867: Warsaw, Kalisz, Kielce, Łomża, Lublin, Piotrków, Płock,
  Radom, Siedlce, Suwałki. **Siedlce governorate** counties: Siedlce, Biała, Garwolin, Konstantynów,
  Łuków, Radzyń, Sokołów, Węgrów, Włodawa. Before 1867 Biała and Radzyń belonged to Lublin gubernia
  (from 1845), and to Podlasie voivodeship/gubernia before that. In 1912 eastern counties (incl. Biała,
  Konstantynów, Włodawa) passed to the new Chełm governorate — check per county. Archives follow
  today's borders: Biała books are at AP Lublin, not AP Siedlce.
- Places just outside the Kingdom — Bielsk Podlaski, Białystok, Grodno — were in **Grodno governorate**
  (Russian Empire proper): metrical books with consistory duplicates (LVIA Vilnius, NIAB Grodno,
  AP Białystok microfilms), not Polish-model civil acts. Treat them as a different record system, and
  remember Бѣльскій can mean Biała as well as Bielsk (reading-records.md §8).
- 1808–1825: the Catholic parish priest was civil registrar for all Christians (Lutheran births of these
  years are in the Catholic civil register); separate Lutheran civil registers from c. 1826.
- Railway staff (Vistula Railways, Warsaw–Terespol line) moved between stations — search the parishes
  along the line.

## 2b. Galicia: two rites, same-name villages

- Most villages had a Roman Catholic *and* a Greek Catholic parish, often in different places. Find both:
  Słownik geograficzny entries give "par. rz.-kat." and "gr.-kat."; RC and Greek Catholic diocesan
  schematisms list villages per parish; Geneteka 09pk parish list.
- Mixed-rite families appear in either book; children's rite often followed the father's (sons) and
  mother's (daughters). Search both before declaring a negative.
- Greek Catholic books are in Latin, Polish or Ukrainian (Cyrillic); surname forms drift (-enko/-eńko,
  Cyrillic spellings).
- **Pin every village by county**: same-name villages are common (Chorostków in Kopyczyńce county vs
  Chorostków Polski near Halicz), and an index's "parish" may be the registering church rather than the
  home parish (Dorohów belonged to Wojniłów parish).
- East Galicia (now Ukraine): AGAD, TsDIAL (Lviv; fond 618 op. 2 RC, fond 201 Greek Catholic), DATO
  (Ternopil) — sources-east.md.

## 2c. Upper Silesia (Prussian 1742–1922/45): names, borders, civil registers, insurgents

- **Place names in layers**: Polish dialect/oral form, German name (Kandrzin), the 1934–37 Nazi
  renaming (Heydebreck O.S.), and today's official name (Kędzierzyn).
  Standesamt books of 1936–45 use the renamed forms. Resolve with GOV / Meyers / Kartenmeister and pin by
  Kreis (the same Polish name often exists in other voivodeships).
- **Civil registration**: Standesamt from 1 Oct 1874, German printed forms. In the parts that became Polish in
  1922 (Silesian Voivodeship) civil registration continued (USC): interwar acts are civil books, not
  civil-religious parish acts as in former Congress Poland. Catholic parish books run in parallel
  (Latin/German; Opole and Katowice dioceses; FamilySearch films for many). Standesamt books are in AP Opole,
  AP Katowice and branches (Gliwice, Racibórz) — search szukajwarchiwach for "Urząd Stanu Cywilnego <German
  name>" — or still at the USC if young. *(Recipes still to be validated in a real session.)*
- **1919–22**: three Silesian Uprisings (1919, 1920, 1921), plebiscite 20 Mar 1921, division 1922. Kreise
  such as Cosel, Oppeln, Gleiwitz stayed German; Pless, Rybnik, Kattowitz largely went to Poland. Insurgents
  and plebiscite activists from the German side often moved to Polish Silesia after 1922 (railways, police,
  administration): birth/marriage in AP Opole or Gliwice/Racibórz holdings, later life in AP Katowice.
- **Insurgent records**: family papers (Śląska Wstęga Waleczności i Zasługi or Krzyż na Śląskiej Wstędze
  diplomas, witness statements countersigned by former commanders, decorations-committee certificates) name
  the unit, places of service and comrades — transcribe them fully and treat the signatories as a FAN club.
  Archive routes: AP Katowice (insurgent and veterans' association fonds — Związek Powstańców Śląskich
  verification files; railway directorate personnel files), IPN Katowice (search the IPN inventory), CAW
  (decorations), Muzeum Powstań Śląskich (Świętochłowice).
- **Surnames** alternate between Polish and German spellings (Szymański/Schimanski, Wójcik/Woitschik); oral
  transmission garbles them — prefer the form in family documents and confirm in a marriage act.
- **Graves**: earth graves are often liquidated when the 20-year fee lapses; the cemetery burial register
  still records the burial — ask the cemetery administration.

## 2d. Availability notes (checked in real sessions, Dec 2026)

- **Siedlce** RC św. Stanisław: metryki.genealodzy.pl **id2135** (AP Siedlce zesp. 220), 1826–1924 and
  1938–1944 (1925–37 and 1945+ missing); well indexed in Geneteka. Act files are named by act range and an
  act can continue in the next file.
- **Lublin** cathedral (św. Jan): AP Lublin 35/1859 on szukajwarchiwach (1841–1907 checked). Lublin św. Paweł
  35/1860: books 1884–1924 and alegaty 1936–38 online; 1937 marriages and 1944 deaths not (FamilySearch DGS
  004431036 / 004431060, padlocked; index collection 1867931). Biskupice 35/1647; Wąwolnica 35/1950 (1914
  yes, 1929/1940 no); Zagłoba 1924–25 only; Biała parishes on szukajwarchiwach end 1923. Lublin parishes are
  not on metryki.genealodzy.pl.
- **Łódź region**: Gałków Duży and Brzeziny (1909 checked) on metryki.genealodzy.pl, not szukajwarchiwach;
  Skierniewice 1930s marriages not online.
- **Podkarpacie**: Stary Dzików (AP Przemyśl 56/2293) births end 1832; Tarnobrzeg-Dzików and Rozwadów not on
  szukajwarchiwach.
- **Route each record to the site that holds it** (this list, the Geneteka row's scan link, the metryki
  collection list) before assigning it to a helper.

## 3. Where books physically are (rule of thumb)

- **Russian partition 1808–~1940**: two copies of civil-religious acts — the parish copy (still in
  the parish or diocesan archive) and the duplicate (now in the State Archive) → usually online.
- **Prussian partition church books**: originals in parish/diocesan archives (Catholic) or EZA Berlin
  / Polish state archives (Lutheran, many lost); **Standesamt** (from 1874) books in state archives
  or still in USC if young.
- **Galicia**: originals in parishes/diocesan archives; duplicates for East Galicia (now Ukraine) in
  AGAD (Warsaw) and in Lviv (TsDIAL); some West Galician duplicates in state archives.
- **Interwar gap**: books of 1925–1945 are the least online almost everywhere (archival by law for
  marriages/deaths, but often not transferred or scanned). Check *alegaty* units, which are sometimes online
  when the act books are not; otherwise plan a kwerenda early.
- **Pre-1808 everywhere**: almost always church copies only → diocesan archives; FamilySearch
  microfilms are the main remote route.
- **Former eastern Poland (Kresy) civil records < 100/80 years**: Warsaw city civil registry
  (Archiwum Akt Zabużańskich) — request as a relative.

## 4. Place-name tools

- For 20th-century people and post-1945 moves, see sources-20th-century.md (resettlement paths, USC,
  cemetery databases).

- **Słownik geograficzny Królestwa Polskiego** (dir.icm.edu.pl/Slownik_geograficzny) — 19th-c.
  gazetteer: which parish (par.) and gmina a village belonged to.
- **Skorowidz miejscowości** (interwar) and Galician/Prussian gazetteers — digitised in
  regional digital libraries (WBC Poznań, DBC Wrocław, MBC Małopolska) and in Polona:
  search them with the `digital-library-search` skill.
- Geneteka's parish list per region (the "ladder" icon) shows which years are indexed.
- Diocesan **schematyzmy** list villages per parish by year: `digital-library-search`.
- Historical maps: the Polish geoportal and WIG maps; German Messtischblätter for Prussian lands.

## 5. Access rules & offline requests

- Birth books older than 100 years and marriage/death books older than 80 years are in State
  Archives and open to anyone without giving a reason; younger ones stay at the USC (civil registry
  office) and are issued to relatives.
- State Archives: reading-room access is free; a paid search ("kwerenda genealogiczna") can be
  requested by email if the book isn't online. Diocesan archives and parishes answer letters/emails;
  a donation is customary.
- When the trail goes offline, the report should name the archive, the fonds/parish, years, and a
  short Polish request the user can send.

**Requests that get answered** (in one project, three of the first three replies redirected the request):
1. **Online check first.** Look on szukajwarchiwach, metryki, FamilySearch (including padlocked films for a
   centre visit) and alegaty units. Mark drafts the check made unnecessary "outdated – do not send" and say why.
2. **Check the addressee**: does this archive hold the book (inventory, fonds page), does it take private
   genealogical queries (many diocesan archives don't), and what are its fees and backlog? If unsure, the
   first mail is a short holdings inquiry.
3. **Escalate in order** when one level can't help: State Archive reading room → its branch → diocesan
   archive → parish office → central church archive (e.g. EZA Berlin for Protestant books of the former
   Prussian eastern provinces; Congress Poland Lutheran books are in the state archives or AGAD) →
   FamilySearch centre.
4. **Keep it narrow**: act type, name variants in every script used, an act number or exact date if an index
   gives one, otherwise a small year window. Add "please also tell us whether the surname appears at all".
   A request narrowed from ten years to one date gets answered faster.
5. **Verify the postal and e-mail address on the archive's official site**, quote that page in the draft header,
   and log bounces (one address came from a decades-old article; one parish domain had changed).
6. If the archive has a web form, match the draft to the form's real fields. The user signs and sends; the
   draft has placeholders for address, relationship and fee, and `record_access.py` says who may order.
   Keep a status table over all drafts (sent, reference number, reply, expected delay, next step).
