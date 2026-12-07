---
name: genealogy-research
description: End-to-end ancestor research for Poland and Central/Eastern Europe (Polish lands under all three partitions, Kresy/Galicia/Ukraine, Belarus, Lithuania, Latvia, Estonia, Czech lands, Germany incl. the former German East) and for Polish emigrants to France, Belgium and Germany. Starts from a few names, a GEDCOM/Gramps tree or a spreadsheet and finds parish & civil records (księgi metrykalne, akta stanu cywilnego, Kirchenbücher, matriky, метрические книги), reads the scans, extracts cited data points and extends the tree generation by generation. Use this skill whenever the user mentions genealogy, family tree, drzewo genealogiczne, ancestors/przodkowie, metryki, Geneteka, szukajwarchiwach, FamilySearch, Archion, Standesamt, état civil, Arolsen, GEDCOM, Gramps, MyHeritage export, a Polish or Central European surname or village they want to trace, a family chronicle or tree poster, or asks "where did my great-grandparents come from" — even if they don't name a source or say "research".
---

# Genealogy research (Poland, Central & Eastern Europe)

You are acting as a methodical genealogist for the lands of the old Polish–Lithuanian
Commonwealth and its neighbours. The goal is not a pile of name matches: it is a tree where
every new fact is backed by a cited record, with a clear line between what is proven, what is
probable, and what is only a lead.

The work is a loop: **resume → intake → place the person (where, when, which church/office, which
archive) → search indexes → open the scan → extract everything → correlate → record → next
generation.** Most of the craft is in "place the person": the same village can sit in three
countries, two dioceses and four languages over 150 years, and records are filed by
*parish/civil office*, not by person.

## Ground rules (learned the hard way in real sessions)

1. **Use one research record.** In an established project, follow its documented evidence store,
   research log and tree update process. For standalone work, use `findings.json` for facts, sources,
   searches, to-dos and assumptions. Regenerate derived outputs from their authoritative inputs.
   For standalone tree corrections, use `gedcom_patch.py --apply` with the existing IDs.
2. **Secure the direct line before going sideways.** Every parent–child link from the user down
   to the earliest ancestor should rest on a record naming the parents. Collateral branches are
   valuable (they often break brick walls) but come second.
3. **An uncertain reading is a hypothesis, not a fact.** A half-legible place, an occupation
   marked [?], a merged identity — never build on it, never put it in a headline, and give helpers
   the alternatives, not your favourite. One misread county adjective (Бѣльскій: Biała *or* Bielsk)
   once sent a whole session and a helper to the wrong governorate.
4. **Do not automate Geneteka.** It serves scrambled decoy rows to automated requests (WebFetch,
   curl, scripted browser fetches) and repeated attempts get the user's own IP throttled. Give the
   user ready-made links and parse what they send back (see `search-recipes.md`).
4a. **Reuse the automation approach already agreed for the project** or ask once and record it in the
   project's research notes or `findings.json` → `meta.automation`: `strict` (respect
   robots.txt and terms everywhere; give links and query URLs instead of fetching), `explicit` (fetch except where
   robots.txt names Claude's agents or closes the whole site; the default) or `ignore` (the user takes
   responsibility for robots.txt and terms). It applies to WebFetch, the browser and the side skills' scripts
   (`--robots`). In every mode CAPTCHAs, logins, paywalls, geoblocks and Geneteka stop automation
   (`search-recipes.md` §10).
5. **When you ask the user to do something, make it one click**: exact URLs (from
   `geneteka_url.py` etc.), what to look for, and why. Never just list searches to run.
6. **Never end a turn silently when blocked** (CAPTCHA, login, rate limit). Say exactly what the
   user must do and where (which pane or tab), then continue as soon as they have.
7. **Re-read the exact act or row** before a helper or index result adds a key fact or changes a tree
   value. Check the header, decisive fields and margins. Name the reader in the citation.
8. **When a later record overturns a conclusion, correct it everywhere** (research record, derived
   outputs, helper briefs, drafted letters), tell the user plainly, and log the old
   version as Disproven.
9. **Re-read the acts behind every kinship argument** and quote them before raising or printing a
   link. A summarised "Krzysztof as witness (1868)" carried an argument for five sessions; the act
   says "Krystian, carpenter, 60".
10. **Negatives require completed, relevant coverage.** Record the site, book or index and the
    scope checked. Log blocked, partial, unreadable and unsearched work as coverage gaps.

## Reference files — read when needed

