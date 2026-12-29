# findings.json — the single source of truth

Create it at the first new fact; update it after every result (including negatives); regenerate every output from it.
Validate with `findings_to_gedcom.py findings.json --check`.

`meta.automation`: the user's choice (`strict` | `explicit` | `ignore`), asked once and used by all skills
(`search-recipes.md` → Automation modes).

```json
{
  "meta": {
    "root": "@I3@", "focus": "Hofman male line", "user_tree": "tree.ged",
    "privacy": "family", "language": ["en", "pl"], "automation": "explicit",
    "sessions": [{"date": "2026-12-03", "summary": "Józef's baptism found; Bielsk reading withdrawn"}],
    "artifacts": {"tree_page": "https://claude.ai/artifact/…"}
  },
  "people": [
    {"id": "P_JOZEF", "existing_gedcom_id": "@I12@",
     "given": "Józef Antoni", "surname": "Hofman",
     "alt_names": ["Іосифъ Антоній Гофманъ"], "sex": "M",
     "living": false, "line": "hofman",
     "events": [
       {"type": "BIRT", "date": "1877-05-14", "place": "Wola, Biała county, Siedlce gov.",
        "confidence": "proven", "sources": [{"id": "S1", "page": "act 57, scan 15"}],
        "note": "2 May old style"},
       {"type": "OCCU", "value": "locksmith, Vistula Railways", "date": "1910", "confidence": "proven", "sources": ["S2"]}
     ],
     "notes": ["Called a cooper (бочаръ[?]) in 1912 and 1914 — reading uncertain"]}
  ],
  "families": [
    {"id": "F_ADAM_ANNA", "existing_gedcom_id": null, "husband": "P_ADAM", "wife": "P_ANNA",
     "children": ["P_PAWEL", "P_JOZEF"], "confidence": "proven",
     "events": [{"type": "MARR", "date": "BET 1860 AND 1865", "confidence": "lead", "note": "not in Biała 1857–67"}]}
  ],
  "sources": [
    {"id": "S1", "title": "Biała RC parish, civil-religious acts 1877",
     "repository": "Archiwum Państwowe w Lublinie", "citation": "35/<fonds>/0/2.4/<unit>",
     "url": "https://www.szukajwarchiwach.gov.pl/jednostka/-/jednostka/<id>"}
  ],
  "records": [
    {"id": "R1", "source": "S1", "type": "BIRT", "date": "1877-05-20", "place": "Biała",
     "act": "57", "scan": "15", "url": "…", "read_by": "main; blind: opus-low",
     "people": [
       {"person": "P_JOZEF", "role": "child"}, {"person": "P_ADAM", "role": "father", "age": 42},
       {"person": "P_ANNA", "role": "mother", "age": 30},
       {"name": "Jan Kowalczyk", "role": "witness", "age": 38, "note": "farmer of Biała"},
       {"name": "Maria Nowak", "role": "godparent"}
     ],
     "transcription": "Состоялось въ городѣ Бѣлой …", "summary": "Baptism of Józef Antoni …"}
  ],
  "log": [
    {"date": "2026-12-03", "person": "P_ADAM", "question": "marriage to Anna Wróbel",
     "source": "Biała RC marriages", "params": "1857–1867, every act read",
     "result": "none", "negative": "full", "coverage_checked": true, "by": "helper A", "next": "Anna's home parish"}
  ],
  "todo": [
    {"rank": 1, "question": "Jan's birthplace (direct line)", "where": "FamilySearch DGS 00xxxxxxx img 44",
     "site": "familysearch", "needs": "login", "direct_line": true, "status": "open"}
  ],
  "assumptions": [
    {"text": "Anna (1865, 1877) = Helena (1906)", "evidence": "same maiden name Wróbel, husband Adam",
     "confidence": "probable", "would_refute": "a second wife of Adam"}
  ],
  "hypotheses": [
    {"text": "Adam is Krzysztof's son by a first marriage OR his younger brother", "status": "open",
     "settle_with": "Adam's marriage act naming his parents"}
  ]
}
```

Rules:
- `confidence` (on events, families, assumptions): `proven` | `almost_certain` | `probable` | `lead` | `user_tree` | `disproven`.
- A source reference is an id (`"S1"`) or `{"id": "S1", "page": "act 57, scan 15"}`, on events and records alike.
- `quote` (on records and on facts used in a kinship argument): the original words of the act.
- `read_by` (on records): free text listing every reading, e.g. `"main; blind: opus-low, neon-high; judge: main"`
  (`model-choice.md` → blind double reading); add `same-family` when both readers came from one model family, `single-agent` when one agent read twice.
  Check it before ordering another re-read.
- `negative` (on log rows with no hit): `full` | `partial` | `non_informative` | `retry` — only `full` is a
  negative; timeouts and 503/429 are `retry`; geo-blocks and bot checks go to `todo` with `needs`
  (`methodology.md` → research log and negatives).
- `was` (optional, on events): the value in the user's tree before correction (for the change log);
  `reason` (optional): why it changed ("trzynastego read as trzydziestego").
- `item` (optional): the commission item this fact answers (e.g. "A7").
- `replaces: true` (OCCU/RESI/EVEN): correct the first such fact instead of adding another.
- Apply to the user's own tree with `gedcom_patch.py tree.ged --apply findings.json` (corrects in place, keeps
  old values as notes, writes a change list); `findings_to_gedcom.py` makes a findings-only GEDCOM.
- Event types: BIRT, CHR, DEAT, BURI, MARR, DIV, RESI, OCCU, EMIG, IMMI, CENS, NATU, MILI, EVEN (with `label`).
- Dates: ISO (`1877-09-09`, `1877-09`, `1877`) or GEDCOM phrases (`ABT 1835`, `BEF 1906`, `BET 1860 AND 1865`).
- `existing_gedcom_id` links a person/family to the user's tree; helpers must fill it for people already there.
- `living: true` → outputs show name, birth year and relationship only.
- Record participant roles: child, father, mother, groom, bride, deceased, spouse, godparent, witness,
  declarant, informant, priest, other. Participants with a `person` id become GEDCOM ASSO links.
- Withdrawn conclusions stay, with `confidence: "disproven"` and a note why.
