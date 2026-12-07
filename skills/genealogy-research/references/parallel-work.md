# Working in parallel (subagents)

What worked and what failed in real multi-helper sessions.

## Split and ownership

- **Split by source or site, not by person.** A "Biała books 1857–1880" helper and a "FamilySearch
  Łomża Lutheran films" helper work; a "find everything about Adam" helper duplicates others.
- **One owner per rate-limited resource**, per session (all helpers share one IP):
  - Geneteka: nobody automates it — the main session prepares the link table for the user.
  - szukajwarchiwach, grobonet: one owner each, serial, with gaps.
  - The user's browser: a single shared resource. Each browser helper opens **its own tab** and touches
    no other tab; at most two browser helpers at once; never use the user's tab to get round throttling.
- **Match capabilities to the source.** Before assigning a browser-only unit, confirm the helper
  has the required browser and can inspect a readable image. Helpers without browser access can
  still use catalogues, public scan downloads and IIIF where offered, or return a precise handoff
  for pages that require an interactive viewer.
- **Route each record to the site that holds it before assigning it** (sources-poland.md §2d, the Geneteka
  row's scan link, the metryki collection list). A record given to the wrong site's helper comes back as a
  false "not online" — a 1907 birth was reported "not online" by the metryki helper while it sat on
  szukajwarchiwach. Check what is online first: one round-2 helper spent 4 of 5 tasks on books that aren't.
- Before splitting bulk reading, inspect the collection's separate index categories and the book's
  section boundaries. Assign unchecked ranges only after mapping the indexes and prior coverage.
- **Own books, not people**: when a line needs one archive's records for several people (e.g. Standesamt
  births *and* marriages in one Kreis), give that archive to ONE helper with all the people. A "father's
  birth" helper and a "mother's birth + marriage" helper would both open the same fonds and films.
- **Confirm the place before committing a helper.** A helper launched on one ambiguous reading
  (Бѣльскій → Bielsk) produced a holdings table and letters for the wrong governorate. First task for
  any place-based helper: confirm the place in a second record — or give it all alternatives.
- Take places from the person's own vital records, never from a relative's burial or later address.

## The brief file

Write one shared brief (`brief_<topic>.md`) and point every helper at it; append dated UPDATE sections
when the plan changes, and also message running helpers. Template:

```
# Brief: <topic> — <date>
## Facts so far (with confidence)
- ...
## Open alternatives (do not pick one)
- place: Biała (Siedlce gov.) OR Bielsk (Grodno gov.) — test both
## Your task
- source/site, locality/district, rite, book or film/DGS, item years, record type, access and exact scope
- deliver: output file path; authoritative tree version or commit when matching existing IDs
## Rules
- No Geneteka automation. No passwords. Never solve CAPTCHAs: stop and report 'BLOCKED'.
- Browser: use the current runtime's browser tools and the assigned tab. Include the failing route
  and exact link if the viewer cannot be opened.
- Helpers: use the loaded skill directory supplied in the brief, as S.
  Paste `cat "$S/assets/browser/viewer.js" "$S/assets/browser/szukaj.js"` (or metryki.js / familysearch.js)
  into the javascript tool; re-paste after every navigation (check `typeof SZ`). Don't copy JS from old
  session briefs.
- Time box: checkpoint evidence and coverage after each completed unit or batch so a tool limit leaves
  a usable handoff. Report complete, partial, blocked or failed and where to resume.
- Modest volume; 300–500 ms between page fetches; contact sheets ≤ 60 thumbnails.
- Living people (born < 100 yrs, no death): don't record; write "modern hit, not pursued".
- Tree people: give `existing_gedcom_id` for anyone already in the user's tree.
## Site owners (one per site)
- szukajwarchiwach: <helper>   metryki: <helper>   FamilySearch (signed-in tab): <helper>   grobonet: <helper>
- Everyone else: no scans on these sites; ask the main session to route the request to the owner.
## Site notes
- unit-id table, book layout for these years, known index positions
## Output format
- findings: one block per record (citation, transcription, people + roles, confidence)
- coverage: site · unit · year/type · index or act/scan ranges read · unread or unchecked ranges · next scan/link
- negatives: completed searches only, with the scope actually covered
- final reply: ≤ 200 words, what was proven, what's open
```

## Merging and verification

- Helpers write their own reports. One integrator updates the authoritative research record.
- Review the report and its coverage before marking the assignment complete. Subtract checked ranges
  from successor assignments. Record a planned second reading as verification.
- The main researcher re-reads the exact scans behind key additions and changed tree values.
  Record who read each decisive field. Agreement on a reading establishes what the record says.
  Connecting the record to a person in the tree requires its own identity argument.
- In the consolidated report, replace overturned claims with their current status. Mark old helper
  reports as superseded with a correction link, or index corrections in the resume notes if those
  reports are immutable. Carry material unchecked and blocked work into the project's durable to-do list.
- For a versioned tree, recheck the integration base and touched IDs if another session updated it.
  Rerun the project's apply and validation steps on the current base. Make sure local evidence cited
  in the report is retained before cleaning up worker folders.
- **Results from another person or chat** (a verification commission, a relative, a paid researcher): before
  merging, re-open at least the scans behind any *changed* date or name, and import each fact with its
  citation, not just its label.
- Set a cross-pollination point: when one helper finds a new place or name, update the brief and message
  the others.
- When reporting to the user, name helpers still running and post a short follow-up when each finishes.
