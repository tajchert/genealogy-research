# Reading scans in the browser

Drive the sites with the bundled JavaScript helpers in `assets/browser/`, run in the browser's javascript tool, not with the
sites' own viewers:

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
If a site changed its markup, fix the selector rather than falling back to the site's viewer.

**Use the bundled helpers even in a long or resumed chat** where earlier turns or old briefs defined their own (`grab`,
`view`, `thumbs`…): old session code spread old bugs.
- Find units with `SZ.listUnits(<fonds>)`: it carries the full portlet URL (a shortened `?_Zespol_delta=200&_Zespol_cur=N`
  returns no rows). Never probe sequential unit ids: that triggers the bot check. For a unit id already in your notes use
  `SZ.unitInfo(id)`.
- Another helper's (or an earlier session's) unit map sits in localStorage on the same origin: after
  re-pasting `szukaj.js`, `SZ.src(unit, n)` works at once with no page loads — the cheapest way for the
  main session to re-read a scan a helper reported.
- Contact sheet across several units (≤ 60 thumbnails):
  `V.crops([[123450,14,30],[123451,14,30]].flatMap(([u,a,b])=>Array.from({length:b-a+1},(_,i)=>[u%1000+':'+(a+i), SZ.src(u,a+i,'_mid')])), {cw:95,ch:130})`

## The reading loop

**Context cost**: look at scans with an image-only screenshot. A page snapshot also returns page text and the accessibility tree
(15–20k characters a call): check state with a line of JavaScript instead. More than about 10 scans to survey: a reader
helper. Before a fact becomes Proven the main session opens that act's scan itself (`methodology.md` → When a fact is Proven).

**Long range**: first open 4–6 scans spread over it and write down the order (by year, village or act type) and where the
registration year starts (some run spring to spring). Plan from that, not from the unit title.

1. Load helpers → find the unit (szukaj: `SZ.listUnits(<fonds id>)`, pick the year/type row;
   metryki: `MG.files(id, year, kt)`; FamilySearch: catalogue → DGS number → `FS.film(dgs)`).
2. Map the unit once (`SZ.grab(unit)`).
3. **Find the index**: contact-sheet the last ~10 scans of the year, or the scans after each section's
   closing protocol: `V.crops(SZ.last(u,10).map(n=>[n,SZ.src(u,n,'_mid')]),{cw:170,ch:230})`.
4. Read the index under the letter (zoom on it), note the act number.
5. Estimate the act's scan by ratio from a known act, open it: `V.view(SZ.src(u,n),{w:2600,x:…,y:…})`,
   screenshot, then zoom further on the part you need.
6. Transcribe with the checklist in `reading-records.md`; cite unit, scan and act.

## Zoom and legibility

- The viewport is ~1700 CSS px wide and screenshots are scaled down, so render wide: `w` 2500–4000 for
  normal hands, up to 10000 for faint text, and pan with `x`/`y`.
- `filter:'contrast(1.6)'` (or `contrast(1.8) grayscale(1)`) for faded ink.
- `rotate:90` / `-90` for vertical marginal notes.
- The screenshot tool's zoom action on a small region helps with single words.
- Text lost in the binding: open the *other* copy (szukaj state duplicate vs metryki/BBC/FamilySearch
  parish original) — the gutter falls differently. Never complete a hidden word by guesswork
  (`reading-records.md`).
- FamilySearch films may be "filmed backwards" or hold several books: read the catalogue note and the first images.
- Where acts and indexes sit in a volume: "Book layout" in `reading-polish.md` / `reading-russian.md`.

## Etiquette

- szukajwarchiwach limits and what to do on `'BLOCKED'`: `search-recipes.md` → Automation modes, bot checks. Don't stop
  working just because a check might come.
- One browser tab per helper; never touch another helper's or the user's tab.
