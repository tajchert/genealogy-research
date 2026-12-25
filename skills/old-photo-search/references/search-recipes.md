# Photo search recipes

Contents: 1. Tool routing (what works from where) · 2. Query ladder · 3. Names to try · 4. By event, studio,
unit · 5. Reverse image search · 6. Aerial photos, maps, Street View history · 7. API recipes (tested) ·
8. Facebook and local groups · 9. Logging

Status Dec 2026. Routing legend: **curl/WebFetch** = plain HTTP works; **browser** = JavaScript app, use the
built-in browser; **user** = bot wall, login or human-paced use. Re-test once per host; don't loop.

## 1. Tool routing

| Site | curl / WebFetch | Browser | User | Notes |
|---|---|---|---|---|
| Europeana API (`api.europeana.eu`) | ✓ JSON | | | demo key `api2demo` rate-limited; own key is free |
| Wikimedia Commons API | ✓ JSON | ✓ | | send a User-Agent; licence in `extmetadata` |
| Wikidata API | ✓ JSON | | | alternative place names |
| Internet Archive advancedsearch | ✓ JSON | ✓ | | albums, yizkor books |
| dLibra OAI-PMH (`/dlibra/oai-pmh-repository.xml`) | ✓ XML | | | harvest, not search |
| dLibra result pages | 200 but list loads by JS | ✓ | | `…/dlibra/results?q=…&action=SimpleSearchAction&type=-6&p=0` |
| fotopolska.eu place pages | ✓ HTML | ✓ | | `/Siedlce`, `/Biała_Podlaska`; the site search form is a POST |
| Polona, FBC | 200 empty shell | ✓ | | JS apps |
| NAC (audiovis.nac.gov.pl) | ✗ Incapsula challenge with 200 | ✓ | maybe CAPTCHA | do not retry from scripts |
| szukajwarchiwach photo fonds | ✗ Incapsula | ✓ | CAPTCHA after bursts | |
| polska-org.pl | ✗ 403 | partly | ✓ | `site:` search via the user's Google |
| NYPL Digital Collections | ✗ Incapsula | ✓ | | |
| Library of Congress (`loc.gov`) | ✗ 403 | ✓ | | even `fo=json` is blocked for curl |
| Gallica, IWM, Mapire, TinEye, Virtual Shtetl, DPLA, Europeana pro site | ✗ 403 | ✓ / user | | |
| USHMM, Deutsche Fotothek, Mazowiecka BC | ✗ robots.txt closed | only in `ignore` mode | ✓ link | checked Dec 2026 |
| Yad Vashem, Czech, Lithuanian portals, Trove, NARA | 200 shell | ✓ | | JS apps; Trove API needs a key the user registers |
| Google Images/Lens, Bing, Yandex, TinEye | ✗ | user | ✓ | reverse image: §5 |

Always check the **body**, not the status: a `200` of ~850 bytes with `Incapsula` in it is a wall.

## 2. Query ladder (for a place)

1. **Place name in every form** (§3) × `fotografia | zdjęcie | pocztówka | widok | rynek | kościół | stacja`.
   Pre-war postcards are titled "Widok ogólny", "Rynek", "Pozdrowienia z …" ("Gruss aus …", "Привет из …").
2. **Federated first**: FBC and Europeana (they cover Polona + most libraries), then Commons category.
3. **Then the big archives** by place + year: NAC, the regional state archive (szukajwarchiwach), Muzeum Warszawy
   etc. (browser/user).
4. **Then place pages and community sites**: fotopolska.eu, polska-org.pl (user), local "dawne zdjęcia" groups.
5. **Then the object**: church, manor, school, railway station, bridge, factory, mill, synagogue, fire station —
   the building often has more photos than the street. Look up the Wikipedia/Zabytek.pl record for exact names.
6. **Then people**: surname + place + occupation ("Hofman Siedlce zegarmistrz") against local-press photos and
   *księgi adresowe* (`digital-library-search` skill); family-owned shops often appear on shop-front postcards.
7. If still nothing: record the negative per site (§9) and propose a letter to the local library/museum.

Use `scripts/photo_search_links.py` to generate steps 1–4 as one numbered table.

## 3. Names to try

- Modern name, pre-war or earlier Polish name (Brześć nad Bugiem = Brest; Nowa Aleksandria = Puławy
  1842–1918; check Wikipedia "dawna nazwa"), **German** (Breslau, Posen, Bromberg, Kattowitz), **Russian** 1870–1915 (Седлец,
  Влоцлавск, Ново-Александрія), **Yiddish/Hebrew** (Shedletz), **Ukrainian/Belarusian/
  Lithuanian** (Львів, Гродна, Vilnius/Wilno/Vilna).
- Wikidata gives dozens of alternates in one call: §7.
- Diacritics: search with and without (`Łódź`/`Lodz`, `Biała`/`Biala`); fotopolska accepts `Biała_Podlaska`.
- **Homonyms**: Sedlec (CZ) is not Siedlce (PL); `Wola`, `Zalesie`, `Podhorce` repeat everywhere. Add the
  county/powiat or a landmark and verify on the image (church tower, river) before accepting a hit.

