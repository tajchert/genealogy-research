# Working in parallel (subagents)

Contents: split and ownership · many scans · small main session · wide sweeps · the brief file (template) · merging and verification.

## Split and ownership

- **Split by source or site, not by person.** A "Biała books 1857–1880" helper and a "FamilySearch
  Łomża Lutheran films" helper work; a "find everything about Adam" helper duplicates others.
- **One owner per rate-limited resource**, per session (all helpers share one IP):
  - Geneteka: never a helper. The main session prepares the link table for the user, or in `ignore` mode
    searches it itself at human pace (`search-recipes.md`).
  - szukajwarchiwach, grobonet: one owner each, serial, with gaps.
  - The user's browser: a single shared resource. Each browser helper opens **its own tab** and touches
    no other tab; at most two browser helpers at once; never use the user's tab to get round throttling.
- **Web-only helpers** (no browser) do catalogues, holdings, narrative and local-history sources,
  surname distribution, request letters — never scans online (they read zero in a real session:
  unit pages, metbox images and FamilySearch are browser-only). Give them a "needs browser" output list
  instead of letting them prove sites are blocked. **Check each helper's tools before assigning portal
  work**: subagents, other providers' agents and other harnesses may lack the browser. Say in the brief whether the helper has one.
  FamilySearch or GenBaza: have the user sign in before the helper starts.
- **Big unindexed books**: fix an image → year map first, then split into chunks of about 30 images per
  reader (helpers hit their turn limit after about 35), with a blind second reader on the key acts.
- **Blind readers are not briefed helpers.** A blind second reader never gets the brief, the tree or earlier
  readings: only neutral file names, a locator (act number, year, page; no expected first words) and the field
  list (`model-choice.md`).
- **Pick the reading model per helper** (`model-choice.md`): Sonnet 5.6 low to find an act, Opus 5.6 low to
  read it, Opus 5.6 medium when that fails or the document is very important; other subscriptions have their own picks. Set the model and effort explicitly on every
  helper. Cheap models (Haiku, GPT-6 Luna) may do link tables and catalogue work, never scan reading.
- **Route each record to the site that holds it before assigning it** (availability notes in the partition file, the Geneteka
  row's scan link, the metryki collection list). A record given to the wrong site's helper comes back as a
  false "not online". Check what is online first.
- **Own books, not people**: when a line needs one archive's records for several people (e.g. Standesamt
  births *and* marriages in one Kreis), give that archive to ONE helper with all the people.
- **Confirm the place before committing a helper.** First task for
  any place-based helper: confirm the place in a second record — or give it all alternatives.
- **Redirect helpers with a message as soon as a place hypothesis changes.**
- Take places from the person's own vital records, never from a relative's burial or later address.

## Many scans: save first, then read

For a whole register or more than about 30 scans, where the site's terms allow saving them (not GenBaza, FamilySearch, Matricula, Archion or MyHeritage;
files the user already holds are fine):

- One job saves the scans in the browser at the site's pace, named by unit and scan number, with a list of failures. Readers then read
  separate ranges from disk; they need no browser and never fetch. In one project about 305 scans took over an hour to save and five
  readers about 5 minutes to read, while readers who fetched their own took 20 minutes to 2 hours.
- About 30 scans per reader, fewer for dense pages, at most 5 readers at once. Careful transcription: 8-10 acts per reader, since zooming fills the
  context.
- Each scan is marked **read** (every name), **skimmed** or **not opened**. Only "read" supports a negative, and a failed download is a gap.
- A hit is a lead until the full-size original is opened and a blind second reader agrees.

## Keep the main session small

- Helpers write facts to files (`facts_<topic>.json`) and return counts, decisions and paths, not transcriptions.
- Look at crops or contact images, not full pages; more than a few photos go to a reader helper that returns text.
  This is for surveying: before a fact becomes Proven the main session opens that act's scan itself (`methodology.md` → When a fact is Proven).
- Summarise old reports once, into a file. Keep a state file (done, running, open, next) and update it before each wave.
- Importing into the tree or a book is a job for a separate session that starts from the files.

## Wide sweeps (many libraries, names and places)

1. Wave 1: one shared search run, not one per helper (`digital-library-search`: `library_search.py batch`). Split its hits by topic
   among helpers that read the pages.
2. Merge, then make the next wave from the open list: unopened hits, sites that didn't answer, new names and places.
3. A second round on the same topic goes to the same helper, which knows the pages.
4. Stop when a wave brings only known facts.

## The brief file

Write one shared brief (`brief_<topic>.md`) and point every helper at it; append dated UPDATE sections
when the plan changes, and also message running helpers.

**Verify the brief before handing it out.** Helpers copy brief mistakes faithfully. Check every unit id, year,
film/DGS number, start image and archive addressee against the live portal or catalogue. Generate the
"already searched" list from `findings.json` → `log`, not from memory.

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
- First: load skill(s) <names>; automation mode <strict|explicit|ignore>, also for requests you write by hand; call each tool
  you need once and report at once if one is missing.
- Sites: <site>: robots/terms status, pages allowed, seconds between requests (copy limits already in our notes). Site not listed:
  in `strict` or `explicit` read its robots.txt (in `strict` its terms too) and report before loading more than a few pages.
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
- Helpers: S=$(dirname "$(find / -path '*/genealogy-research/SKILL.md' 2>/dev/null | head -1)");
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
  marked NEW or ALREADY KNOWN (search findings.json by name, date and place first; say what you searched)
- hits not opened: number and where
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
  version, change-log number) is assigned at merge.
- **Check a helper's "finished" claim against its files** before it goes into the log. Negatives that quietly list gaps
  need the same check.
- Before a helper's fact becomes Proven, the main session opens the cited scan of that fact
  (re-using the helper's tab if its helpers are still loaded) and the citation says who read it. Helpers
  drop mothers' names and "deceased" flags, and misplace dates. All conditions: `methodology.md` → When a fact is Proven.
- Successor helpers in a later round read their predecessors' notes first (the brief lists the files).
- **Results from another person or chat** (a verification commission, a relative, a paid researcher): before
  merging, re-open at least the scans behind any *changed* date or name, and import each fact with its
  citation, not just its label.
- Set a cross-pollination point: when one helper finds a new place or name, update the brief and message
  the others.
- When reporting to the user, name helpers still running and post a short follow-up when each finishes.
