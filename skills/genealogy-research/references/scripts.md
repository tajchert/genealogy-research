# Scripts: options and output

Read before running a script whose options you don't know (`--help` works too). `S` is the skill folder; run them as
`python3 $S/scripts/<name>`.

| Script | Does |
|---|---|
| `gedcom_research_queue.py tree.ged --root @I3@ [--csv q.csv]` | Research queue: generations from the root, every gap with year windows and Geneteka region. `--find "jan hofman"` lists matching xrefs; `--dump @I5@,@I7@,…` prints full records (notes cleaned) for helpers; `--ancestors-json out.json` exports the root's ancestors. |
| `gedcom_patch.py tree.ged --apply findings.json -o tree_b.ged --changelog changes.tsv [--lang en]` | **Correct the user's own tree in place**: same xrefs/_UIDs, corrected events keep the old value as "Poprzednio w drzewie / Previously in tree", new people/families/sources added, idempotent re-runs, change list. Also a library for apply scripts, `--validate` (structure; warnings for duplicate BIRT/DEAT, empty families and impossible chronology: event before birth or after death, parent or marriage age, child born after a parent's death, lifespan over 105) and `--find`. `--apply` prints the same warnings (both show 50; `--all-warnings` shows all). They block nothing: check each against the sources. |
| `geneteka_url.py --batch searches.tsv --start-no 1` | Numbered table of Geneteka links for the user (one search per line, couple searches, numbering across rounds); `--surnames … --regions … --markdown` matrix; `--human-only` single URLs. |
| `parse_geneteka_pdf.py results/*.pdf --links links.md [--json rows.json]` | The user's Geneteka print-to-PDFs (or pasted text) → rows, query, hit count; warns when only page 1 was printed; reconciles PDFs with the numbered links. |
| `record_sources.py --list --country US --type death` / `--show ID` / `--fetch ID --surname X` / `--urls` | Catalogue of tested record sources, Poland included (`--list --country PL`, `--find TEXT`): birth, marriage, death, cemetery, migration, war and persecution databases. Builds and runs queries under the `--robots` mode; `--check` shows whether a site still works. |
| `record_access.py --country PL --type D --year 1944` | Archival or still at the civil registry, where to request it, and who may order it (descendants yes, collateral relatives no). |
| `gedcom_photos.py tree.ged --json photos.json --skip-living` | Lists photos/documents attached in a GEDCOM export with the people on them and safe file names (MyHeritage links expire — see `search-other-sites.md`). |
| `findings_to_gedcom.py findings.json -o new.ged [--base user_tree.ged]` | Findings-only GEDCOM 5.5.1 with sources, witnesses/godparents (ASSO) and per-fact quality; `--base` reuses the user's IDs. `--merge` only appends (warns on duplicates) — to correct, use gedcom_patch.py. Validates the JSON first (`--check`). Going to MyHeritage: `search-other-sites.md` → Uploading a tree. |
| `findings_to_xlsx.py findings.json -o workbook.xlsx` | The findings workbook: People, Records, Research log, To-do, Assumptions. |
