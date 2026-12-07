# More photo portals: PastVu, Bildarchiv Ostpreußen, Wien Museum (and Herder-Institut, manual)

Contents: table · PastVu · Herder-Institut (manual) · Bildarchiv Ostpreußen · Wien Museum · walls and limits

Three are plain-HTTP adapters (stdlib only, no key, no browser) in `scripts/portals/`; run them with
`photo_search.py --portals pastvu,ostpreussen,wienmuseum`. Each was found by logging the site's own
requests with Playwright, then replayed with `urllib`. `herder` is **manual unless `--robots ignore`**: its robots.txt closes the whole site
to automated clients. All rows: **checked Dec 2026**.

| id | needs | what works | speed | quirks | manual URL |
|---|---|---|---|---|---|
| `pastvu` | api | geo search around a point, `years` filter server-side, author/source/description per photo | ~1 s per call, 30 photos per call | no text search: `--place` is geocoded (Wikidata, then Nominatim) or given as `lat,lon[,radius_m]`; 5 km default radius | `https://pastvu.com/?q={q}` |
| `herder` | manual unless `--robots ignore` | nothing: robots.txt (`Disallow: /` for `*`, Claude agents named) closes the site to automated clients; the runner prints the link | n/a | fuzzy matching; no date filter | `https://bildkatalog.herder-institut.de/bildkatalog/index/index?searchfield_parameter={q}` |
| `ostpreussen` | api | text + `years` filter server-side, all matching ids at once, details for the first `limit` | ~1 s per call, 2 calls | East Prussia only (Memelland, Danzig, Warmia on the edge); German historical names work best | `https://www.bildarchiv-ostpreussen.de/suche/index.html.de?qp=searchtext%3D{q}` |
| `wienmuseum` | api | typo-tolerant full text, `years` filter server-side, CC0 flag, museum's citation | ~0.2 s | needs the site's public search key, read from its own JS at run time | `https://sammlung.wienmuseum.at/suche/?fullText={q}&layout=NORMAL` |

No CAPTCHA or login was met on the other three. Images belong to their sources: link and credit,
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

## Herder-Institut Bildkatalog (`herder`) — manual
- **Manual unless `--robots ignore` since Dec 2026**: robots.txt is `Disallow: /` for every agent and names Claude's user agents, so the
  adapter makes no request; `search()` raises `WallError` carrying the one-click link and the runner prints it.
  The user searches in their own browser: `…/index/index?searchfield_parameter=<q>` (`--explain` shows the link).
- Worth the click: strong on Danzig, East and West Prussia, Silesia, Pomerania, Posen, Baltic, Bohemia/Moravia;
  German names and historic terms work best. Mazovia and the Lublin region have only a few records (Lublin: ~620).
- The search is fuzzy: a rare name like "Siedlce" returns "Siedlung", "Zedlitz" and similar. Read the Motiv before
  trusting a hit; the site's help allows `"exact phrase"`, `+must`, `-not`, `word*`. No date filter: read "Entstehung".
- The record page shows the caption as written on the original (Originalbeschriftung), places (Orte), rights and
  licence (often CC BY-SA 4.0 for the newer holdings): ask the user to paste what matters.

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
- Herder is closed by robots.txt (manual unless `--robots ignore`); no wall was met on the other three.
- Politeness: ≥ 1 s per host (shared `Http`), nothing loops. PastVu enrichment is capped at 8 extra calls.
- Not done: PastVu text search (the site has none), Nominatim
  live proof (Wikidata always answered).
