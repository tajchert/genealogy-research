# Methodology

Contents: GPS · Classifying evidence · Identity rules · Confidence labels · Ambiguous readings and
hypotheses · Kinship links · Citation · Research log and negatives · Verification and corrections ·
Conflicts · Bracketing · Verifying compiled trees · Family legends, documents and memories · Scope and stop
conditions · Privacy

## Genealogical Proof Standard (GPS), applied

1. **Reasonably exhaustive search** — search every source likely to hold the answer for that place and
   period (index *and* scans; parish *and* civil copies; neighbouring parishes), and log negatives.
   Reading a short parish range in full (all deaths over a few decades) gives real negatives, unexpected
   relatives and exact dates from margin notes. Climb in this order:
   - **Marriages first.** In narrative-format acts (Duchy of Warsaw/Congress Poland from 1808) a marriage act
     gives ages, birthplaces, both sets of parents and witnesses, so it jumps a generation. Then fill in siblings from baptisms: a full-sibship pass over all children of the
     couple shows a first marriage, the naming pattern and the move between villages.
   - **Use the person's later documents as anchors.** A marriage act saying "born in X, parish Y" beats an
     assumed birth parish. Witnesses and godparents who share the bride's or groom's surname point to
     siblings and in-laws.
   - **No Catholic marriage where expected?** Check the other confessions that served the place (Lutheran,
     Orthodox, Greek Catholic, Jewish), including their parishes in neighbouring towns. German-named
     families in Congress Poland may sit in a Lutheran parish, often in another town and serving a whole
     county; check it when the Catholic search is a full negative. Its books may be in a state archive or
     AGAD and missing from the indexes.
2. **Complete, accurate citations** — enough for anyone to find the same page again.
3. **Analysis and correlation** — classify each piece of evidence and compare them.
4. **Resolution of conflicts** — explain why one version wins, don't ignore the other.
5. **Written conclusion** — short, reasoned statement of what is proven and why.

## Classifying evidence

- **Source**: original (the parish book, or its contemporary duplicate) vs. derivative (index,
  transcription, later certificate, family tree online).
- **Information**: primary (informant witnessed the event — father reporting a birth) vs. secondary
  (age at death reported by a grandchild).
