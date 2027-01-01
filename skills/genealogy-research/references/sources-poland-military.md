# Polish military records: WBH / CAW

Contents: what is there · search the database · search the card drawers · reference numbers · order the file · cross-checks.
The portal was checked in a browser in December 2026. Points marked (reported) come from forums or guides.

Wojskowe Biuro Historyczne (WBH, Warsaw-Rembertów) holds the Central Military Archive (Centralne Archiwum Wojskowe, CAW).
Its free portal needs no login and has **two separate finding aids: search both**. An entry often gives the full birth date,
birthplace and father's name, so it can settle a birth year or lead to a parish. Try it for every man born about 1860-1927, and for women in the independence
movement or the army's civilian staff.

Access: a normal browser opens it; scripts and WebFetch get a bot challenge. Stay in the browser, 1-2 s between pages, and hand over
to the user if a CAPTCHA appears. Sources `pl-wbh-personnel` and `pl-wbh-cards` (`record_sources.py --show`).

## What is there

Personnel database, 593,000 entries (Dec 2026). `kategoria_bazy_osobowej` values:

| Value | Category | Entries |
|---|---|---|
| 1 | Personnel and decoration files, mostly 1918-1939 | 119,307 |
| 2 | Registered at district draft offices (RKU) 1945-1947 | 17,452 |
| 3 | Greater Poland insurgents | 19,772 |
| 4 | Returned from the Polish Armed Forces in the West 1945-1948 | 89,874 |
| 5 | Killed, missing and died in those forces | 8,648 |
| 6 | Wojskowa Komisja Archiwalna (copies from ex-Soviet archives, incl. prisoners of 1939) | 196,929 |
| 7 | Graduate albums of a military college (WSWoj) | 1,277 |
| 9 | AK and BCh members who came forward | 21,365 |
| 10 | Haller's Army (often emigrants to the USA or France) | 30,203 |
| 12 | Passport section of the Ministry of Military Affairs 1918-1921 | 2,147 |
| 13 | Military settlers in the east | 15,427 |
| 14 | Recruiting points Sielce, Sumy, Zhytomyr | 71,086 |

Card drawers (kartoteka personalno-odznaczeniowa): 348 scanned drawers, surnames **F to Ż only**, about 1,600-1,800 cards each. For A-E
there is only the database. The same search page also has soldiers interned in Hungary and an inventory of processed fonds.

Not here: service files of the Polish forces in the West (UK Ministry of Defence, request on GOV.UK; check the current procedure). Most AK
soldiers: IPN, Warsaw Rising Museum. Expect less for private soldiers before 1939 than for officers, NCOs and decorated men.

## Search the database

`https://wbh-wyszukiwarka.wp.mil.pl/pl/skany/wyszukiwarka_bazy_personalne/?nazwisko=Haller&imie=&imie_ojca=&miejsce_urodzenia=&kategoria_bazy_osobowej=&sygnatury=&strona=1`

- Surname matches any part of the name, in any case: a stem `Sosnkowsk` finds -ski and -ska. `*` and `%` don't work.
- **Diacritics count**: `Smigly` gives 0, `Śmigły` 3. Try Ł/L, Ó/O and the German or Russian-style spellings, or a stem without the letter.
- 25 rows a page, next page `&strona=2`. A page past the end repeats the last rows, so read the count ("wyświetlono 1-25 z N").
  Narrow a common surname by `imie`, then `imie_ojca` or `miejsce_urodzenia`; parts of words work there too.
- No birth-year filter: unknown parameters are ignored silently. Read the years in the list.
- One man can have several entries (pre-war file, 1945 registration, return from the West). Open "Detale" for each: it adds the rank.
  Fields are often empty or badly transcribed, so match on at least two of date, birthplace and father.
- A "Dostępne dokumenty" block on the detail page is a **free full scan**. Seen for Virtuti Militari files (I.482) and generals and notables (I.480); most
  other entries give only a reference number.

## Search the card drawers

**A zero in the database is not a negative for F-Ż**: in one project three men with no database entry had a card. The filing is alphabetical but not indexed.

1. On `https://wbh-wyszukiwarka.wp.mil.pl/pl/skany/wyszukiwarka_zaawansowana/` pick the drawer whose range covers the surname. Open
   `.../pl/skany/wyszukiwarka_kartoteka_personalno_odznaczeniowa/?szufladka=PIET-PIN&strona=N` (values without diacritics).
   A name on a boundary: check both drawers. L is filed before Ł.
2. Binary search on `strona`: 25 cards a page, about 70 pages, so at most 7 steps. Read the thumbnails (`<file>.300x200.jpg`), then open the
   full card (without `.300x200`). In some drawers the file name holds the name and birth year (`Fajkes_Jan_1893__...`).