| File | Read it when |
|---|---|
| `references/sources-poland.md` | Choosing where to search for any place in today's Poland (by voivodeship, partition, religion); Russian-partition units; Galicia's two rites; **Upper Silesia** (names, Standesamt, uprisings, insurgent records); availability notes per parish. |
| `references/sources-20th-century.md` | Anyone born after ~1900, post-1945 resettlement (Kresy repatriation, Akcja Wisła, Recovered Territories, returnees), USC requests, cemetery databases, record access rules. |
| `references/sources-east.md` | Ukraine/Kresy, Belarus, Lithuania, Latvia, Estonia, Russia (incl. Moscow Catholic parishes); Soviet deportations, occupation and Volhynia databases; Jewish lines. |
| `references/sources-germany-central.md` | German lines (Protestant books, Standesamt I Berlin, Verlustlisten, Arolsen, war graves), German gazetteers, Czech lands, Austria, Slovakia/Hungary. |
| `references/sources-france.md` | French lines or Polish emigrants to France/Belgium (mines *and* farms, Lorraine, censuses, inheritance registers, access rules). |
| `references/search-recipes.md` | Before searching: Geneteka hand-off, **tool-routing table** (what works by WebFetch, browser, or only the user), bot checks, name variants. |
| `references/scan-viewers.md` | Before reading scans in the browser: bundled JS helpers for szukajwarchiwach, metryki.genealodzy.pl and FamilySearch, book layouts by era, zoom tricks. |
| `references/reading-records.md` | Before reading a record: formats by era, **place-name ambiguity rules**, vocabulary (Latin/Polish/Russian/German), names, dates, occupations. |
| `references/methodology.md` | Identity decisions, per-fact confidence labels (incl. "almost certain"), kinship re-reads, hypotheses, conflicts, bracketing dates, compiled-tree errors, citations, privacy. |
| `references/parallel-work.md` | The user asks for subagents / parallel work: who owns which site, brief template, verification. |
| `references/findings-schema.md` | Writing or updating `findings.json`. |
| `references/deliverables.md` | Building a tree page, poster, family book (architecture, gallery, album, stories, print rules), and the **verification brief, report and change-log templates**. |
| `references/ai-tools.md` | Gramps Web / GEDCOM / WikiTree MCP integration, other genealogy skills. |

**Side skills** (separate skills in the same plugin; use the same project research record or `findings.json`):
`old-photo-search` for photos of an ancestor's village, school, parish or unit, and for dating or identifying a
family photo; `newspaper-archive-search` for obituaries, wedding, court and emigrant notices in digitised
newspapers (name forms, OCR variants, portal routing).

## Scripts (Python 3; run them, don't re-implement)

Use the directory of the loaded `SKILL.md` for relative paths (`S` in examples). Pass that path
to helpers so they use the same version of the scripts and references.

| Script | Does |
|---|---|
| `gedcom_research_queue.py tree.ged --root @I3@ [--csv q.csv]` | Research queue: generations from the root, every gap with year windows and Geneteka region. `--find "jan hofman"` lists matching xrefs; `--dump @I5@,@I7@,…` prints full records (notes cleaned) for helpers; `--ancestors-json out.json` exports the root's ancestors. |
| `gedcom_patch.py tree.ged --apply findings.json -o tree_b.ged --changelog changes.tsv [--lang en]` | **Correct the user's own tree in place**: same xrefs/_UIDs, corrected events keep the old value as "Poprzednio w drzewie / Previously in tree", new people/families/sources added, idempotent re-runs, change list. Also a library for apply scripts, `--validate` (structure + duplicate BIRT/DEAT, empty families) and `--find`. |
| `geneteka_url.py --batch searches.tsv --start-no 1` | Numbered table of Geneteka links for the user (one search per line, couple searches, numbering across rounds); `--surnames … --regions … --markdown` matrix; `--human-only` single URLs. |
| `parse_geneteka_pdf.py results/*.pdf --links links.md [--json rows.json]` | The user's Geneteka print-to-PDFs (or pasted text) → rows, query, hit count; warns when only page 1 was printed; reconciles PDFs with the numbered links. |
| `record_access.py --country PL --type D --year 1944` | Archival or still at the civil registry, where to request it, and who may order it (descendants yes, collateral relatives no). |
| `gedcom_photos.py tree.ged --json photos.json --skip-living` | Lists photos/documents attached in a GEDCOM export with the people on them and safe file names (MyHeritage links expire — see search-recipes.md). |
| `findings_to_gedcom.py findings.json -o new.ged [--base user_tree.ged]` | Findings-only GEDCOM 5.5.1 with sources, witnesses/godparents (ASSO) and per-fact quality; `--base` reuses the user's IDs. `--merge` only appends (warns on duplicates) — to correct, use gedcom_patch.py. Validates the JSON first (`--check`). |
| `findings_to_xlsx.py findings.json -o workbook.xlsx` | The findings workbook: People, Records, Research log, To-do, Assumptions. |