## 4. By event, studio, unit

- **Event**: `OSP`, `straż pożarna jubileusz`, `Sokół`, `harcerze`, `Bractwo Kurkowe`, `dożynki`, `procesja Bożego
  Ciała`, `poświęcenie sztandaru`, `pierwsza komunia`, `matura`, class photos with year (`klasa 1932`). Add the
  school/parish name. Jubilee books of schools and fire brigades are in regional libraries (FBC).
- **Army**: unit name + year (`2 Pułk Strzelców Podhalańskich 1930`, `Legiony 1915`), Polona/NAC/CBW; for Russian
  and Austrian armies search the unit's German/Russian name; Wikimedia Commons has many unit photos.
- **Studio**: the stamp on the card ("FOT. J. MIECZKOWSKI / WARSZAWA") is the key. Search studio + town in
  Polona/FBC (*Kalendarz/Księga Adresowa* list photographers), Commons (`Category:Photographic studios in
  Poland`: https://commons.wikimedia.org/wiki/Category:Photographic_studios_in_Poland), and the web. A studio's
  years of operation bound the photo's date (see `dating-and-identifying.md`).
- **Emigrants**: ship and port (Hamburg, Bremen, Le Havre, Gdynia), `Dom Polski`, parish photo of the host
  town, the company/mine album (`Compagnie des Mines de …`), and the destination Polish press.

## 5. Reverse image search (user / browser only)

Give the user the three links; they open them with their own file or URL. Never upload a living person's photo.
- Google Lens: https://lens.google.com/ (upload or paste image URL) — works for buildings and postcards.
- Yandex Images: https://yandex.com/images/ — strongest on Eastern Europe, faces and buildings; read what it
  returns as *similar*, not identical.
- TinEye: https://tineye.com/ — exact/near-duplicate matches; 403 to scripts, fine in a browser.
- Bing Visual Search as a fourth option.
A hit shows **where the same scan was published**, not who is in it. Prefer the earliest, best-credited
copy; the original archive record beats a Pinterest copy.

## 6. Aerial photos, maps, Street View history

- **Geoportal archival orthophotos**: https://mapy.geoportal.gov.pl/imap/Imgp_2.html — pick the layer
  "ortofotomapa" → historical years; zoom to the village. Good for the layout of a farmstead before collectivisation
  or before a dam/open-pit mine removed the village.
- **Historical maps** in context (not photos): Mapire https://mapire.eu/en/ (Habsburg surveys, 403 to scripts),
  the main skill's gazetteers.
- **Google Street View history**: in the user's browser, open Maps → street → clock icon "Zobacz więcej dat"
  to compare 2008–today. Street View covers the present; for the past use postcards.
- **Archival air photos beyond Poland**: national mapping agencies; ask the user for the country.

## 7. API recipes (tested Dec 2026)

```bash
# Europeana: images of Siedlce, 1900-1939, with provider and rights
curl -g -s "https://api.europeana.eu/record/v2/search.json?wskey=api2demo&query=Siedlce&qf=TYPE:IMAGE&qf=YEAR:%5B1900%20TO%201939%5D&rows=5&profile=standard" \
  | python3 -c 'import sys,json;[print(i["title"][0],"|",i["dataProvider"][0],"|",i.get("rights",[""])[0],"|",i["edmIsShownAt"][0]) for i in json.load(sys.stdin)["items"]]'

# Commons: files matching a search, with licence and credit
curl -s -A "photo-search/1.0" "https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=Siedlce&gsrnamespace=6&gsrlimit=5&prop=imageinfo&iiprop=url%7Cextmetadata&format=json"

# Commons: files in a place category
curl -s -A "photo-search/1.0" "https://commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:Siedlce&cmtype=file&cmlimit=50&format=json"

# Wikidata: alternate names of a place (labels in all languages: wbgetentities&ids=Q319813&props=labels|aliases)
curl -s "https://www.wikidata.org/w/api.php?action=wbsearchentities&search=Siedlce&language=pl&format=json&limit=3"
```

Same calls through `photo_search_links.py --fetch`. Observed for "Siedlce": Europeana returns tens of items
(many are maps and prints), Commons file "Brama miasta Siedlce w latach 1912–1914.jpg" (Public domain, credit
polska-org.pl). Treat counts as indicative; re-run with synonyms.

## 8. Facebook and local groups (user only)

Groups like "Stare zdjęcia <town>" often hold the exact photo you need, but they are not searchable by tools
and their terms forbid scraping. Offer the user a short post to paste (in Polish/local language):
"Szukam zdjęć rodziny <nazwisko> z <miejscowość>, lata 1920–1940; poszukuję też zdjęć <obiekt>. Za wszelką
pomoc dziękuję." Ask them to bring back: the post link, author's name/handle, date, and the photographer's
permission to reuse. Treat as `lead` until a caption or provenance is verified.

## 9. Logging

Log every search, **including zero hits**, in `findings.json` → `log` (or `photo_log.md`): portal, query
string, years, date, result ("0 hits", "12 hits, 2 relevant"), `coverage_checked` (yes when the portal's
collection description includes that region/period; no otherwise). A zero on Polona does not mean "no photo exists".
