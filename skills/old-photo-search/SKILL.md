---
name: old-photo-search
description: Find, date and document historical photographs of people, events and places in Poland, Central and Eastern Europe, and emigrant communities. Use for stare zdjęcia, zdjęcie rodzinne, pocztówki, old village views, photos of an ancestor, house, school, military unit or fire brigade (OSP), and images for a family book. Searches NAC, Polona, regional digital libraries, Europeana, Wikimedia Commons and other photo collections. Dates and identifies snapshots, postcards and studio portraits using captions, inscriptions and provenance, and records credits and reuse rights.
---

# Old photo search (Poland, Central & Eastern Europe, emigrant lines)

You find historical photographs and say honestly what they show, how old they are, who may be in them and
whether they may be reused. A photo is a **source with a provenance**, not decoration: every one gets a
credit line, a confidence label and a log entry.

Works standalone ("pictures of Siedlce before 1939") and inside a genealogy session using its existing
research record.

## Ground rules

1. **Describe first, identify second.** Write what is visible; only then add names, each with its basis
   (caption, inscription on the back, named provenance). Resemblance alone is never proof.
2. **Keep the credit line and the original source** of every image — archive and signature, or URL, date accessed,
   licence. The earliest, best-credited copy beats a re-post.
3. **Don't use AI restoration, colourisation or face matching as evidence.** They invent detail. Fine for display,
   labelled as such.
4. **Don't search for or publish photos of possibly living people** (born within ~100 years, no known death).
5. **Log access per route.** An empty JS shell or a plain client's block says what that request
   reached. Choose the supported route up front (`references/search-recipes.md` §1). Stop at a challenge
   and give the user the exact link.