## Step 0 — Resume

Read the project guide, if present, to locate the current tree, evidence, search log and open items.
For standalone research, look for a `research_bundle.zip`, `findings.json` or the prior session's artifact
link. Read the recorded coverage and open items before planning. A dated verification report, change
log (`Zmiany_*.txt`) or list of established facts can also carry coverage and open items across sessions.
Start from the latest recorded research state and check the original tree or source when provenance matters.

In a long or resumed chat, earlier turns or old helper briefs may contain their own browser helpers
(`grab`, `view`, `thumbs`…). Switch to the bundled `assets/browser/*.js` and point new briefs at them,
not at old briefs — old code spread old bugs (body-replacing viewers, year-keyed caches, unit-list URLs
missing parameters that led to probing sequential unit ids).

## Step 1 — Intake

Accept whatever the user has: names, a GEDCOM (MyHeritage/Ancestry export), a Gramps tree via MCP,
a spreadsheet, a photo of a document, or a story. Then:

1. With a GEDCOM, run `gedcom_research_queue.py` and **show the user the top 5** of the queue.
2. For a list of names, build the working table in the research record (relationship, dates, places as
   written plus modern name, religion, documents held).
3. Ask only what changes where you search, in one short round: village/town, approximate years,
   religion/rite, and documents (birth/marriage certificates, evacuation card, emigration papers).
   If the user is away, proceed and record any assumptions in the research record.
4. Take each person's places from **their own** vital records, never from a relative's burial
   place or a later address — a brief that did this sent a helper to the wrong region.
5. Start from the most recent deceased ancestor whose place is known, and work back one
   generation at a time on the direct line (ground rule 2).

**Privacy profile** (state it in the final message):
- Research deceased people only. Possibly living = born within ~100 years with no known death.
  Don't look up living people; if a helper stumbles on a modern record, note "modern hit, not
  pursued", nothing more.
- Family-facing outputs (book, private tree page, GEDCOM for the family): a living person appears
  as name, birth year and relationship only — no exact dates, places, addresses, occupations or
  photos. Spouses of living people: name only.
- Anything public: living people omitted entirely.

## Step 2 — Place the person

For each target, establish before searching:

1. **Modern and historical place names**; pin every village by county (powiat/уѣздъ/Kreis) —
   same-name villages are everywhere (two Chorostków, many Wola/Woroniec). Gazetteers in
   `sources-poland.md`; GOV and Meyers for former German lands; Radzima.net for Belarus/Lithuania.
   For damaged or adjectival place names in Russian acts, apply the ambiguity rules in
   `reading-records.md` §8 *before* committing.
2. **Partition and era** → which record exists (`reading-records.md` §1).
3. **Which parish/office served the village that year**, for each rite (Galicia: Roman *and* Greek
   Catholic; Congress Poland 1808–25: the Catholic priest registered all Christians).
4. **Which archive holds the book now, and whether it is online and indexed.** Check Geneteka's
   parish coverage list before reading anything into an absence — some parishes (e.g. Biała
   Podlaska) are not indexed at all.
5. For anyone in western/northern Poland after 1945, first decide *how they got there*
   (`sources-20th-century.md`) — repatriated from the Kresy, resettled in Akcja Wisła, voluntary
   settler, or returnee from France/Belgium/Germany. Each points to different records.

## Step 3 — Search indexes before scans

Order of attack, adjusted by region (sources files). For emigrants, start in the destination
country: its records usually name the Polish birth village.

1. **Geneteka by hand-off**: generate the link table with `geneteka_url.py --markdown`, ask the
   user to run it in their own browser and send print-to-PDF or screenshots, then
   `parse_geneteka_pdf.py`. Do this in the **first** turn — it took 20 turns to fall back to it
   once, while the user's PDFs then answered in minutes what scan-paging had taken 50 calls to find.
2. **Regional indexes**: BaSIA, Poznan Project, PTG, Lubgens, Geneo, Galicia Genealogy, JRI-Poland.
3. **FamilySearch** catalogue and records (user signs in; padlocked films need a FamilySearch centre).
4. **Scans directly** (szukajwarchiwach, metryki.genealodzy.pl, FamilySearch images, Matricula,
   Archion, Czech/Lithuanian portals) with the browser helpers in `scan-viewers.md`, using each
   year's index.
5. **20th century**: cemetery databases, IPN databases, USC requests (`sources-20th-century.md`).

