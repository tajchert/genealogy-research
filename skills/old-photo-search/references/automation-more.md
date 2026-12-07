# More photo portals: PastVu, Herder-Institut, Bildarchiv Ostpreußen, Wien Museum

Contents: table · PastVu · Herder-Institut · Bildarchiv Ostpreußen · Wien Museum · walls and limits

All four are plain-HTTP adapters (stdlib only, no key, no browser) in `scripts/portals/`; run them with
`photo_search.py --portals pastvu,herder,ostpreussen,wienmuseum`. Each was found by logging the site's own
requests with Playwright, then replayed with `urllib`. All rows: **checked Dec 2026**.

| id | needs | what works | speed | quirks | manual URL |
|---|---|---|---|---|---|
| `pastvu` | api | geo search around a point, `years` filter server-side, author/source/description per photo | ~1 s per call, 30 photos per call | no text search: `--place` is geocoded (Wikidata, then Nominatim) or given as `lat,lon[,radius_m]`; 5 km default radius | `https://pastvu.com/?q={q}` |
| `herder` | api | full-text list search, 40 per page, record data sheet via `--fetch-text` | ~0.3 s | fuzzy matching; no date filter (years applied to "Entstehung" afterwards); Anubis bot check | `https://bildkatalog.herder-institut.de/bildkatalog/index/index?searchfield_parameter={q}` |
| `ostpreussen` | api | text + `years` filter server-side, all matching ids at once, details for the first `limit` | ~1 s per call, 2 calls | East Prussia only (Memelland, Danzig, Warmia on the edge); German historical names work best | `https://www.bildarchiv-ostpreussen.de/suche/index.html.de?qp=searchtext%3D{q}` |
| `wienmuseum` | api | typo-tolerant full text, `years` filter server-side, CC0 flag, museum's citation | ~0.2 s | needs the site's public search key, read from its own JS at run time | `https://sammlung.wienmuseum.at/suche/?fullText={q}&layout=NORMAL` |

None of the four needed `manual`; no CAPTCHA or login was met. Images belong to their sources: link and credit,
do not copy (details per portal below).

## PastVu (`pastvu`)
- Open JSON API `https://pastvu.com/api2?method=…&params={json}`: `photo.giveNearestPhotos` (point, `distance`
  in metres, `year`/`year2`, `limit` ≤ 30, `skip` for paging) and `photo.giveForPage` (uploader, source
  archive, description, regions). The top 8 hits are enriched with the second call; the rest carry only
  title, year and geo.
- The only geo search in the skill, so use it for "what did this town look like": `--place Siedlce`. Name
  to point: Wikidata `wbsearchentities` then the first item with a coordinate (P625); Nominatim only as a
  fallback. If neither finds it the run says so; pass the point yourself.
- Literal point: `--place "52.1676,22.29"` or with a radius `--place "52.1676,22.29,3000"` (metres,
  default 5000). `extra.distance_m` is the distance from that point, `extra.original` the full-size file.
- Many photos are scans from state archives (NAC audiovis, Polona, Commons): `holder` shows the source link,
  follow it for the archive signature. Rights: CC BY-NC on PastVu, credit uploader and original source.
- Alt-name forms of one place (`--alt`) resolve to the same point, so the adapter asks once per run.

## Herder-Institut Bildkatalog (`herder`)
- Server-rendered HTML. `GET …/index/index?searchfield_parameter=<q>&newperspective=list&offsetpage=<n>`
  gives 40 records per page (the adapter reads up to 6 pages). Record = Motiv, Entstehung, medium,
  Sammlung, Inventarnummer; permalink `…/iv/<Inventarnummer>` is in `extra.permalink`.
- `--fetch-text` loads the record page: caption as written on the original (Originalbeschriftung), places
  (Orte), rights and licence (often CC BY-SA 4.0 for the newer holdings).
- Strong on Danzig, East and West Prussia, Silesia, Pomerania, Posen, Baltic, Bohemia/Moravia; German names
  and historic terms work best. Mazovia and the Lublin region have only a few records (Lublin: ~620).
- The search is fuzzy: a rare name like "Siedlce" returns "Siedlung", "Zedlitz" and similar (61 junk hits).
  Read the Motiv before trusting a hit; use `"exact phrase"`, `+must`, `-not`, `word*` from the site's help.
- **Anubis**: the site challenges clients whose User-Agent claims to be a browser (the shared `Http` UA
  starts with "Mozilla/5.0"), and lets plain tool user agents through. The adapter sends its own honest tool UA
  for this host and never solves or skirts a challenge: if a "Making sure you're not a bot" page still
  comes back it raises `WallError` and the manual URL is shown. If this stops working, use the manual link.
- `years` is applied to the Entstehung text after download (undated records are kept).

## Bildarchiv Ostpreußen (`ostpreussen`)
- Two AJAX calls behind the search page: `GET /suche/ajax/ajax_getpicids.pl?searchtext=…&von=…&bis=…&json=1`
  returns every matching id (words ANDed over titles DE/PL, description, historic and modern place names,
  authors); `POST /suche/ajax/ajax_getdbdata_suche.pl` (`relation=bildinfos_json`, ids joined by `_`)
  returns parallel arrays for the first `limit` ids.
- The year filter works on the photo year: Tilsit 7654 → 5761 hits with 1900–1939 (proved in the raw API).
  `extra.total_matches` shows how many records match in all.
- Coverage is East Prussia, so a Mazovian place returns 0 hits; use the German name (Tilsit, Allenstein,
  Lötzen). `extra.source_info` links the page of the contributing archive or person (`filesource`).
- Images are © of the sources named in the record: link and credit only.

## Wien Museum Online Sammlung (`wienmuseum`)
- The collection site is a Vue app on Meilisearch: `POST /indexes/public-objects-de/search` with
  `{"q","filter","offset","limit"}` and an `Authorization: Bearer <key>` header. The key is the public,
  search-only key the site's own JavaScript gives every visitor; the adapter reads it at run time
  (`/suche/` → `main.<hash>.js` → chunk map → `search.<hash>.js`, 1.3 MB one-time download, cached). Nothing
  is stored in the repo. If the site changes and discovery fails you get a `FetchError`; set
  `WIENMUSEUM_SEARCH_KEY` (copy it from the browser's network tab) or use the manual link.
- `years` is applied server-side (record date range overlaps yours): Lemberg 55 → 31 with 1900–1939.
- Good for Vienna and Austro-Hungarian material: Lemberg war postcards, Galician refugees, Vienna
  topography. Open-content records show `CC0 (open content)` in `rights` and are the safest to reuse;
  `extra.full` is the full-size JPG; `--fetch-text` returns the museum's suggested citation.

## Walls and limits
- No hard walls: Herder's Anubis check is the only protection met, and only for browser-style User-Agents.
- Politeness: ≥ 1 s per host (shared `Http`), nothing loops. PastVu enrichment is capped at 8 extra calls.
- Not done: PastVu text search (the site has none), a date filter for Herder in the URL (none exists), Nominatim
  live proof (Wikidata always answered).
