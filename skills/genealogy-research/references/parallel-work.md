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
- **Web-only helpers** (no browser) do catalogues, holdings, narrative and local-history sources,
  surname distribution, request letters — never scan reading (they read zero scans in a real session:
  unit pages, metbox images and FamilySearch are browser-only). Give them a "needs browser" output list
  instead of letting them prove sites are blocked.
- **Pick the reading model per helper** (`model-choice.md`): Gemini 4 Hydrogen low, Sonnet 5.5 medium or
  GPT-6.1 Terra medium, depending on the user's subscription; set the model and effort explicitly on every
  helper. Cheap models (Haiku, GPT-6 Luna) may do link tables and catalogue work, never scan reading.
- **Route each record to the site that holds it before assigning it** (sources-poland.md §2d, the Geneteka
  row's scan link, the metryki collection list). A record given to the wrong site's helper comes back as a
  false "not online" — a 1907 birth was reported "not online" by the metryki helper while it sat on
  szukajwarchiwach. Check what is online first: one round-2 helper spent 4 of 5 tasks on books that aren't.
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
- source/site, years, record types; deliver: output file path
## Rules
- No Geneteka automation. No passwords. Never solve CAPTCHAs: stop and report 'BLOCKED'.
- Browser: load all browser tools in ONE ToolSearch call (e.g. query "mcp__remote-devices__Claude_Browser__",
  max_results 64, or the claude-in-chrome equivalent); open your OWN tab (preview_start / tabs_create) and
  pass its tabId to every call; never touch other tabs.
- Helpers: S=$(dirname "$(find / -path '*genealogy-research/SKILL.md' 2>/dev/null | head -1)");
  paste `cat $S/assets/browser/viewer.js $S/assets/browser/szukaj.js` (or metryki.js / familysearch.js)
  into the javascript tool; re-paste after every navigation (check `typeof SZ`). Don't copy JS from old
  session briefs.
- Time box: stop after <n> tasks/<m> minutes and report what's left.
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
- negatives: year · unit · scans checked · entries seen under the letter · unread rows
- final reply: ≤ 200 words, what was proven, what's open
```

## Merging and verification

- Only the main session writes `findings.json`; helpers write their own files.
- Before a helper's key fact becomes Proven, the main session re-opens at least one cited scan
  (re-using the helper's tab if its helpers are still loaded) and the citation says who read it.
- Successor helpers in a later round read their predecessors' notes first (the brief lists the files).
- **Results from another person or chat** (a verification commission, a relative, a paid researcher): before
  merging, re-open at least the scans behind any *changed* date or name, and import each fact with its
  citation, not just its label.
- Set a cross-pollination point: when one helper finds a new place or name, update the brief and message
  the others.
- When reporting to the user, name helpers still running and post a short follow-up when each finishes.
