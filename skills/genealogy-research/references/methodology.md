# Methodology

Contents: proof standard · classifying evidence · identity rules · confidence labels · when a fact is Proven · ambiguous
readings · kinship links · review before delivery · citation · log and negatives · corrections · conflicts · stop conditions · privacy.

Before auditing a compiled tree, bracketing an unknown date, testing a family story, interviewing, or a surname study:
`methodology-special-cases.md`.

## Genealogical Proof Standard (GPS), applied

1. **Reasonably exhaustive search**: every source likely to hold the answer for that place and period (index *and* scans;
   parish *and* civil copies; neighbouring parishes), with negatives logged. Reading a short parish range in full (all
   deaths over a few decades) gives real negatives, unexpected relatives and exact dates. Climb in this order:
   - **Marriages first.** Narrative marriage acts (Duchy of Warsaw/Congress Poland from 1808) give ages, birthplaces, both
     sets of parents and witnesses, so they jump a generation. Then fill in siblings from baptisms: a pass over all
     children of the couple shows a first marriage, the naming pattern and moves.
   - **Use the person's later documents as anchors.** "Born in X, parish Y" in a marriage act beats an assumed birth
     parish. Witnesses and godparents who share the bride's or groom's surname point to siblings and in-laws.
   - **No Catholic marriage where expected?** Check the other confessions that served the place (Lutheran, Orthodox, Greek
     Catholic, Jewish), including parishes in neighbouring towns. A Lutheran parish often served a whole county; its books
     may be in a state archive or AGAD and missing from the indexes.
2. **Complete, accurate citations**: enough for anyone to find the same page again.
3. **Analysis and correlation**: classify each piece of evidence and compare them.
4. **Resolution of conflicts**: explain why one version wins, don't ignore the other.
5. **Written conclusion**: short, reasoned statement of what is proven and why.

## Classifying evidence

- **Source**: original (the parish book or its contemporary duplicate) vs. derivative (index, transcription, later
  certificate, online tree).
- **Information**: primary (informant witnessed the event) vs. secondary (age at death reported by a grandchild).
- **Evidence**: direct (states the answer) vs. indirect (inferred, e.g. parents' names from a sibling's record).

An online tree (MyHeritage, Geni, Ancestry, WikiTree) is a lead, never a source: trace its claims to records.

## Is this the same person? (identity rules)

Require **name + at least two independent matching identifiers**: parents' given names plus mother's maiden name ·
village/house number consistent over records · age within tolerance (marriage ±3 yrs; death ±10 yrs for adults) · spouse's
name · occupation/social status · recurring godparents/witnesses.

Red flags: two people of the same name in the parish (check deaths of infants: a later sibling often reused the name); a
"match" from a parish where the family never appears again; index-only evidence that the scan contradicts.

- Two candidates fit: keep both as leads, list what distinguishes them, look for the decisive record (marriage with
  parents, death with spouse).
- **"The act is proven" and "this is my ancestor" are two separate facts.** Label each one separately: a perfectly read act
  stays Almost certain as an identification until a marriage act or margin note ties it to the line.
- **Name and date alone are a Lead**, however well the act is read. "Almost certain" above needs the full identification test
  (parents, spouse, place) to match. Ask of every parent link: which document joins these two people (marriage act, margin
  note, a later act naming the parents)? The same day and month in another year is a conflict, not support. Re-reading
  the scan proves what the act says, never that it is about your person.
- **Extend nothing through a link below Probable**: no grandparents, siblings or chapter.
- **No circular support.** If a hit was used to find out which place or person is meant, that place or person can't then
  confirm the hit. Each identifier needs a source that doesn't depend on the others.
- **Write the identification test down**: do the names, ages, occupation, place, spouse, witnesses and godparents match?
  And is there a **second person of the same name** in that parish within the year window? Search for one before attaching
  a hit. A same-surname hit in the right region is a namesake until the parents or spouse match.
- **Namesakes inside the family** (uncle and nephew, grandfather and grandson): list such pairs and check each fact against
  both people. Family memory and earlier reports merge them.
- **Find the target's own act before attaching to a look-alike** "father" in another parish.
- **Do the age arithmetic before listing a candidate**: could this man have been the father in that year, could the mother
  still bear a child?
- **Conflict first.** Resolve any conflicting attribute (a wife's age that doesn't fit, a different spouse) before
  extending the line another generation.
- **New birth or death date read?** Compare it with graves and database hits logged earlier as unattached.

## Confidence labels — per FACT, not per person