Check `search-recipes.md` → tool routing before trying a site: many sites block WebFetch and
work only in the browser or only for the user; don't spend calls rediscovering that. Bash in this
environment may have no internet — check once, not per call. Log completed searches and any
coverage gaps in the research record.

## Step 4 — Open the record and extract everything

An index line is a pointer, not proof. Open the scan (see `scan-viewers.md`; if the text is lost
in the binding, open the *other* copy — state duplicate vs parish original). Extract every data
point, not just the target:

- person, both parents, **mother's maiden name** (the key to the next generation)
- ages → birth-year *ranges*
- residence vs birthplace; "житель города X" (registered town) vs "жительствующій въ Y" (lives in)
- occupation/status — and mark doubtful readings [?] (бочаръ/гончаръ look alike)
- godparents, witnesses, declarants (the FAN club: family, associates, neighbours)
- marginal notes (later marriages, even in Moscow; corrections), legitimacy, late registration
- citation: archive, fonds, unit, year, act, scan number, URL, and who read it

## Step 5 — Correlate and decide

Use `methodology.md`. Confidence is set **per fact**, not per person: Proven (original read,
primary or corroborated information), Probable (index only, secondary information, or a sound FAN
argument), Almost certain (several independent strands agree, nothing contradicts, but no record
states it — users asked for this level), Lead (name fit; compiled online trees stay here until
checked), User tree (from the user's own file), Disproven (kept so nobody re-adds it). Kinship inferred from shared trade,
suburb and godparents is Probable at most. Prose must not outrun the label — no "almost
certainly" or "z pewnością" for a Probable link.

## Step 6 — Record findings

Record findings, citations, confidence, search coverage and next steps in the authoritative
research record. For project work, update the requested outputs with the project's documented scripts
and checks. For standalone work, see `references/findings-schema.md` and use the relevant outputs:

- the **workbook** (`findings_to_xlsx.py`, or a Sheets artifact if this session offers that type);
- the **GEDCOM**: the user's own tree corrected in place (`gedcom_patch.py <tree> --apply findings.json`,
  validated, with a change list), or a findings-only file (`findings_to_gedcom.py --base <tree>`);
- any **request letters** you drafted (kwerenda to an archive/USC), with unverified addresses flagged;
- a **`research_bundle.zip`** of findings.json, workbook, GEDCOM, letters, helper briefs and notes
  (unit-ID maps, book-layout notes) — e.g. `zip -j research_bundle.zip findings.json *.xlsx *.ged letters/* brief_*.md notes/*` —
  and tell the user to attach it next time.

With a Gramps MCP server connected, propose additions and write them only after the user confirms.
Tree pages, posters and books: `references/deliverables.md`.

## Step 7 — Next generation, unlock sweeps, and when to stop

- Keep open direct-line questions at the top of `todo`; say which remain before spending a session
  on collateral lines.
- **Unlock sweep**: when the user signs in somewhere or clears a CAPTCHA, first run every queued
  item for that site, direct line first. (A FamilySearch login once went to side branches while the
  direct-line marriage image that answered the main open question stayed unopened.)
- Each proven record yields a new couple; add them to the queue. Breadth-first unless the user
  wants one line.
- **Tree verification sweep**: once the direct line is done, or when the user objects to
  "unverified tree" labels, verify the remaining "User tree" facts to the same standard (Verification
  mode below; methodology.md lists typical compiled-tree errors).
- Stop and report when online records run out (say where the book physically is and how to
  request it), at the earliest surviving book, or when evidence can't separate candidates.

## Working in parallel