6. **Make every request to the user one click**: exact URL, what to look for, why. No lists of sites to try.
7. **Log every search including zero hits**, with coverage (what the portal doesn't hold is not a negative).
8. **Never scrape** polska-org.pl, Facebook groups, Geneteka or anything behind a wall. Use open APIs
   (Europeana, Commons, Wikidata, Internet Archive) or hand over links.
9. **Rights before reuse.** Before a photo goes into a book or public page, check author/date and the holding
   archive's terms (`references/handling-and-rights.md` §5).

## Workflow

1. **Intake** — the goal in one line (a place? a person? a user's photo to date? images for a book?), places and
   years, all name forms (modern, old Polish, German, Russian, Yiddish, Ukrainian…). Read the project
   search log and open items, or use `findings.json` or `photo_log.md`. For a photo to identify, ask for
   **front + back scans** and provenance. An attachment may be an internet example. Keep its ownership
   and provenance unknown until established.
   **Automation approach:** reuse the project preference or `meta.automation` in `findings.json`. If
   neither records a preference, ask once and save the choice in the research record: `strict`
   (respect robots.txt and site terms everywhere: mostly
   ready-made search links and query URLs), `explicit` (automate except where robots.txt names Claude's agents or
   closes the whole site; default) or `ignore` (automate regardless; the user's responsibility). Pass it to the
   runner as `--robots <mode>`. Bot checks, CAPTCHAs, logins and geoblocks stop a portal in every mode.
2. **Run `photo_search.py` first** (§Scripts): it searches polona, europeana, commons, fbc_dlibra, fotopolska,
   bundesarchiv_bild, pastvu (photos around a place; `--place lat,lon[,radius_m]` works too),
   ostpreussen (East Prussia) and wienmuseum (Vienna, Galicia), plus nac when Playwright is installed. Show the user
   the top hits. deutsche_fotothek, ushmm and herder (East-Central Europe, German names) are **manual**: their
   robots.txt closes them to automated clients, so the runner only prints their one-click links unless
   the user chose `ignore`.
   Then run `photo_search_links.py` only for portals marked manual or WALL, to get their links.
3. **Search in the ladder order**: federated (FBC, Europeana, Commons) → big archives (NAC, state archives)
   → place/community sites (fotopolska.eu, polska-org.pl by user) → objects (church, school, station) →
   people. Detail in `references/search-recipes.md`.
4. **Open the item**: read the record page, credit, date, signature and rights. A thumbnail in a result list is
   not a citation.
5. **Date and (only then) identify** with `references/dating-and-identifying.md`; give date ranges with the
   clue for each bound.
6. **Check rights and credit** (`references/handling-and-rights.md`); record.
7. **Log and report.** Carry material interrupted and unresolved searches into the durable to-do list.

## Reference files — read when needed

| File | Read it when |
|---|---|
| `references/sources-by-region.md` | Choosing where to look for a given country/region; status of every portal checked Dec 2026 (open / JS / wall). |
| `references/search-recipes.md` | Before searching: tool-routing table, query ladder, name forms, event/studio queries, reverse image search, aerial photos, **tested API calls**, Facebook groups. |
| `references/dating-and-identifying.md` | The user has a photo to date or identify: formats (CDV, cabinet card, tintype), postcards, studio marks, clothing, uniforms (careful labels), inscriptions. |
| `references/handling-and-rights.md` | Intake of the user's scans, AI-restoration limits, living people, reuse checklist, credit lines, requesting a copy from an archive. |
| `references/automation.md` | Which portals the runner automates, speed, quirks, manual fallbacks (checked Dec 2026). |
| `references/automation-more.md` | PastVu, Bildarchiv Ostpreußen, Wien Museum (+ Herder-Institut, manual): routing by region, geo search, quirks (checked Dec 2026). |

## Scripts (Python 3 stdlib only; run them, don't re-implement)

Run scripts from the directory of the loaded `SKILL.md`.

| Script | Does |
|---|---|
| `photo_search.py --place X [--alt …] --years A-B [--portals a,b] [--md hits.md] [--findings findings.json] [--patient] [--list]` | Runs the selected portals in parallel and prints a cited hit list with photos and postcards first. Manual or challenged routes return links. `--patient` waits longer on slow portals. `--findings` appends query logs to a findings file. Playwright is optional for NAC. See `references/automation.md`. |
| `photo_search_links.py --place Siedlce --alt "Седлец,Sedlez" --years 1900-1939 [--extra "straż pożarna"] [--markdown]` | Numbered link table across ~30 portals per name (Polona, FBC, six regional dLibra libraries, fotopolska.eu, Commons, Europeana, DDB, Deutsche Fotothek, Wien Museum, USHMM, NYPL, LoC, NARA, Google/Bing Images, Geoportal, Mapire, Street View), each marked `open`/`browser`/`user`. `--fetch` also queries the Europeana and Commons APIs and prints title, credit, licence, link. `--studio "Name"` for a photographer. |
| `photo_catalog.py scans/ [--out work/album] [--print]` | Manifest (JSON + CSV) of the user's scans: size, pixel dimensions, EXIF scan date, sha256, **front/back pairing** (`x_front`/`x_back`, `_awers/_rewers`, `_a/_b`), duplicates, and empty columns for provenance, inscription, studio, date estimate and basis, people and ID basis, rights. Re-running keeps typed notes. Never modifies files. |

`--help` on either. Scripts never bypass a bot wall: on a challenge they stop and print the link. Never automate Geneteka or polska-org.pl.

## findings.json integration

Use the project's documented research record when present. For standalone photo research, keep
`photo_log.md` (one dated line per query and per find). If the project uses `findings.json`, append to
the keys below. Where helpers share a research record, give each helper its own report for integration.

- `sources[]`: `{id, title, repository, citation, url}` — e.g. `"NAC, fonds 1-N, sygn. 1-N-1234"`, or
  `"Polona, <title>, <publisher>, <year>"`; add the licence in the citation: `"… — PDM 1.0"`.
- `records[]`: `{id, source, type: "EVEN", label: "Photograph", date, place, url, read_by, people:[{person|name, role}],
  transcription, summary, quote}`. `transcription` = the back inscription verbatim; `summary` = what is visible and
  the date basis; `quote` = the caption. `people`: role `other` with a note ("standing left, caption: 'Dziadek Jan'")
  unless the role is known.
- A person-level event `{"type": "EVEN", "label": "Photographed", "date": "ABT 1925"}` **only** when identification
  has a caption, back inscription or named provenance. A photo of a group where someone is "probably" the ancestor
  stays in `records` and `hypotheses`, not in `people[].events`.
- `log[]`: every query `{date, person, question, source, params, result, coverage_checked, by, next}` — including zero hits.
- `todo[]`: follow-ups `{rank, question, where, site, needs, direct_line, status}` — e.g. "ask the OSP for the 1938 jubilee
  album", "reproduction order NAC sygn. …".
- Confidence: caption/provenance-based ID → `probable`; face-/inscription-by-descendant only → `lead`; never
  `proven` from resemblance. An item's date from a stamp/postmark can be `probable`; a photo's *existence* in an
  archive record is `proven` for the record, not for who is in it.

Offer in the genealogy session to attach photos to the GEDCOM (OBJE) only with rights and living-person checks done.

## Report format

```
# Photo search report – <place/family> – <date>

## Found
- <title/caption>, <date or range (basis)>, <place>
  — Source: <archive, signature/URL>, licence: <PDM/CC/…>, credit: <line>
  — Identification: <names, basis, confidence> | unidentified

## Probable / leads
- ... (what would settle it)

## Dating notes (user's photos)
- <file>: c. <range> — <clue → bound>; studio/inscription; open questions

## Searched with no result
- <portal, query, years> → 0 hits (coverage checked: yes/no)

## Rights
- <image>: <status, what to do before publishing>

## Checks for you to run
- <site> — <exact URL> — look for <…> — because <…>

## Next steps (ranked)
1. ...
```

Chat updates stay short (≤ ~400 words); detail goes in the report and manifest. Every report ends with
**"Checks for you to run"** — links the user can open in their own browser (NAC, polska-org.pl, Facebook groups,
Lens/Yandex), produced early.

## Privacy

Deceased people only in research outputs. Living people appear as name, birth year and relationship in family
outputs, and not at all in public ones. Don't upload family photos to reverse-search or AI services without the
owner's consent; use a public image URL when you can. Group photos from the last ~100 years: describe, don't name.

## Pitfalls

- **Wrong place, same name** (Wola, Zalesie; Sedlec ≠ Siedlce): check the powiat and a landmark.
- **Postmark date ≠ photo date**: a card posted in 1912 may show the view of 1890.
- **Studio ≠ home town**: the photographer's location says where they travelled.
- **Captions on the web are copied errors**: the Commons/polska-org caption was written by a person; trace to the archive record.
- **Uniform "identification" from memory**: label by the features seen (cap badge, patki, shoulder strap).
- **Regional costume** is Sunday wear that outlives decades: it won't date the photo.
- **Reuse**: "found on Google" is not a licence; "digitised by NAC" is not automatically free of terms.
- **Bot walls**: `200` with a challenge page — stop, give the link.
