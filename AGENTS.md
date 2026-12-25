# Genealogy research skills — agent guide

## Layout
- `skills/<name>/` — one folder per skill: `SKILL.md` (workflow, short), `references/*.md` (detail, loaded on
  demand), `scripts/*.py` (Python 3, standard library only; optional extras degrade gracefully),
  `assets/` (browser JS helpers, templates).
- Skills: `genealogy-research` (main: parish/civil records, findings.json, GEDCOM), `old-photo-search`
  (historical photos of people and places), `newspaper-archive-search` (digitised newspapers and periodicals), `digital-library-search` (Polish
  digital libraries; registry in `assets/libraries.json`).
- `.claude-plugin/marketplace.json` — one plugin listing every skill.
- `scripts/build-skill.sh` — builds `dist/<skill>.skill` (+ `.zip`) for every skill folder.
- `.github/workflows/release.yml` — on `v*` tag: smoke-tests scripts, builds and attaches bundles.

## Commands
```bash
for f in skills/*/scripts/*.py; do python3 "$f" --help > /dev/null || echo "FAIL $f"; done   # smoke test
./scripts/build-skill.sh                                                                      # bundles
python3 skills/genealogy-research/scripts/record_sources.py --check [ids]                     # live source test
claude plugin validate .                                                                      # manifest
./scripts/check-shared.sh  # shared portal files identical across the side skills
for s in genealogy-research old-photo-search newspaper-archive-search digital-library-search; do python3 -m unittest discover -s skills/$s/tests; done  # offline tests
```

## Conventions
- `findings.json` (schema: `skills/genealogy-research/references/findings-schema.md`) is the shared
  record for all skills; side skills append to its `sources`, `records`, `log` and `todo`, never fork it.
- Confidence labels: proven, almost_certain, probable, lead, user_tree, disproven.
- Privacy: deceased people only; living people reduced to name/birth year/relationship in family
  outputs, omitted from public ones.
- Keep `SKILL.md` short; detail belongs in `references/`. Reference files over ~150 lines get a contents line.
- Every site status note says when it was checked (e.g. "checked Dec 2026") and how it is reachable
  (WebFetch / browser / user only).
- Respect site terms: no scraping behind bot walls; hand the user one-click links instead.
- Record sources outside Poland: `skills/genealogy-research/assets/sources/<region>.json` plus a guide
  `references/sources-<region>.md`; fields and rules in `references/sources-catalogue.md`. `verified` needs `--check` ok.
- Portal adapters live in `skills/<skill>/scripts/portals/<id>.py` (auto-discovered); `portal_common.py` and shared
  adapters must stay byte-identical across the three side skills that have them. Never bypass bot walls.