3. Read every card of the surname, both spellings: sons, brothers and wives sit next to each other. Relatives you didn't look for are leads.
4. Don't guess image addresses: naming differs per drawer and the numbers have gaps. Take them from the page.
5. Save the card before closing the browser tab (some built-in browsers delete downloads with the tab). Cite: "WBH, kartoteka personalno-odznaczeniowa,
   drawer PIET-PIN, file Piet_Pin_2461" plus the reference on the card.

A card can show name, birth date and place, parents, address, trade, alias and file numbers; some have only a name and number. The stamp
"ODRZUCONO" means a rejected Independence Cross or Medal application: that file also exists and tells a life story. Cards were sometimes
written on reused paper, so a unit stamp alone doesn't prove his unit.

## Reference numbers

| On the entry or card | Meaning |
|---|---|
| AP + number, I.481 | Personnel file 1918-1939: service sheets, CV, sometimes birth and marriage certificates and photos |
| KN / MN + date | Independence Cross / Medal; date of the award decree. Application with CV and witnesses |
| Odrzuc. + date | The same, rejected; stamp date |
| KW | Cross of Valour application, 1920-1923; often no birth data |
| I.482 | Virtuti Militari |
| I.480 | Generals and notable persons |
| II.56 | RKU registration 1945-1947: usually a sheet or two, CV |
| II.53, IV.501.2 (k. = leaf) | Returned from the West 1945-1948: II.53 questionnaires, some with photo; IV.501.2 apparently registers (reported) |
| VIII.800-811 | Copies from ex-Soviet archives, by country or group; 801 is prisoners of 1939, 802 Poles taken to the USSR after 1944. Not court files as such |

Other prefixes (e.g. I.123.9, I.487): quote them as they stand and ask the archive; don't guess.

An index entry or card is derivative. It gives a lead or supports a date; the label follows `methodology.md`. Order the file for the CV and certificates.

## Order the file

- **Don't send a genealogical enquiry**: WBH's form says "WBH nie wykonuje kwerend osobowych w celach genealogicznych". Ask instead for
  **paid copies of a unit you already identified**; this needs no visit.
- Take the forms (zgłoszenie, rewers, copy order: annexes 1, 4, 5, 6) from https://wbh.wp.mil.pl/udostepnianie/zasady-korzystania-z-zasobow/.
  One rewers per file, full reference; no number in the database: take it from the card. The user signs them and e-mails scans to
  wbh.pracownia@ron.mil.pl. General contact: wbh.informacja@ron.mil.pl. Confirm both on the site first.
- **Some files are closed.** Check wbh.wp.mil.pl/centralne-archiwum-wojskowe/materialy-nieudostepniane/ before ordering; on 27 Dec 2026 the list
  included personnel and decoration files 1918-1939 for surnames in F.
- Copies come by post on CD/DVD or paper after payment (the access page), though section 10 of the rules mentions scans sent electronically: ask. The enquiry form quotes 2 zł per A4 page; ask for a quote.
- Access is open to anyone who asks, with exceptions for protected data. In the reading room (book ahead) own photos are free for private,
  non-commercial use. Foreigners add annex 2 at least 21 days before a visit. For publishing a scan, ask WBH.

## Cross-checks

- Officers: Rocznik Oficerski 1923, 1924, 1928, 1932 (seniority, unit; digital libraries). Decorations: Dziennik Personalny MSWojsk, Monitor Polski.
- Legionnaires: Piłsudski Museum database (birth date and place, unit, service), searchable with Silesian insurgents, losses 1918-20
  and officers of 1921: `pl-zolnierze-niepodleglosci`.
- Greater Poland Uprising: `pl-powstancy-wielkopolscy` (participants) and `pl-powstancy-krzyz` (decorated later): both often give parents and birthplace.
- Silesian uprisings: `pl-powstancy-slascy-opole` gives the archive file and page for each name.
- 1863-64: `pl-powstancy-styczniowi`. Austro-Hungarian army 1914-18: `at-des-verlustlisten` (home village, birth year). Ukrainian forces
  1917-24: `ua-geroika`. Polish airmen in Britain: `gb-listakrzystka` (user only).
- Earlier service in the Russian army: `sources-russia-military.md`.
- Dead of 1918-1920: straty.genealodzy.pl, `pl-ptg-legiony`. Prisoners and deportees: `sources-east.md`.
- MyHeritage's "Poland, Military Personnel" index looks similar (source not confirmed; user only). A hit there: repeat the search here.
