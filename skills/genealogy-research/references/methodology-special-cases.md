# Methodology: special cases

Contents: bracketing an unknown date · auditing the user's tree and compiled trees · family legends, documents and
interviews · surname studies. The core rules and labels are in `methodology.md`.

## Bracketing an unknown date

- Bracket a missing death with **last seen alive** (declarant, witness, godparent, signature, employer
  record) and **first seen dead** ("widow"/"wdowa" in the spouse's act, "late"/zm./покойный in a child's
  marriage act). Write both brackets and the record that would settle it into `todo`.
- Absence from a grave database or one parish's index is not evidence of death elsewhere: say "not found
  in X", not "most likely died elsewhere". Date grave and database negatives and re-check them when new
  databases appear: a grave once logged as missing was found later.
- When sources give conflicting years (three family accounts, three death years), store the bounds the
  documents support ("after <year>", from the last yearbook entry naming him) plus the list of conflicting
  claims, each with its source. Don't pick one and don't average.
- Dates inferred from other people's events (a marriage year guessed from the first child) go into a
  note as a Lead. Structured date fields need an act or a document.

- **Many birth years missing in a tree**: leave out people who may be living, then go through everyone quickly rather than a few deeply: (1) acts already
  transcribed (a child's birth act gives the parents' ages), (2) scans already held where the age was skipped, (3) the person's own marriage, death or
  child's act where the place is known, (4) one pass through the indexes. Write the result as "about". Ages of 30, 40, 50 are often rounded: prefer an age given
  young or by the person. A guess from the children's ages is not a birth year.

## Verifying the user's tree and compiled trees (errors seen in practice)

Once the direct line is secured, offer a verification sweep of everything still labelled "User tree":
list each fact with the record that would prove it, grouped by branch, separating what is online from
what needs a USC copy or archive request. Users want one standard and dislike "according to the family
tree" inserts in a book. For an online tree (MyHeritage, a relative's site), compare person by person
against the evidence and class each difference "tree wrong / tree right / unknown". Tree values stay
`user_tree` or `lead` until a record is read: in one comparison, birth years were off by 1–3 and one person's
parents had been swapped with another's. Typical errors found:
- number words misread: trzynastego ↔ trzydziestego / тринадцатаго ↔ тридцатаго (13 ↔ 30),
  dwunastego ↔ dwudziestego (12 ↔ 20); dates off by one (registration vs birth, "wczoraj");
- generation slips: a mother-in-law or grandmother entered as the wife;
- same-name places: Stary Dzików for Dzików (Tarnobrzeg); Piaski the town for Piaski the Lublin suburb;
- surnames in the genitive plural stored as the surname ("Nowakowskich"); garbled surnames (Marczak for
  Walczyk — fixed by a relative's memory);
- occupations or birthplaces copied from another person of the same name.

## Family legends, documents and memories

- **Source card for every family document and account**: author, date written, medium (typed note,
  letter, phone call, engraving), and the copy chain (who copied or retold it from what). Two copies of one
  typed family history, or a relative retelling it, are **one source**, not independent confirmation. In
  one project such a history was attributed to the wrong writer and then counted twice. Later, an
  "independent version" of a legend turned out to be a second-hand phone summary of the same text.
- **Split a legend into clauses** (who, what, when, where, which war or job) and test each clause against a
  timeline of the named person's records. Legends often merge two people or two generations: one man's
  job and a relative's war service end up in one story. A man born two decades after a war can't have
  fought in it, so look for the relative the story fits (same given name, one generation up or down).
- **Typical distortions**: the wrong war (a better-known one named), the wrong generation, a shared given
  name, a province named instead of a town (or the reverse), a nickname or alias that sounds like a place
  or surname. List every place in a story and test it against the documented residences first.
- **Noble-origin stories** (an ennobled ancestor, land granted long ago) are tested by status words in the acts
  (szlachetny/urodzony/nobilis vs sławetny/civis/мѣщанинъ), occupations and heraldic sources. A typical
  honest result is "cannot be confirmed; the acts show townspeople and artisans". That is absence of
  evidence, not disproof: say so. Full method and sources: skill `nobility-research`.
- **Job and journey stories** (work in a distant province, a stint abroad) are tested by the occupation
  ladder in the children's acts (labourer → clerk → official), by gaps with no record, and by
  professional lists and personal files (`sources-poland-occupations.md`): railway and forestry yearbooks, officer and promotion lists, official gazettes,
  directories (often full-text searchable; Probable until a second identifier matches). Don't infer where
  someone went from an occupation alone.
- **Interviews**: a dated source with the interviewee, medium and direct quotes; everything in it is
  `user_tree` until a document agrees. Mark errors in an automatic transcript. Ask for **documents and
  objects** rather than memories (ID cards, military booklets, funeral cards, grave photos, notes, engraved
  items), with an exact reading task for each. A date on a keepsake may be a gift date. When it conflicts
  with an act, the act wins and the object goes in a note (`sources-20th-century.md` §8).

## Surname and one-name studies

- **Time-box one-name and surname-origin studies.** Set the budget (sessions, queries) and the question up
  front ("which branches can't be ours?" or "where does the name first appear?"). Collect every mention with
  its variants, cluster the mentions into persons and families, map first occurrences by region and decade,
  and record rejected merges. A cluster of the surname in another region is a lead for the generation above,
  never a link. A German form and a Polish form of a similar surname can be separate name families
  (`search-recipes.md` → Name variants).
