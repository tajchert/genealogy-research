# Handling the user's photos, AI tools, rights and credits

Contents: 1. Intake of a user's photo · 2. Scanning and files · 3. AI restoration, colourisation, face matching ·
4. Living people · 5. Reuse rights — checklist · 6. Credit line · 7. Requesting a photo from an archive

## 1. Intake of a user's photo

Ask once, in one short round (then proceed with what you have):
1. **Front and back scans** of every print — the back often carries the date, the studio, a name. Mounts and
   album pages too. Say "don't flip it only to find nothing: scan the blank back as well".
2. **Provenance**: who gave it, when, from whose album/box/attic, who else has copies, anything the giver said.
3. **What they already know**: names, place, occasion, year — each with *who told them*.
4. Where the original is and who may decide on publication.

Write what is visible first (`description_visible`), then the user's identification **with its basis**
(`id_basis`: caption on photo, inscription on back, family tradition from X, comparison with dated photo Y).
Keep the user's wording in quotes; add your reading separately.
For an example supplied from the internet, record the source if known and carry any unknown provenance
into the caption. Use a family-collection credit only when the collection is identified.

## 2. Scanning and files

- Keep original files, including archive downloads, untouched. Save rotated, cropped or enhanced
  versions as derivatives and record the source file and transformation.
- Archival scan: 600 dpi for prints up to ~13×18 cm (1200 for small CDVs), TIFF or high-quality JPEG, colour
  mode even for black-and-white (shows foxing and tint), no sharpening. Include a ruler or the card edge for scale.
- Name files so front/back pair up: `<id>_front.jpg`, `<id>_back.jpg`. Then run `scripts/photo_catalog.py` to
  build the manifest (size, EXIF *scan* date, hash, pairs, columns for date/place/people/rights).
- The EXIF date of a scan is the scan date. Do not copy it into the photo's date.
- HEIC from phones: convert a copy; keep the original.

## 3. AI restoration, colourisation, face matching

- Restoration, upscaling and colourisation **invent detail**: eyes, smiles, uniform insignia, even inscriptions.
  Fine for a book's illustration — label "digitally restored/colourised" in the caption — **never** as evidence.
  Identify, read and date from the untouched scan.
- Face recognition, "who is this?" tools and look-alike comparison are not evidence. At most they give a `lead`
  that a document must confirm. Do not run them on people who may be living and never upload photos of living people
  to third-party services without the owner's consent.
- OCR of handwriting on the back: treat as a draft reading; mark uncertain letters [?].

## 4. Living people

Possibly living = born within ~100 years with no known death (see the main skill). Don't search for photos of
them, don't publish them, and in family outputs reduce them to name, birth year and relationship. A school/army
group photo from 1960 may show living people: describe, don't identify, in public outputs. For private family albums
the user may decide differently — say so and let them.

## 5. Reuse rights — checklist (before a photo enters a book, tree page or public site)

1. **Who is the author and when did they die?** Anonymous: first publication year. Unknown: say so.
2. **Public domain?** In the EU/Poland the term is generally the author's life + 70 years (anonymous works: 70
   years from first lawful publication); in the US, works published before 1931 (as of 2026) are public domain;
   Germany/Austria similar to the EU. Publication country and date matter; some portraits were "simple photographs"
   with shorter terms in old laws. This is a summary, not legal advice — check the national rule:
   https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Poland ·
   https://commons.wikimedia.org/wiki/Commons:Copyright_rules_by_territory/Germany ·
   https://www.copyright.gov/help/faq/faq-duration.html · EU term directive https://eur-lex.europa.eu/eli/dir/2006/116/oj .
3. **A faithful digital copy of a public-domain work gets no new copyright** under EU rules
   (https://eur-lex.europa.eu/eli/dir/2019/790/oj, art. 14), but the *holding institution's terms* of use,
   fees for high-resolution files and "no commercial use" rules can still bind you contractually. Read them:
   Polona https://polona.pl/info/regulamin · the NAC/state-archive site's regulamin on the item page.
4. **Read the item's rights field**: Europeana `rights` (Public Domain Mark https://creativecommons.org/publicdomain/mark/1.0/,
   CC licences, "In copyright" https://rightsstatements.org/page/InC/1.0/, "No copyright – other known legal
   restrictions"…; overview https://www.europeana.eu/en/rights); Commons shows the licence on each file page
   (https://commons.wikimedia.org/wiki/Commons:Licensing); archives show it on the record.
5. **Photos taken by a relative** are theirs (and their heirs'): ask permission, note it in `rights`.
6. **Family photographs by a studio**: the studio's rights (if any) have usually expired for pre-1950; the *print*
   belongs to the family. Still note the studio.
7. **Personality/privacy**: portraits of identifiable persons in public output — deceased only, see §4.
8. When in doubt: use the link instead of the file; use a thumbnail-sized image with a credit; or ask the holder.

## 6. Credit line

Always keep it with the image, even for public domain: `Photographer/studio (if known), "title/description",
<archive / collection / owner>, signature or URL, date accessed, licence`. Illustrative examples (invented
signature and owner):

- `Studio J. Mieczkowski, Warszawa, portrait c. 1905. Private collection of <name>, scanned 2026; no known restrictions.`
- `Brama miasta Siedlce 1912–1914. Source: polska-org.pl via Wikimedia Commons (Public domain), accessed Dec 2026.`
- `NAC, sygn. 1-N-1234. © NAC; reproduced under the NAC's regulamin, accessed 2026-12-07.`

Put the credit into `source.citation` in `findings.json` and into the manifest `rights` column.

## 7. Requesting a photo from an archive

If a photo exists only as a catalogue entry, ask the archive for a copy ("kwerenda"/"reproduction order"): name the
signature, ask for the reuse terms and fee in advance, say whether it is for private research, a family book or
publication. Log it in `todo` (`where` = archive, `needs` = "reproduction order", `status` = open). For personal
files or ID photos in IPN/CAW/Arolsen, descendants can usually ask; others may not (see the main skill's `record_access.py`).
