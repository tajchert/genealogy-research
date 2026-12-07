# OCR reality and name forms

Contents: 1. What OCR does to names · 2. Polish declension and gender forms · 3. Spelling by era · 4. Cyrillic
(pre-1918 Russian) · 5. German, French, English forms · 6. Search strategy when the name won't hit ·
7. What to do with `name_forms.py`

## 1. What OCR does to names

Digitised newspapers are searchable only through machine-read text of uneven quality. Expect, roughly in
order of how often it bites:

- **Diacritics dropped or garbled**: ł → l / t / i, ś ć ń ź ż → s c n z, ą ę → a e, ó → o / 6. Search the
  plain-ASCII form as well as the correct one.
- **Letter-pair confusions in Antiqua type**: rn ↔ m, li ↔ h, cl ↔ d, i ↔ l ↔ 1, u ↔ n, e ↔ c, w ↔ iv/vv, rz → ız.
  "Kowalski" often becomes "Kowaiski", "Kowalskl" or "Kowalsld".
- **Fraktur (German papers to 1941)**: long s (ſ) read as f (Kowalſki → Kowalfki), n ↔ u, e ↔ c, B ↔ V, R ↔ K,
  h ↔ b, I ↔ J. Names are the worst-read words in a Fraktur column.
- **Hyphenation and columns**: a name split across a line break ("Kowal-/ski") is two tokens; two-column
  jumps scramble context. Use wildcard stems and short phrases.
- **Small print**: notices (nekrologi, klepsydry) are set in 6-7 pt type that OCR reads badly. Zero hits
  never means no notice.
- **Pre-reform Russian type**: ѣ ъ і confusions; see §4.

Therefore: query *variants*, query *context words* (place, occupation, "zmarł", "pogrzeb"), and **read the page
image** rather than trust the OCR snippet. The snippet is what the machine read; the scan is the source.

## 2. Polish declension and gender forms

Newspapers print surnames in running sentences, so the nominative is the least frequent form.

| Surname | Forms to try |
|---|---|
| Kowalski (adjectival -ski/-cki/-dzki) | Kowalskiego (gen/acc), Kowalskiemu, Kowalskim; fem. Kowalska, Kowalskiej, Kowalską; plural Kowalscy, Kowalskich |
| Nowak (consonant stem) | Nowaka, Nowakowi, Nowakiem, Nowaku; wife Nowakowa (Nowakowej, Nowakową), daughter Nowakówna; plural Nowakowie, Nowaków |
| Wróbel (vowel drop) | Wróbla, Wróblowi, Wróblem; Wróblowa, Wróblówna, Wróblowie |
| Zawada (-a) | Zawady, Zawadzie (dative/locative, consonant changes), Zawadę, Zawadą |

Notices phrase relationships with oblique forms: "żona śp. Józefa Nowaka", "córka ś. p. Kowalskiego",
"ks. Kowalski", "pp. Kowalscy", "rodzina Wróblów" (plural genitive). Search the stem with a wildcard where
possible (`Kowalsk*`, `Nowak*`), then check by eye. Wildcards often need 3-4 letters before `*`.

**Married women and daughters** appear under the husband's form: "Maria z Kowalskich Nowakowa" (née Kowalska,
Mrs Nowak). The pattern "<given> z <maiden-genitive-plural> <married>" is the standard funeral-notice style:
search "z Kowalskich" for the maiden name.

**Given names**: Jan → Jana/Janowi/Janem; Marja/Marya for Maria; diminutives (Józio, Staś, Mania). Titles
before names: śp. / ś.p. (świętej pamięci), ks., dr, inż., mgr, pp., Wielmożny.

## 3. Spelling by era

- **Before 1936 Polish orthography**: j for i after vowels (Marja, Julja, "Kurjer"), y for i in some
  names, and in the 19th century -sky endings (Kowalsky). Search both -ia and -ja, -ski and -sky.
- **Papers printed in German in Silesia/Posen/Pomerania** respell Polish: sz → sch, cz → tsch, w → w/v,
  ł → l, ż → sch/s, ó → o, -ski → -ski/-sky, -wicz → -witz. Kowalski → Kowalsky; Wojciechowski → Wojciechowsky.
- **Habsburg press** (ANNO) uses Polish spelling in Polish titles and German phonetic in German titles.
- **French press**: ou for ó/u, ch for sz/cz (Chevalski, Kowalsky), accents dropped, w → v; Polish given names
  translated (Jean for Jan).
- **American press**: Anglicised surnames (Kowalski → Kowalsky/Kovalski, Wojciechowski → Wojciechowski, Walczak → Walchak),
  given names translated (John, Joseph, Mary, Catherine).

## 4. Cyrillic (pre-1918 Russian)

Papers from the Russian partition printed in Russian use pre-reform spelling (to 1918): final hard sign (ъ) after
consonants (Новакъ, Янъ), "ѣ" (yat) in many roots, "і" for и before vowels, "-скій" for -ski. Polish names
in Russian text: Ковальскій / Ковальский, Новакъ, Войцеховскій. Useful rules:

- Search both -скій and -ский, with and without the hard sign.
- ł → л, ó → у / о, rz → ж, sz → ш, cz → ч, ch → х, w → в, ż → ж; soft consonants take ь (ś → сь).
- Given names: Jan → Янъ / Іоаннъ, Józef → Іосифъ, Wojciech → Войцехъ / Адальбертъ, Michał → Михаилъ,
  Piotr → Петръ, Paweł → Павелъ (`name_forms.py` has a table).
- A Russian-language OCR engine gets Latin letters wrong and vice versa: Polish names inside a Russian page
  are sometimes written in Latin letters: search Latin too.
- Cyrillic forms matter for Russian-language pages only; they don't help in Polish-language papers.

## 5. German, French, English forms

`name_forms.py --lang de,fr,en` gives the common respellings. Treat them as hypotheses: a "Wojtek"
in a German page may be a different family. Confirm with a second identifier (place, occupation, relatives).

## 6. When the name won't hit

1. Search the **wildcard stem** and a surname + place combination.
2. Search by **place + event**: "pogrzeb Siedlce 1927", "sprzedaż majątku Wola", "wypadek w kopalni".
3. Search the **relatives' names** (wife, brother-in-law, firm) in case the target was misread.
4. Search **occupation + place** ("organista w Kosowie", "kowal z Woli") to find the papers' regular
   reporting, then browse the right issue manually.
5. Use **dates**: a death date from a parish record gives a window of 2-10 days for the notice and the
   funeral report; browse the issues by date instead of searching.
6. Browse the **index volumes or annual indexes** of the paper where they exist (Kurier Warszawski, IKC
   have annual or monthly tables of contents).
7. Try another **host of the same paper**: the same title may be OCR'd differently on Polona and a regional DL.
8. If still nothing: record the negative with the variants tried, the date range and the portal's own coverage
   statement, and mark "OCR limit, not absence".

## 7. Using `scripts/name_forms.py`

```
python3 "$S/scripts/name_forms.py" "Jan Kowalski" --lang pl,de,ru --ocr
python3 "$S/scripts/name_forms.py" "Maria Nowak" --maiden "Maria Kowalska" --lang pl
```
It prints declined forms, wildcard stems, pre-1936 spellings, German/French/English/Russian respellings,
OCR misreads and paste-ready OR-queries. Declension is rule-based and approximate; irregular names need a
human check.