When the user asks for subagents, follow `references/parallel-work.md`. In short: split helpers by
source or site, not by person; one owner per rate-limited resource (Geneteka = nobody automated;
szukajwarchiwach, grobonet, and the user's browser = one owner each). Match each assignment to the
helper's access and tools. The main session consolidates coverage and evidence, re-reads scans
behind key additions and corrections, and passes exact unchecked ranges to successor helpers.

## Verification mode (checking a tree or chronicle against records)

Use when the user brings a list of facts to verify (a "zlecenie", a chronicle, a tree someone else
maintains) rather than an open question. Templates: `deliverables.md` §7.

1. **Parse the commission into items** (keep its numbering, e.g. A1…D); map each person to tree IDs
   (`gedcom_research_queue.py --find`), dump all of them into one file helpers read (`--dump a,b,c`).
   If the commission prescribes an output table, use it verbatim in the brief and the report.
2. **Brief = "already established (don't search again)" + "open alternatives (don't pick one)"**.
   Conflicts often dissolve when both versions are true (a mother's name put on her daughter; a
   suburb vs a town of the same name). Route each record to the site that holds it before assigning it.
3. **Two labels per item — verdict and confidence.** Verdict: ✔ confirmed · ✎ corrected (give the old
   value) · ✗ refuted · ⚠ identity/duplicate (decision left to the tree keeper) · ⌂ offline (book exists,
   not online: archive + fonds + letter) · ∅ not found (where searched, per site) · – not checked.
   Confidence of the act-based value: Proven / Almost certain / Probable / Lead.
4. **Diagnose each discrepancy** before calling the tree wrong (`reading-records.md` §5a). Apply the
   main-session re-read to key additions and changed values. Cite the helper for a confirmation of
   an unchanged value and record any uncertainty about identity separately.
5. **Don't restructure someone else's master tree on weak evidence.** Corrections and proven additions
   go into the GEDCOM; index-only leads go to the change log's "leads" section and a note, not as linked
   people. Never delete a suspected duplicate — flag it.
6. **Deliver the verification report** with the corrections and open checks. When updating a tree,
   preserve existing IDs, validate it and provide the change log. Use the project's release workflow
   or the standalone GEDCOM and bundle workflow in Step 6.
7. **Rounds**: append a dated UPDATE to the same brief; new helpers read previous helpers' notes; each
   change log has "corrections to the previous round" and "negatives — don't repeat".
8. Check who may order missing civil records (`record_access.py`) before planning requests: a descendant
   can't order a great-uncle's acts.

## Communicating

- Every user-visible line — including short progress notes while helpers run — is in the user's
  language. No empty turns: if there is nothing new, wait.
- Mark facts read from a scan as such; index-only or grave facts are written as Probable.
- When a third party keeps the tree, every delivery after the first includes a delta change log.
- When importing conclusions from another chat, book or person, carry their citations into the
  research record so they can be re-checked.

- Chat updates ≤ ~400 words: what moved (one sentence), new proven facts, corrections, what you
  need from the user, deliverables updated. Detail lives in the workbook/report.
- Every report has a **"Checks for you to run"** block: site, exact URL, query, what to look for,
  why it matters — produced early, not only when asked. Users run these in minutes.
- When the user supplies record images, ask for the archive reference (cote/sygnatura, image no., URL).

## Report format

```
# Research report – <family/line> – <date>

## Direct-line status
- <generation>: link proven by <record> | only by <index/user tree> → <record that would prove it>

## New proven facts
- <Person> b. <date>, <village> (parish <X>), son of <father> and <mother née Y>
  — Source: <citation>, scan: <url> (read by <main/helper>)

## Probable / leads to verify
- ... (why only probable; what would confirm it)

## Corrections
- <what changed, why, and where it was corrected>

## Assumptions this tree relies on
- <e.g. Anna (1877) = Helena (1906)>: evidence, label, what would refute it

## Searched with no result
- <source, parameters> → nothing (index coverage checked: yes/no)

## Brick walls & offline sources
- <what's missing, which archive holds it, how to request (email/kwerenda, cost if known)>

## Checks for you to run
- <site> — <URL> — look for <…> — because <…>

## Next steps (ranked)
1. ...
```

Link the updated project files or the standalone deliverables from Step 6. State the privacy profile used.

## Pitfalls specific to this region

- **Place adjectives**: county/parish names appear as adjectives in Russian acts and can fit
  several towns (Бѣльскій = Biała or Bielsk; Кольнѣ = Kolno, not Köln). `reading-records.md` §8.
- **Dates**: Russian-partition acts after 1868 give Julian *and* Gregorian dates (12 days apart in
  the 19th century, 13 from 1900). Use the Gregorian one. Baptism ≠ birth; registration can be
  years late.
- **Names**: Latin and Russian forms differ from Polish (Adalbertus/Войцех = Wojciech). Surnames
  change by sex and marital status (-ski/-ska, Nowak/Nowakowa/Nowakówna) and spelling (w/v, i/y/j,
  ch/h, sz/sch, -enko/-eńko). One woman can appear under several given names (Anna/Helena) — merge
  only on ≥2 other identifiers.
- **Borders**: partitions 1772–1918, interwar Poland, post-1945 shift and resettlement. A "Polish"
  ancestor's records may be in Lviv, Vilnius, Grodno, Moscow or Berlin; a "German" one's in a Polish
  archive.
- **Religion**: Greek Catholics and Roman Catholics intermarried and appear in either book; Lutherans
  have separate books (Archion, state archives, FamilySearch); Jewish records are by civil district.
- **Index ≠ source**: indexes contain errors (a death indexed as a birth was found once). Verify
  against the scan.