- **Proven**: meets every condition under "When a fact is Proven" below.
- **Almost certain (Prawie pewne)**: several independent records point the same way, nothing contradicts them, but no
  record states it outright. Still not Proven; in prose "prawie pewne", never "z pewnością". Write down the reasons for
  and against it and the single record that would upgrade it (`assumptions` → `evidence`, `would_refute`).
- **Probable**: index or grave only; or one original record whose information is secondary (parents of an elderly person named by
  non-kin declarants in a death act; age at death); or a sound indirect (FAN-club) argument with no conflict.
- **Lead**: name/place fit only. Compiled online trees and published genealogies without sources stay here until one of
  their facts is checked against a record; check one cheap fact first, and if it holds, raise the rest to Probable with a note.
  They never replace a value read from a record: note the difference as a conflict. If only the compiled source ties an act
  to your person, the act may be Proven but the link is Probable.
- **User tree**: from the user's own tree, papers or stories; shown separately, never raised to Proven by repetition.
- **Disproven**: keep it, so nobody re-adds it.

### When a fact is Proven

This is the only definition; every other file points here. All of these must hold:

1. **The main session has opened the scan** (or the official copy, odpis) and read the field itself. An index row
   or a helper's report is not enough.
2. **The information is primary** (a father reporting his child's birth) **or corroborated** by an independent record.
3. **The identity is shown separately**: two identifiers and a same-name check.
4. **No record contradicts it**, or the conflict is explained in writing.
5. **Identity-critical fields** (mother's maiden name, parents, ages, birth date and place, spelled-out numbers,
   double dates) **have a second, blind reading that agrees** (protocol: `model-choice.md`), from another model family.

**Only one provider, one agent working alone, or the second provider saved for when it is really needed
(`model-choice.md`, step 4)?** Two readings by the same model family share mistakes, so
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

- A reading marked [?] or a completed fragment ("Ворон[…]" → "Woronie") is a hypothesis. Never use it as an identifier in
  an identity argument, never build on it, never put it in a title, headline, diagram or GEDCOM place.
- Keep the uncertainty in every downstream copy (findings, outputs, helper briefs). Give helpers the alternatives, not the
  favourite.
- Before publishing it or spending more than one search on it, test each alternative against what you already hold:
  relatives found elsewhere, witnesses' residences, the person's railway line or trade, the governorate, distances.
- Confirm a place in a second record before committing a helper to it.
- **Check every same-name place, not just the convenient one.** Pin a place by its parish, the neighbouring villages named
  in the acts and the act's own county. A gazetteer alone can be wrong.
- **Test a hypothesis by predicting** what the next record must say if it is true (ages, witnesses, godparents, a margin
  note), then read for exactly that.

## Before raising a kinship link or printing it

- List every act the argument uses (godparent, witness, declarant, shared house). Re-open each scan yourself and copy the
  original words into findings (`quote`): given name, age, trade and residence as written. A summary from an earlier
  session or a helper is not enough: one carried a wrong name, age and trade for five sessions.
- German given-name pairs are not interchangeable in a reading: Christian/Christoph (Krystian/Krzysztof), Gottlieb/Bogumił,
  Johann/Jan, Wilhelm/Wilhelmina. An equation is a hypothesis with its own label.
- When a new record introduces a look-alike (same given name and trade), re-open the earlier act and check the surname as
  written, the signature and the age before using either.
- Building a gallery of key records is a cheap re-verification: do it before a book goes out.
- **Show a relationship as a table**, one row per link: claim · record and its words · label. The whole chain gets the
  label of its weakest link. Say what the newest document proves by itself, usually only the parents.

## Review before delivery

Before new facts go into the tree, a book or to a relative, a fresh helper that did not do the research checks
each claim against its record. No helpers? Do it yourself in a separate pass that starts from the records, not your notes:
- Does the record say it, and in words this firm? Does it name this person, or only someone of that name?
- Is the label no higher than the link? Does a new value overwrite a better-sourced one?
- Do the report's statements about the work hold (who opened which scan)? Write "all" only if the list of scans shows it.

## Citation format

Short and complete, original-language names of institutions:

> Parafia rzymskokatolicka w Licheniu, Akta stanu cywilnego, urodzenia 1851, akt 30 (Franciszek
> Białecki); Archiwum Państwowe w Koninie, zesp. <no.>, sygn. <no.>, skan <n>;
> https://www.szukajwarchiwach.gov.pl/… (accessed 2026-12-03). Indexed in Geneteka (wielkopolskie).

For FamilySearch images: collection or catalogue title, film/DGS number, image number, URL.

## Research log and negatives

Log fields: `findings-schema.md` → `log`; also note the conclusion and next step. Scan-by-scan negatives:
`year · unit · scans checked · entries seen under the letter · unread/illegible rows`.

**Say which kind of zero it is** (`log` → `negative`):
- `full`: the whole range was searched in a source that covers it (the index covers those years, or every scan was read).
  Only this is a negative.
- `partial`: only part was seen (one index file, letters A–K, 3 of 5 years). Write down the coverage reached.
- `non_informative`: the source can't answer the question (parish or years not indexed, book not online, the portal
  searches only page text or is a catalogue rather than a name index). Test the coverage of a big index: search the
  parish without a surname, or with a common local one. Next to nothing means the parish isn't indexed.
