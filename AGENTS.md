# Genealogy research skills — agent guide

## Layout
- `skills/<name>/` — one folder per skill: `SKILL.md` (workflow, short), `references/*.md` (detail, loaded on
  demand), `scripts/*.py` (Python 3, standard library only; optional extras degrade gracefully),
  `assets/` (browser JS helpers, templates).
- Skills: `genealogy-research` (main: parish/civil records, findings.json, GEDCOM), `old-photo-search`
  (historical photos of people and places), `newspaper-archive-search` (digitised newspapers and periodicals), `digital-library-search` (Polish
  digital libraries; registry in `assets/libraries.json`).
- `docs/` — maintainer notes that no skill loads (scan-model benchmark).
- `.claude-plugin/marketplace.json` — one plugin listing every skill.
- `scripts/check-*.py`, `gen-tables.py` — consistency checks run by `check.sh` (tests in `scripts/tests/`); after changing an
  adapter's `PORTAL` or `libraries.json`, run `python3 scripts/gen-tables.py`.
- `scripts/build-skill.sh` — builds `dist/<skill>.skill` (+ `.zip`) for every skill folder.
- `.github/workflows/` — `ci.yml` runs `scripts/check.sh` on pushes to `main` and pull requests; `release.yml` builds and
  attaches the bundles on a `v*` tag.

## Commands
```bash
./scripts/check.sh             # every offline check (~15 s): run before each commit
python3 -m unittest discover -s skills/<skill>/tests                        # one skill's tests
./scripts/build-skill.sh       # bundles
python3 skills/genealogy-research/scripts/record_sources.py --check [ids]   # live source test
claude plugin validate .       # manifest
```

## Conventions
- `findings.json` (schema: `skills/genealogy-research/references/findings-schema.md`) is the shared
  record for all skills; side skills append to its `sources`, `records`, `log` and `todo`, never fork it.
- Confidence labels: proven, almost_certain, probable, lead, user_tree, disproven.
- Privacy: deceased people only; living people reduced to name/birth year/relationship in family
  outputs, omitted from public ones.
- `description` in `SKILL.md`: at most 1024 characters, no `: `; triggers of the four skills must not overlap.
- The "Which skill does what" block is the same in all four `SKILL.md` files (`scripts/check-skills.py`).
- What makes a fact Proven is defined once, in `genealogy-research/references/methodology.md`; other files point there.
- Keep `SKILL.md` short; detail belongs in `references/`. Reference files over ~150 lines get a contents line.
- Every site status note says when it was checked (e.g. "checked Dec 2026") and how it is reachable
  (WebFetch / browser / user only).
- Respect site terms: no scraping behind bot walls; hand the user one-click links instead.
- Record sources (Poland and abroad): `skills/genealogy-research/assets/sources/<region>.json` plus a guide
  `references/sources-<region>.md`; fields and rules in `references/sources-catalogue.md`. `verified` needs `--check` ok.
- Portal adapters live in `skills/<skill>/scripts/portals/<id>.py` (auto-discovered); `portal_common.py` and shared
  adapters must stay byte-identical across the three side skills that have them. Never bypass bot walls.