- **Evidence**: direct (states the answer) vs. indirect (answer must be inferred, e.g. parents' names
  from a sibling's record).

An online tree (MyHeritage, Geni, Ancestry, WikiTree) is a lead, never a source — trace its claims to
records.

## Is this the same person? (identity rules)

Require **name + at least two independent matching identifiers**, e.g.:
- parents' given names, plus mother's maiden name
- village/house number consistent over records
- age consistent within tolerance (marriage ±3 yrs; death ±10 yrs for adults)
- spouse's name
- occupation/social status consistent
- godparents/witnesses recurring

Red flags: two people with the same name in the parish (check deaths of infants with the same name — a
later sibling often reused it); a "match" from a parish where the family never appears again; index-only
evidence that the scan contradicts.

When two candidates fit, keep both as leads, list what distinguishes them, and look for the decisive record
(marriage with parents, death with spouse).

- **"The act is proven" and "this is my ancestor" are two separate facts.** An act can be read perfectly
  while the identification stays Almost certain until a marriage act or a margin note ties it to the line.
  Label each one separately.
- **Write the identification test down**: do the names, ages, occupation, place, spouse, witnesses and
  godparents match? And is there a **second person of the same name** in that parish within the year window?
  Search for one before attaching a hit. A same-surname hit in the right region is a namesake until the
  parents or spouse match: one project rejected more than ten of them (officers, a student in a newspaper, a
  miller).
- **Namesakes inside the family.** An uncle and a nephew, or a grandfather and a grandson, often share a
  given name and surname. List such pairs and check each fact against both people. Family memory and
  earlier reports merge them: a story told of one man often belongs to his namesake uncle.
- **Find the target's own act before attaching to a look-alike.** A "father" with the right name found in
  another parish turned out to be someone else. The question closed only when the target's own baptism
  turned up.
- **Do the age arithmetic before listing a candidate.** Could this man have been the father in that year?
  Could the mother still bear a child? A re-read age (27, not 21) ruled out a proposed father outright.
- **Conflict first.** Resolve any conflicting attribute (a wife's age that doesn't fit, a different spouse)
  before extending the line another generation. In one project 2–3 days went into a branch that turned out
  to be another family, and the signal had been in an early age conflict.

## Confidence labels — per FACT, not per person

- **Proven** — meets every condition under "When a fact is Proven" below.
- **Almost certain (Prawie pewne)** — several independent records point the same way, nothing
  contradicts them, but no record states it outright (e.g. brother-in-law as godfather + matching age
  + same suburb). Users asked for this level to separate strong FAN conclusions from weak ones. Still
  not Proven; in prose "prawie pewne", never "z pewnością". Write down the reasons for and against it
  and the single record that would upgrade it (`assumptions` → `evidence`, `would_refute`).
- **Probable** — index only; or one original record whose information is secondary (parents of an
  elderly person named by non-kin declarants in a death act; age at death); or a sound indirect
  (FAN-club) argument with no conflict.
- **Lead** — name/place fit only. Compiled online trees (MyHeritage, Geni, family websites) and
  published genealogies without sources stay here until one of their facts is checked against a
  record; check one cheap fact first, and if it holds, raise the rest to Probable with a note.
- **User tree** — from the user's own tree, papers or stories; shown separately, never raised to
  Proven by repetition.
- **Disproven** — keep it (e.g. "Amalia Hoffmann 1844 is the daughter of an older Krzysztof, not
  ours") so nobody re-adds it.

### When a fact is Proven

This is the only definition; every other file points here. All of these must hold:

1. **The main session has opened the scan** (or the official copy, odpis) and read the field itself. An index row
   or a helper's report is not enough.
2. **The information is primary** (a father reporting his child's birth) **or corroborated** by an independent record.
3. **The identity is shown separately**: two identifiers and a same-name check.
4. **No record contradicts it**, or the conflict is explained in writing.
5. **Identity-critical fields** (mother's maiden name, parents, ages, birth date and place, spelled-out numbers,
   double dates) **have a second, blind reading that agrees** (protocol: `model-choice.md`), from another model family.

**Only one provider, or one agent working alone?** Two readings by the same model family share mistakes, so
condition 5 is met only when the proof is strong and nothing is at risk. All of these must hold:

- the field is plainly legible, with no `[?]` and no letter or numeral that could be read another way;
- a second reading agrees: a fresh helper reading blind or, with no helpers, your own new letter-by-letter
  transcription from a fresh full-size crop, written down before you look at the first one;
- something independent of your reading agrees too: another act, the duplicate book, a signature, an index made by
  other people, or the act's own cross-check (age in words against the birth date). The user's tree and compiled
  trees don't count;
- nothing is at risk if the reading is wrong: the fact doesn't overturn a value in the user's tree, settle a conflict
  or choose between namesakes. Those wait for a reader from another provider, or the user.

Record it in `read_by` as `same-family` or `single-agent`. If anything is missing or in doubt, the fact stays Almost
certain, and a to-do says what would settle it.

A person can be Proven while her birth date is a Lead. Store confidence on each event in
findings.json. Prose must not outrun the label: no "almost certainly" / "z pewnością" for a
Probable link. GEDCOM QUAY mapping: Proven 3, Almost certain 2, Probable 2, Lead/User tree 1, Disproven 0.

## Ambiguous readings are working hypotheses

- A reading marked [?] or a completed fragment ("Ворон[…]" → "Woronie") is a hypothesis. Never use
  it as an identifier in an identity argument, never build on it ("coopering was the family trade"
  from an uncertain бочаръ/гончаръ), never put it in a title, headline, diagram or GEDCOM place.
- Keep the uncertainty in every downstream copy (findings, outputs, helper briefs). Give helpers
  the alternatives, not the favourite.
- Before publishing or spending more than one search on it, test each alternative against what you
  already hold: relatives found elsewhere, witnesses' residences, the person's railway line or
  trade, the governorate the act was written in, distances.
- Confirm a place in a second record before committing a helper to it.
- **Check every same-name place, not just the convenient one.** Pin a place by its parish, the neighbouring
  villages named in the acts and the act's own county. A gazetteer alone can be wrong: one gave the wrong
  county. Once, a place judged "almost certain" dropped to Probable after a town differing by one letter was
  checked.
- **Test a hypothesis by predicting** what the next record must say if it is true (ages, witnesses,
  godparents, a margin note), then read for exactly that.

## Before raising a kinship link or printing it

- List every act the argument uses (godparent, witness, declarant, shared house). Re-open each scan
  yourself and copy the original words into findings (`quote`): given name, age, trade and residence as
  written. A summary from an earlier session or a helper is not enough — in one project "Krzysztof
  Hofman was a witness (1868)" carried a kinship argument for five sessions; the act says "Krystian
  Hofman, carpenter, 60": a different name, age and trade.
- German given-name pairs are not interchangeable in a reading: Christian/Christoph (Krystian/Krzysztof),
  Gottlieb/Bogumił, Johann/Jan, Wilhelm/Wilhelmina. An equation is a hypothesis with its own label.
- Two men with the same given name and trade around one family (Paweł Hofman and Paweł Zieliński, both
  locksmiths in one town): when a new record introduces such a look-alike, re-open the earlier act and
  check the surname as written, the signature and the age before using either.
- Building a gallery of key records is a cheap re-verification: do it before a book goes out.

## Citation format

Short and complete, original-language names of institutions:

> Parafia rzymskokatolicka w Licheniu, Akta stanu cywilnego, urodzenia 1851, akt 30 (Franciszek
> Białecki); Archiwum Państwowe w Koninie, zesp. <no.>, sygn. <no.>, skan <n>;
> https://www.szukajwarchiwach.gov.pl/… (accessed 2026-12-03). Indexed in Geneteka (wielkopolskie).

For FamilySearch images: collection or catalogue title, film/DGS number, image number, URL.

## Research log and negatives

`date | person (ID) | question | source | parameters (region, type, names, years, mode) | result (n hits / none) | negative (full/partial/non_informative/retry) | index coverage checked? | conclusion | next step | by (main/helper)`

For scan-by-scan negatives: `year · unit · scans checked · entries seen under the letter · unread/illegible rows`.

**Say which kind of zero it is** (`log` → `negative`):
- `full`: the whole range was searched in a source that covers it (the index covers those years, or every
  scan was read). Only this is a negative.
- `partial`: only part was seen (one index file, letters A–K, 3 of 5 years). Write down the coverage reached.
  "Only the last index file opened" was written up as a negative and had to be withdrawn.
- `non_informative`: the source can't answer the question. The parish or years aren't indexed, the book isn't
  online, the portal search covers only page text or is a catalogue rather than a name index.
- `retry`: timeout, HTTP 503/429. **Never a negative**: retry once with a longer timeout, then log
  "retry later" with the URL. Early timeouts were read as empty results more than once.
- Blocked (geo-block, bot check) is not a zero at all: no retry; it goes to `todo` with `needs` (the user's own
  connection or a click), see `search-recipes.md` §10.

**Check the log before every search and every brief.** List the surname, place and years already done in the
brief as "already searched, don't repeat". In one project a brief re-ordered a marriage search finished three
weeks earlier, and 28 queries were re-run in later sessions.

**A negative is per site and per index.** Write "not on metryki.genealodzy.pl", never "not online",
until every host listed in sources-*.md for that parish and year has been checked (szukajwarchiwach,
metryki, regional digital libraries, FamilySearch). A Geneteka zero in a parish Geneteka doesn't index
(e.g. Biała Podlaska) is not a negative at all — log it as "not indexed". (A helper's "not on metryki"
once became "not online" in a report while the book sat on szukajwarchiwach; a direct-line question was
sent to a paid request for nothing.)

## Verification and corrections

- A fact found by a helper or an index is Proven only under the conditions above; the citation says who read it.
- When a conclusion is overturned, correct findings.json, regenerate every output, update helper
  briefs and drafted letters, tell the user, and keep the withdrawn version as Disproven.

## Conflicts — common patterns

- Different ages across records → collect **every** stated age (children's baptisms, marriages, deaths,
  registers) and the birth year each implies. With two or three records, prefer the one closest to the
  event; with many, take the cluster and flag outliers (one "37" against seven records pointing to
  c. 1809 is a clerk's error). Always ranges, not points; never average.
- **Never rule a person in or out on one age.** Use two ages from different dates. A mother judged "too
  young" from one act was 28, 33 and 38 in three others. When a hypothesis hinges on one number, have that
  number re-read first (`model-choice.md` → blind double reading) and say so in the brief.
- One woman, several given names (Anna 1865/1877, Helena 1906, Marianna 1913) → merge only with at
  least two identifiers besides the surname (maiden name, husband, child, residence, consistent
  age); record it under `assumptions`, keep the weakest instance Probable. Before splitting one woman into
  two because her maiden name is spelled differently, build a spelling table from all her acts and compare
  ages, parents and witnesses.
- A wife with a different given name in a later act → check for a **second marriage** (the husband is a
  widower in a later act) before calling it a scribe's error. One man's first and second wives shared a
  given name.
- A direct statement ("born in Kolno") is not weakened by a pattern among other people with the
  surname (other Hoffmanns born in the same Prussian Kreis) — the pattern is a lead for the generation above.
- Kinship from co-residence, shared trade and godparents is indirect evidence: Probable (at most Almost
  certain with several independent strands). Write down which record would settle it.
- Two given names for one woman in different sources → first check whether one is her **mother's or
  mother-in-law's** name (generation slip in compiled trees: "Agnieszka" was the bride's mother in the 1862
  marriage act; the wife was Józefa). Read the marriage act naming the bride's parents.
- Given-name variants across acts can both be real: double names used alternately (Józefa /
  Konstancja-Józefa; Marianna / Konstancja), or a different name in a later act written from hearsay.
  Prefer the contemporaneous primary record as the main name; keep the other as an alias (GEDCOM
  `NAME … / TYPE aka`), never in brackets inside the given name.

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
- Mother's maiden name varies (Kowalska vs Kowalczyk, or a stepfather's surname) → find her baptism or
  her parents' marriage.
- Different birth places → residence at the time vs. actual birth village; check neighbouring parishes.
- Index says X, scan says Y → scan wins; report the index error to the index maintainer if the user wants.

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
  evidence, not disproof: say so.
- **Job and journey stories** (work in a distant province, a stint abroad) are tested by the occupation
  ladder in the children's acts (labourer → clerk → official), by gaps with no record, and by
  professional lists: railway and forestry yearbooks, officer and promotion lists, official gazettes,
  directories (often full-text searchable; Probable until a second identifier matches). Don't infer where
  someone went from an occupation alone.
- **Interviews**: a dated source with the interviewee, medium and direct quotes; everything in it is
  `user_tree` until a document agrees. Mark errors in an automatic transcript. Ask for **documents and
  objects** rather than memories (ID cards, military booklets, funeral cards, grave photos, notes, engraved
  items), with an exact reading task for each. A date on a keepsake may be a gift date. When it conflicts
  with an act, the act wins and the object goes in a note (`sources-20th-century.md` §8).

## Scope and stop conditions

- **Give each open question a stop condition before you search**: which record would answer it, which sources
  could hold that record, and what happens when they are exhausted (archive letter, FamilySearch-centre visit,
  or "unanswerable online"). First check that the record type survives and is online for those years
  (catalogue, fonds description, the portal's year list). If it isn't, the next step is a letter or a visit,
  not more searching. One project re-listed the same offline blockers as "most promising next searches"
  in three rounds.
- **Time-box one-name and surname-origin studies.** Set the budget (sessions, queries) and the question up
  front ("which branches can't be ours?" or "where does the name first appear?"). Collect every mention with
  its variants, cluster the mentions into persons and families, map first occurrences by region and decade,
  and record rejected merges. A cluster of the surname in another region is a lead for the generation above,
  never a link. A German form and a Polish form of a similar surname can be separate name families
  (`search-recipes.md` §11).

## Privacy and ethics

- Living people (born within ~100 years, no known death): only what the user gives; don't search for
  current addresses or personal data. Family-facing outputs show name, birth year and relationship
  only (spouses of living people: name only); public outputs omit them. Helpers that stumble on a
  modern record note "modern hit, not pursued". Builders enforce this from the `living` flag.
- Recent records (births <100 yrs, marriages/deaths <80 yrs) are legally restricted in Poland — the user
  requests copies from the USC as a relative.
- Sensitive findings (illegitimacy, adoption, foundlings, unexpected parentage) — report factually and
  gently; they are common in 19th-century records.
- Respect site terms: volunteer indexes are not bulk APIs; credit the indexing society.
