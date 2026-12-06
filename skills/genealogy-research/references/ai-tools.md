# AI tooling for genealogy (status December 2026)

## Where to keep the tree

- **Gramps / Gramps Web** — open source, self-hostable; best-served platform for MCP. Recommended if the
  user wants an agent to read and write the tree.
- **GEDCOM file** — universal exchange format; every program imports/exports it. This skill's scripts
  read GEDCOM 5.5/5.5.1 and write 5.5.1.
- **WikiTree** — free collaborative tree with a free read-only API (public profiles need no auth).
- **FamilySearch Family Tree** — API closed to individuals (approved partner organisations only), and it
  does not search historical records.

## MCP servers

| Server | For | Notes |
|---|---|---|
| Genealogy-MCP/gramps-mcp | Gramps Web | 19 operations via search/execute meta-tools; AGPL-3.0; active (v2.2.1, Mar 2026) |
| cabout-me/gramps-mcp | Gramps Web | 16 tools incl. relationship discovery; AGPL-3.0 |
| nikkoxgonzales/mcp-grampsweb | Gramps Web | 16 tools, TypeScript, MIT |
| Scormave/gramps-web-mcp | Gramps Web | .NET 10, HTTP transport |
| airy10/GedcomMCP | GEDCOM | 53 tools, create/edit/query; MIT |
| sjmatta/gedcom-mcp | GEDCOM | 24 query tools; `uvx gedcom-server --gedcom-file tree.ged` |
| Genealogy-MCP/gedcom-mcp | GEDCOM | read-only, 7 tools; AGPL-3.0 |
| PeWu/wikitree-mcp | WikiTree | no auth; Apache-2.0 |
| Genealogy-MCP/wikitree-mcp | WikiTree | 12 tools; AGPL-3.0 |
| ibarrajo/research-sources-mcp | LoC newspapers, WikiTree, OpenArch, Find a Grave | cross-references a person across sources; MIT |
| ibarrajo/tree-analyzer-mcp | tree QA | duplicates, timeline checks |
| peterdewit/genealogy-postgres-mcp | research memory | PostgreSQL store across sessions |
| JonathanReiss15/familysearch-mcp | FamilySearch | uses the user's browser session, not an API key — check FamilySearch terms |

No MCP server exists (as of Dec 2026) for Geneteka, Szukaj w Archiwach or any Polish/Central European
record site — this skill covers them through WebFetch and the browser.

## Using an MCP tree alongside this skill

1. Read the tree through the MCP server; export or reconstruct a GEDCOM view if useful and run
   `gedcom_research_queue.py`.
2. Research with this skill.
3. Propose additions (people, events, citations) as a list; write them through the MCP server only after
   the user confirms. Never overwrite existing data silently — add alternative facts with sources.

## Other genealogy skills (methodology overlap)

emaynard/claude-family-history-research-skill (GPS planning), sliday/genealogy-research,
Kinprove/genealogy-research-recipes, mattprusak/autoresearch-genealogy (Obsidian vault). This skill
already contains the GPS workflow; those add templates if the user wants them.
