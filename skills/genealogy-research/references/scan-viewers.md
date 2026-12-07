# Reading scans in the browser

The site viewers are slow and hard to drive; real sessions got everything done with small JavaScript
helpers run in the browser's javascript tool. Tested patterns are bundled in `assets/browser/`:

| File | Run on | Gives |
|---|---|---|
| `viewer.js` | any site | `V.view(src,{w,x,y,filter,rotate})` one image with pan/zoom; `V.crops(items,{x,y,w,h,cw,ch})` the same region of many images as a labelled contact sheet; `V.close()` |
| `szukaj.js` | www.szukajwarchiwach.gov.pl | `SZ.listUnits(zespol)`, `SZ.grab(unit)` (scan no. → image hash, cached by unit), `SZ.src(unit,n,'_max'|'_mid')`, `SZ.last(unit,k)` |
| `metryki.js` | metryki.genealodzy.pl | `MG.files(id,year,kt)`, `MG.actFile(id,year,kt,actNo)`, `MG.indexFiles(...)`, `MG.src(id,year,kt,file)` |
| `familysearch.js` | www.familysearch.org (user signed in) | `FS.film(dgs)` lists a film's images, `FS.src(dgs,i)` full size, `FS.thumb(dgs,i)` |
| `download.js` | any signed-in tab (desktop app) | `DL.save(url,name)`, `DL.batch(items, gap)` — save files to the user's Downloads, then stage them via the device bridge |

How to load: `cat "$S/assets/browser/viewer.js" "$S/assets/browser/szukaj.js"` and pass the text to the
javascript tool on a page of that site. Helpers vanish on every navigation or new tab — re-paste them
(check with `typeof SZ`). The szukaj helper caches unit maps in localStorage, so re-pasting is cheap.
These helpers were consolidated from session code; if a site changed its markup, fix the selector
rather than falling back to the site's viewer.

**Use the bundled helpers even in a long or resumed chat** where earlier turns or old briefs defined
their own (`grab`, `view`, `thumbs`…). Old session code spread old bugs: viewers that replaced the page
body, caches keyed by year (parishes overwrote each other), unit-list URLs missing parameters.
- Find units with `SZ.listUnits(<fonds>)` — it carries the full portlet URL; a shortened
  `?_Zespol_delta=200&_Zespol_cur=N` returns no rows, which once led to probing 20 sequential unit ids
  (exactly what triggers the bot check). For a unit id already in your notes use `SZ.unitInfo(id)`.
- Another helper's (or an earlier session's) unit map sits in localStorage on the same origin: after
  re-pasting `szukaj.js`, `SZ.src(unit, n)` works at once with no page loads — the cheapest way for the
  main session to re-read a scan a helper reported.
- Contact sheet across several units (≤ 60 thumbnails):
  `V.crops([[123450,14,30],[123451,14,30]].flatMap(([u,a,b])=>Array.from({length:b-a+1},(_,i)=>[u%1000+':'+(a+i), SZ.src(u,a+i,'_mid')])), {cw:95,ch:130})`

## The reading loop

1. Load helpers → find the unit (szukaj: `SZ.listUnits(<fonds id>)`, pick the year/type row;
   metryki: `MG.files(id, year, kt)`; FamilySearch: catalogue → DGS number → `FS.film(dgs)`).
2. Map the unit once (`SZ.grab(unit)`).
3. **Find the index**: check the collection for a separate index before paging through acts.
   Within the book, contact-sheet the last ~10 scans of the year, or the scans after each section's
   closing protocol: `V.crops(SZ.last(u,10).map(n=>[n,SZ.src(u,n,'_mid')]),{cw:170,ch:230})`.
4. Read the index under the letter (zoom on it), note the act number.
5. Estimate the act's scan by ratio from a known act, open it: `V.view(SZ.src(u,n),{w:2600,x:…,y:…})`,
   screenshot, then zoom further on the part you need.
6. Transcribe with the checklist in `reading-records.md` §7; cite unit, scan and act.

## Zoom and legibility

- The viewport is ~1700 CSS px wide and screenshots are scaled down, so render wide: `w` 2500–4000 for
  normal hands, up to 10000 for faint text, and pan with `x`/`y`.
- If a row is unreadable, check whether you have the full-resolution image or a preview. Where
  allowed, open the original, then crop the target row and its decisive columns. Keep the header and
  full page for alignment when multiple entries share a name.
- `filter:'contrast(1.6)'` (or `contrast(1.8) grayscale(1)`) for faded ink.
- `rotate:90` / `-90` for vertical marginal notes.
- The screenshot tool's zoom action on a small region helps with single words.
- Text lost in the binding: open the *other* copy (szukaj state duplicate vs metryki/BBC/FamilySearch
  parish original) — the gutter falls differently. Never complete a hidden word by guesswork
  (`reading-records.md` §8).

## Book layouts by era (where things are)

- **Congress Poland, Polish era (to 1867)**: one volume per year (births, marriages, deaths), often two
  pages per scan; births → births index → marriages → closing protocol → marriage index → deaths →
  deaths index. Pre-1860 indexes are sometimes chronological or missing — then read act margins.
- **Russian era (1868–1917)**: usually one page per scan; each section ends with "Алфавитный списокъ /
  Реестръ / Регестръ".
- **Galicia**: tabular books, usually separate volumes per type and village group; indexes by village.
- **Prussian church books / Standesamt**: printed forms; Standesamt books have an annual index at the end.
- FamilySearch films may be "filmed backwards" or hold several books — read the catalogue note and the
  first images.

## Images for deliverables (gallery of records)

Render the act with `V.view(src,{w:3000,x,y,filter:'grayscale(1) contrast(1.15)'})`, take a screenshot at
scale 1, then copy the newest `/tmp/claude-tool-results/*/…blob-*.jpg` (`ls -t | head -1`) into the
working folder and crop with PIL (≈200–380 dpi on A4). Don't move images as base64 through javascript_tool
output — large results get cut off. Building a gallery is also a re-read: one gallery pass caught a
misread witness name that had carried a kinship argument for five sessions.

## Etiquette

- szukajwarchiwach: list units once, map each unit once with gaps, then use only the image server;
  contact sheets ≤ 60 thumbnails. (In one later session ~70 page fetches in a turn passed without a check —
  keep the rules, but don't stop working just because a check might come.) On `'BLOCKED'`, stop and ask the user to tick the check in the
  browser pane; open a fresh tab afterwards if the old one stays stuck.
- One browser tab per helper; never touch another helper's or the user's tab.
- FamilySearch: only after the user signs in; respect padlocks.
