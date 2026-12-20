# Working in parallel (subagents)

What worked and what failed in real multi-helper sessions.

## Split and ownership

- **Split by source or site, not by person.** A "Biała books 1857–1880" helper and a "FamilySearch
  Łomża Lutheran films" helper work; a "find everything about Adam" helper duplicates others.
- **One owner per rate-limited resource**, per session (all helpers share one IP):
  - Geneteka: never a helper. The main session prepares the link table for the user, or in `ignore` mode
    searches it itself at human pace (search-recipes.md §2).
  - szukajwarchiwach, grobonet: one owner each, serial, with gaps.
  - The user's browser: a single shared resource. Each browser helper opens **its own tab** and touches
    no other tab; at most two browser helpers at once; never use the user's tab to get round throttling.
- **Web-only helpers** (no browser) do catalogues, holdings, narrative and local-history sources,
  surname distribution, request letters — never scan reading (they read zero scans in a real session:
  unit pages, metbox images and FamilySearch are browser-only). Give them a "needs browser" output list
  instead of letting them prove sites are blocked. **Check each helper's tools before assigning portal
  work**: subagents, other providers' agents and other harnesses may lack the browser. A whole wave once came
  back "BLOCKED" because the delegated agents had no browser. Say in the brief whether the helper has one.
- **Big unindexed books**: fix an image → year map first, then split into chunks of about 30 images per
  reader (helpers hit their turn limit after about 35), with a blind second reader on the key acts.
- **Blind readers are not briefed helpers.** A blind second reader never gets the brief, the tree or earlier
  readings: only neutral file names, a locator (act number, year, page; no expected first words) and the field
  list (`model-choice.md`).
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
when the plan changes, and also message running helpers.

**Verify the brief before handing it out.** Helpers copy brief mistakes faithfully. Check every unit id, year,
film/DGS number, start image and archive addressee against the live portal or catalogue. Generate the
"already searched" list from `findings.json` → `log`, not from memory. Real briefs named the wrong parish for
three film numbers, the wrong start image, a wedding year off by more than a decade and a year → unit table
off by one.

Template:

```
# Brief: <topic> — <date>
## Facts so far (with confidence)
- ...
## Open alternatives (do not pick one)
- place: Biała (Siedlce gov.) OR Bielsk (Grodno gov.) — test both
## Already searched (from the log; don't repeat)
- site · parish · years · type · spellings · kind of zero (full / partial / non_informative)
## Your task
- source/site, years, record types; deliver: output file path
## Rules
- No Geneteka. No passwords. Never solve CAPTCHAs: stop and report 'BLOCKED'.
- Allowed tool per site: <site>: browser only (no curl/fetch: it trips the bot wall for hours) · <site>: WebFetch ok
- Budget: <n> page loads (or scans) on <site>. Budgets are a session total per site, split across helpers
  (szukajwarchiwach shows its check after ~40 rapid loads); when yours runs out, stop and list what's not
  done. Four items done properly beat ten skimmed.
- Files: the browser tool can only save inside its allowed folders (<path>); return small results inline
  instead. "Path not within configured roots" was about 70% of all browser errors in one project.
- Save notes every few images: helpers hit their turn limit after about 35 images, and a restart without notes
  lost about 20.
- Timeouts and 503/429: retry once with a longer timeout, then log `retry`. Geo-blocks and bot checks: no
  retry, report 'BLOCKED' with the URL. Neither is a negative.
- Never mark anything Proven: propose a label; the main session decides.
- Browser: load all browser tools in ONE ToolSearch call (e.g. query "mcp__remote-devices__Claude_Browser__",
  max_results 64, or the claude-in-chrome equivalent); open your OWN tab (preview_start / tabs_create) and
  pass its tabId to every call; never touch other tabs.
- Helpers: S=$(dirname "$(find / -path '*genealogy-research/SKILL.md' 2>/dev/null | head -1)");
  paste `cat $S/assets/browser/viewer.js $S/assets/browser/szukaj.js` (or metryki.js / familysearch.js)
  into the javascript tool; re-paste after every navigation (check `typeof SZ`). Don't copy JS from old
  session briefs.
- Time box: stop after <n> tasks/<m> minutes and report what's left.
- Modest volume; 300–500 ms between page fetches; contact sheets ≤ 60 thumbnails.
- Living people (born < 100 yrs, no death): don't record; write "modern hit, not pursued". People of
  record: <id · name · living/deceased>; cut-off year <YYYY>. (Helpers have mixed up a living and a deceased
  person of the same given name.)
- Tree people: give `existing_gedcom_id` for anyone already in the user's tree.
## Site owners (one per site)
- szukajwarchiwach: <helper>   metryki: <helper>   FamilySearch (signed-in tab): <helper>   grobonet: <helper>
- Everyone else: no scans on these sites; ask the main session to route the request to the owner.
## Site notes
- unit-id table, book layout for these years, known index positions
## Output format
- findings: one block per record (citation, transcription, people + roles, proposed confidence),
  marked NEW or ALREADY KNOWN (check findings.json first and cite it)
- negatives: year · unit · scans checked · entries seen under the letter · unread rows · kind of zero
- unfinished files: start with "PARTIAL – do not import"
- final reply: ≤ 200 words, what was read, what's negative, what's blocked (URL), what's not done
```

## Merging and verification

- Only the main session writes `findings.json`; helpers write their own files. Research runs in parallel,
  integration runs serially. Integrate each wave before starting the next; reports left unmerged for days
  went stale.
- **No global counters across parallel sessions or helpers.** Ids for records, negatives, briefs and versions
  get a date or topic prefix (`NEG_20261210_<topic>`, `brief_<topic>_<date>.md`). Any running number (tree
  version, change-log number) is assigned at merge. Parallel sessions grabbed the same version number several
  times and had to renumber scripts and change logs.
- **Check a helper's "finished" claim against its files** before it goes into the log. A journal said a book
  was done while about 60 images (five years of baptisms) were unread. Negatives that quietly list gaps
  need the same check.
- Before a helper's key fact becomes Proven, the main session re-opens at least one cited scan
  (re-using the helper's tab if its helpers are still loaded) and the citation says who read it. Helpers
  drop mothers' names and "deceased" flags, and misplace dates. Identity-critical fields also get the blind
  second reading (`model-choice.md`).
- Successor helpers in a later round read their predecessors' notes first (the brief lists the files).
- **Results from another person or chat** (a verification commission, a relative, a paid researcher): before
  merging, re-open at least the scans behind any *changed* date or name, and import each fact with its
  citation, not just its label.
- Set a cross-pollination point: when one helper finds a new place or name, update the brief and message
  the others.
- When reporting to the user, name helpers still running and post a short follow-up when each finishes.