- `retry`: timeout, HTTP 503/429. **Never a negative**: retry once with a longer timeout, then log "retry later" with the URL.
- Blocked (geo-block, bot check) is not a zero at all: no retry; it goes to `todo` with `needs` (`search-recipes.md` →
  Automation modes).

**Check the log before every search and every brief.** List the surname, place and years already done in the brief as
"already searched, don't repeat".

**A negative is per site and per index.** Write "not on metryki.genealodzy.pl", never "not online", until every host listed
in sources-*.md for that parish and year has been checked (szukajwarchiwach, metryki, regional digital libraries,
FamilySearch). A Geneteka zero in a parish Geneteka doesn't index (e.g. Biała Podlaska) is logged as "not indexed".

## Corrections

When a conclusion is overturned, correct findings.json, regenerate every output, update helper briefs and drafted letters,
tell the user, and keep the withdrawn version as Disproven in findings.json and the change log only. A wrong parent link
takes its whole branch with it: remove those people from the delivered tree, re-examine siblings attached through it,
search prose, captions and letter drafts for the old names, and ask of every other direct-line link which document joins the
two. Family books and pages show the corrected version, not the story of the mistake.

## Conflicts — common patterns

- Different ages → collect **every** stated age and the birth year each implies. With two or three records, prefer the one
  closest to the event; with many, take the cluster and flag outliers. Always ranges, not points; never average.
- **Never rule a person in or out on one age.** Use two ages from different dates. When a hypothesis hinges on one number,
  have that number re-read first (`model-choice.md` → blind double reading) and say so in the brief.
- One woman, several given names → merge only with at least two identifiers besides the surname (maiden name, husband,
  child, residence, consistent age); record it under `assumptions`, keep the weakest instance Probable. Before splitting
  one woman into two over a maiden-name spelling, build a spelling table from all her acts and compare ages, parents and
  witnesses.
- A wife with a different given name in a later act → check for a **second marriage** (the husband is a widower in a later
  act) before calling it a scribe's error; also whether one name is her **mother's or mother-in-law's** (generation slip in
  compiled trees). Read the marriage act naming the bride's parents.
- Both given names can be real (Józefa / Konstancja-Józefa). Prefer the contemporaneous primary record as the main name;
  keep the other as an alias (GEDCOM `NAME … / TYPE aka`), never in brackets inside the given name.
- A direct statement ("born in Kolno") is not weakened by a pattern among other people with the surname: the pattern is a
  lead for the generation above.
- Kinship from co-residence, shared trade and godparents is indirect: Probable (at most Almost certain with several
  independent strands). Write down which record would settle it.
- Mother's maiden name varies, or a stepfather's surname appears → find her baptism or her parents' marriage.
- Different birth places → residence at the time vs. actual birth village; check neighbouring parishes.
- Index says X, scan says Y → scan wins; report the index error to the maintainer if the user wants.

## Stop conditions

**Give each open question a stop condition before you search**: which record would answer it, which sources could hold it,
and what happens when they are exhausted (archive letter, FamilySearch-centre visit, or "unanswerable online"). First check
that the record type survives and is online for those years (catalogue, fonds description, the portal's year list). If it
isn't, the next step is a letter or a visit, not more searching.

## Privacy and ethics

- Living people (born within ~100 years, no known death): only what the user gives; don't search for current addresses or
  personal data. Family-facing outputs show name, birth year and relationship only (spouses of living people: name only);
  public outputs omit them. Helpers that stumble on a modern record note "modern hit, not pursued". Builders enforce this
  from the `living` flag.
- Sensitive findings (illegitimacy, adoption, foundlings, unexpected parentage): report factually and gently; they are
  common in 19th-century records.
- Respect site terms: volunteer indexes are not bulk APIs; credit the indexing society.
