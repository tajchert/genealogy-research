#!/usr/bin/env python3
"""Name forms for searching OCR'd historical newspapers.

Newspaper text is running prose, so a surname appears declined ("Kowalskiego",
"Kowalskim", "Kowalscy"), in pre-1936 spelling, in foreign transliteration
("Kowalsky", "Ковальскій") and with OCR damage ("Kowalskl", "Kowaiski").
This script prints the forms to try, plus wildcard stems and an OR-query you can paste
into a search box. It generates candidates only; it cannot know which occur in a paper.

Examples:
  name_forms.py "Jan Kowalski"
  name_forms.py "Anna Nowak" --lang pl,de,ru --ocr
  name_forms.py "Wróbel" --lang pl,en --maiden "Anna Wróbel" --json

Polish declension is rule-based and approximate (vowel-dropping stems such as
Wróbel/Wróbla, Kopiec/Kopca are covered; irregular names are not): review the output.
Standard library only.
"""
import argparse
import json
import re
import sys

ADJ = ("ski", "cki", "dzki")  # adjectival surnames: Kowalski, Zielicki, Brzozowski...

# dative/locative consonant alternations before -e / -ie for nouns in -a
SOFT_A = [("cha", "sze"), ("ska", "sce"), ("ka", "ce"), ("ga", "dze"), ("ta", "cie"), ("da", "dzie"),
          ("ra", "rze"), ("ła", "le"), ("ba", "bie"), ("pa", "pie"), ("ma", "mie"), ("wa", "wie"),
          ("na", "nie"), ("sa", "sie"), ("za", "zie"), ("fa", "fie")]

GIVEN = {  # Polish -> (Latin, German, Russian pre-1918, French/English)
    "jan": ("Joannes", "Johann", "Янъ/Іоаннъ", "Jean/John"),
    "józef": ("Josephus", "Josef/Joseph", "Іосифъ", "Joseph"),
    "wojciech": ("Adalbertus", "Adalbert", "Войцехъ/Адальбертъ", "Adalbert/Albert"),
    "stanisław": ("Stanislaus", "Stanislaus", "Станиславъ", "Stanislas"),
    "franciszek": ("Franciscus", "Franz", "Францискъ/Францишекъ", "François/Frank"),
    "antoni": ("Antonius", "Anton", "Антонъ/Антоній", "Antoine/Anthony"),
    "andrzej": ("Andreas", "Andreas", "Андрей", "André/Andrew"),
    "michał": ("Michael", "Michael", "Михаилъ", "Michel/Michael"),
    "piotr": ("Petrus", "Peter", "Петръ", "Pierre/Peter"),
    "paweł": ("Paulus", "Paul", "Павелъ", "Paul"),
    "marcin": ("Martinus", "Martin", "Мартинъ", "Martin"),
    "jakub": ("Jacobus", "Jakob", "Яковъ/Якубъ", "Jacques/James"),
    "kazimierz": ("Casimirus", "Kasimir", "Казимиръ", "Casimir"),
    "władysław": ("Ladislaus", "Ladislaus", "Владиславъ", "Ladislas/Walter"),
    "wincenty": ("Vincentius", "Vinzenz", "Викентій", "Vincent"),
    "mikołaj": ("Nicolaus", "Nikolaus", "Николай", "Nicolas/Nicholas"),
    "tomasz": ("Thomas", "Thomas", "Томашъ/Фома", "Thomas"),
    "stefan": ("Stephanus", "Stephan", "Стефанъ", "Étienne/Stephen"),
    "ignacy": ("Ignatius", "Ignaz", "Игнатій", "Ignace"),
    "feliks": ("Felix", "Felix", "Феликсъ", "Félix"),
    "walenty": ("Valentinus", "Valentin", "Валентій", "Valentin"),
    "anna": ("Anna", "Anna", "Анна", "Anne/Ann"),
    "maria": ("Maria", "Maria", "Марія", "Marie/Mary"),
    "marianna": ("Marianna", "Marianne", "Марианна", "Marianne"),
    "katarzyna": ("Catharina", "Katharina", "Екатерина", "Catherine"),
    "małgorzata": ("Margaretha", "Margarethe", "Маргарита", "Marguerite/Margaret"),
    "jadwiga": ("Hedvigis", "Hedwig", "Ядвига", "Hedwige"),
    "zofia": ("Sophia", "Sophie", "Софія", "Sophie"),
    "helena": ("Helena", "Helene", "Елена", "Hélène/Helen"),
    "elżbieta": ("Elisabetha", "Elisabeth", "Елисавета", "Élisabeth"),
    "agnieszka": ("Agnes", "Agnes", "Агнесса", "Agnès"),
    "barbara": ("Barbara", "Barbara", "Варвара", "Barbe/Barbara"),
    "teresa": ("Theresia", "Theresia", "Терезія", "Thérèse"),
    "franciszka": ("Francisca", "Franziska", "Францишка", "Françoise"),
    "stanisława": ("Stanislava", "Stanislawa", "Станислава", "Stanislawa"),
}

# Polish letters -> Cyrillic (pre-1918 Russian-language press style, simplified)
CYR = [("szcz", "щ"), ("dzi", "дзи"), ("dź", "дзь"), ("dż", "дж"), ("dz", "дз"), ("sz", "ш"), ("cz", "ч"),
       ("ch", "х"), ("rz", "ж"), ("ci", "ци"), ("si", "си"), ("zi", "зи"), ("ni", "ни"),
       ("ć", "ць"), ("ś", "сь"), ("ź", "зь"), ("ń", "нь"), ("ż", "ж"), ("ł", "л"), ("ó", "у"),
       ("ę", "е"), ("ą", "у"), ("a", "а"), ("b", "б"), ("c", "ц"), ("d", "д"), ("e", "е"), ("f", "ф"),
       ("g", "г"), ("h", "г"), ("i", "и"), ("j", "й"), ("k", "к"), ("l", "ль"), ("m", "м"), ("n", "н"),
       ("o", "о"), ("p", "п"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("v", "в"), ("w", "в"),
       ("y", "ы"), ("z", "з"), ("x", "кс"), ("q", "к")]

# single-step OCR confusions (Antiqua + Fraktur + diacritic loss); (original, misread)
OCR = [("ł", "l"), ("ł", "t"), ("ł", "i"), ("ś", "s"), ("ć", "c"), ("ń", "n"), ("ż", "z"), ("ź", "z"),
       ("ą", "a"), ("ę", "e"), ("ó", "o"), ("ó", "6"), ("rz", "ız"), ("rz", "rr"), ("w", "iv"), ("w", "vv"),
       ("m", "rn"), ("h", "li"), ("d", "cl"), ("u", "n"), ("n", "u"), ("e", "c"), ("c", "e"), ("i", "l"),
       ("l", "i"), ("l", "1"), ("i", "j"), ("ski", "skl"), ("ski", "sld"), ("ki", "kl"), ("s", "f"),
       ("f", "s"), ("ch", "cb"), ("b", "h"), ("h", "b"), ("ń", "ri"), ("y", "v"), ("o", "e"), ("a", "o")]


def noun_base(w):
    """Stem used for -owa/-ówna/-owie forms: vowel-dropping stems (Wróbel -> Wróbl, Kopiec -> Kopc)."""
    lw = w.lower()
    if lw.endswith("a"):
        return w[:-1]
    m = re.match(r"^(.*[^aeiouyąęó])e([lcknrz])$", lw)
    if m and lw.endswith(("el", "ec", "ek", "eń")):
        return w[:len(m.group(1))] + w[len(m.group(1)) + 1:]
    return w


def decline_noun(w):
    """Forms of a Polish noun-type name (Nowak, Jan, Wróbel, Zawada, Maria). Approximate."""
    lw = w.lower()
    forms = [w]
    cap = lambda s: s[0].upper() + s[1:]  # noqa: E731
    if lw.endswith(("ia", "ja")):  # Maria, Julia
        stem = w[:-1]
        forms += [stem + "i", stem + "ę", stem + "ą"]
    elif lw.endswith("a"):
        stem = w[:-1]
        dat = None
        for suf, rep in SOFT_A:
            if lw.endswith(suf):
                dat = w[:-len(suf)] + rep
                break
        gen = stem + ("i" if lw.endswith(("k", "g")) or lw.endswith(("ka", "ga")) else "y")
        forms += [gen, dat or stem + "ie", stem + "ę", stem + "ą"]
    else:
        stem = w
        # vowel-dropping stems: Wróbel -> Wróbla, Kopiec -> Kopca, Marek -> Marka
        m = re.match(r"^(.*[^aeiouyąęó])(e)([lcknrz])$", lw)
        alt = None
        if m and lw.endswith(("el", "ec", "ek", "eń")):
            alt = w[:len(m.group(1))] + w[len(m.group(1)) + 1:]
            if lw.endswith("ec"):
                alt = alt[:-1] + "c"
        base = alt or stem
        soft = lw.endswith(("ń", "ć", "ś", "ź", "cz", "sz", "rz", "ż", "dż", "j", "l"))
        forms += [base + "a", base + ("owi" if not soft else "owi"), base + ("em" if not lw.endswith(("k", "g")) else "iem"),
                  base + ("u" if not lw.endswith(("k", "g")) else "u")]
        if alt is None and lw.endswith(("k", "g")):
            forms.append(base + "iem")
        forms.append(base + "ie") if not lw.endswith(("k", "g", "ch", "r")) and not alt else None
    return [cap(f) if f else f for f in dict.fromkeys(forms)]


def surname_forms(s):
    """Return dict of labelled Polish forms for a surname."""
    if re.search(r"[\u0370-\u052f]", s):  # Greek or Cyrillic input: Polish endings would mix alphabets
        return {"male": [s]}
    ls = s.lower()
    out = {}
    for suf in ADJ:
        if ls.endswith(suf):
            stem = s[:-len(suf)]
            base = stem + suf[:-1]  # Kowalsk
            plural_stem = stem + {"ski": "sc", "cki": "c", "dzki": "dzc"}[suf]
            out["male"] = [s, base + "iego", base + "iemu", base + "im"]
            out["female"] = [base + "a", base + "iej", base + "ą"]
            out["plural/family"] = [plural_stem + "y", base + "ich", base + "im", base + "imi", base + "ie"]
            out["wildcard"] = [base + "*"]
            return out
    nouns = decline_noun(s)
    out["male"] = nouns
    if ls.endswith("a"):
        out["female"] = [s]
        out["plural/family"] = [s[:-1] + "owie", s[:-1] + "ów", s[:-1] + "ach"]
    else:
        b = noun_base(s)
        wife = b + "owa"
        daughter = b + "ówna"
        out["female"] = [wife, wife[:-1] + "ej", wife[:-1] + "ą", daughter, daughter[:-1] + "y",
                         daughter[:-1] + "ie", daughter[:-1] + "ą"]
        out["plural/family"] = [b + "owie", b + "ów", b + "owym", b + "owych"]
    b = noun_base(s)
    out["wildcard"] = list(dict.fromkeys([b + "*", s + "*"]))
    return out


def old_spelling(s):
    """Pre-1936 Polish spelling and 19th-century variants."""
    v = {s}
    v.add(re.sub(r"ia\b", "ja", s))  # Maria -> Marja
    v.add(re.sub(r"ia\b", "ya", s))
    v.add(re.sub(r"i([aeou])", r"j\1", s))
    v.add(re.sub(r"ski\b", "sky", s))
    v.add(re.sub(r"ska\b", "ska", s))
    v.add(s.replace("ó", "u"))
    v.add(s.replace("ó", "o"))
    v.add(s.replace("w", "v"))
    return sorted(x for x in v if x != s)


def german(s):
    t = s
    for a, b in [("szcz", "schtsch"), ("sz", "sch"), ("cz", "tsch"), ("ł", "l"), ("ż", "sch"), ("ź", "s"),
                 ("ś", "s"), ("ć", "c"), ("ń", "n"), ("ą", "a"), ("ę", "e"), ("ó", "o"), ("w", "w")]:
        t = t.replace(a, b)
    out = {t, re.sub(r"ski\b", "sky", t), re.sub(r"ski\b", "ski", t), t.replace("w", "v"),
           re.sub(r"ski\b", "ski", s.replace("ł", "l")), s.replace("ł", "l").replace("w", "v")}
    out.discard(s)
    return sorted(out)


def english_french(s):
    base = s.replace("ł", "l").replace("ó", "o").replace("ą", "a").replace("ę", "e")
    for a, b in [("ś", "s"), ("ć", "c"), ("ń", "n"), ("ż", "z"), ("ź", "z")]:
        base = base.replace(a, b)
    out = {base, re.sub(r"ski\b", "sky", base), re.sub(r"cki\b", "tsky", base), base.replace("w", "v"),
           base.replace("cz", "tch").replace("sz", "ch"), base.replace("ó", "ou"),
           base.replace("sz", "sh").replace("cz", "ch"), re.sub(r"ski\b", "sky", base.replace("w", "v"))}
    out.discard(s)
    return sorted(out)


def russian(s):
    t = s.lower()
    res = ""
    i = 0
    while i < len(t):
        for k, v in CYR:
            if t.startswith(k, i):
                res += v
                i += len(k)
                break
        else:
            res += t[i]
            i += 1
    res = re.sub(r"ь$", "", res)
    outs = set()
    for ending, rep in [("ски$", "скій"), ("цки$", "цкій"), ("дзки$", "дзкій")]:
        if re.search(ending, res):
            outs.add(re.sub(ending, rep, res))
            outs.add(re.sub(ending, rep[:-2] + "ий", res))
    if not outs:
        outs.add(res + "ъ")  # pre-1918 hard sign after a final consonant
        outs.add(res)
    cap = lambda x: x[0].upper() + x[1:]  # noqa: E731
    return sorted(cap(x) for x in outs)


def ocr_variants(w, limit):
    """Single-substitution OCR misreads of w (original letters -> misreads, and diacritics dropped)."""
    seen = {w}
    out = []
    lw = w
    for a, b in OCR:
        start = 0
        while True:
            i = lw.lower().find(a, start)
            if i < 0:
                break
            cand = lw[:i] + b + lw[i + len(a):]
            if cand not in seen:
                seen.add(cand)
                out.append(cand)
            start = i + 1
    return out[:limit]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help='"Given Surname" or just "Surname"')
    ap.add_argument("--lang", default="pl", help="comma list of pl,de,ru,en,fr (default pl)")
    ap.add_argument("--maiden", help="maiden name as 'Given Surname' (adds its forms)")
    ap.add_argument("--ocr", action="store_true", help="add OCR misread variants of the surname")
    ap.add_argument("--ocr-limit", type=int, default=30)
    ap.add_argument("--json", action="store_true", help="machine-readable output (for newspaper_links.py)")
    a = ap.parse_args()

    langs = {x.strip().lower() for x in a.lang.split(",")}
    parts = a.name.split()
    sur, given = parts[-1], " ".join(parts[:-1])
    res = {"name": a.name, "surname_forms": surname_forms(sur), "queries": []}
    if given:
        g = given.split()[0]
        res["given_forms"] = decline_noun(g)
        k = g.lower()
        if k in GIVEN:
            lat, ger, rus, fre = GIVEN[k]
            res["given_equivalents"] = {"latin": lat, "german": ger, "russian": rus, "french_english": fre}
    allf = [x for k, v in res["surname_forms"].items() if k != "wildcard" for x in v]
    if "pl" in langs:
        res["old_spelling"] = old_spelling(sur) + ([f for g_ in old_spelling(given.split()[0]) for f in [g_]] if given else [])
    if "de" in langs:
        res["german"] = german(sur)
    if langs & {"en", "fr"}:
        res["english_french"] = english_french(sur)
    if "ru" in langs:
        res["russian_pre1918"] = russian(sur)
    if a.ocr:
        res["ocr_surname"] = ocr_variants(sur, a.ocr_limit)
        res["ocr_genitive"] = ocr_variants(res["surname_forms"]["male"][1], a.ocr_limit // 2) if len(res["surname_forms"]["male"]) > 1 else []
    if a.maiden:
        mp = a.maiden.split()
        res["maiden"] = {"surname_forms": surname_forms(mp[-1]), "given": mp[0] if len(mp) > 1 else ""}
    quoted = sorted(set(allf))
    res["queries"].append(" OR ".join(f'"{x}"' for x in quoted[:12]))
    if given:
        res["queries"].append(f'"{given} {sur}" OR "{sur} {given}"')
    res["queries"].append(" ".join(f'"{x}"' for x in res["surname_forms"].get("wildcard", [])))

    if a.json:
        json.dump(res, sys.stdout, ensure_ascii=False, indent=1)
        print()
        return
    print(f"# Name forms for: {a.name}\n")
    for k, v in res["surname_forms"].items():
        print(f"surname {k:14}: " + ", ".join(v))
    if "given_forms" in res:
        print(f"given name forms  : " + ", ".join(res["given_forms"]))
    if "given_equivalents" in res:
        print("given equivalents : " + "; ".join(f"{k}={v}" for k, v in res["given_equivalents"].items()))
    for key, label in [("old_spelling", "pre-1936 spelling"), ("german", "German spelling"),
                       ("english_french", "English/French"), ("russian_pre1918", "Russian pre-1918 (Cyrillic)"),
                       ("ocr_surname", "OCR misreads (nom.)"), ("ocr_genitive", "OCR misreads (gen.)")]:
        if res.get(key):
            print(f"{label:18}: " + ", ".join(res[key]))
    if "maiden" in res:
        print("\nmaiden surname forms:")
        for k, v in res["maiden"]["surname_forms"].items():
            print(f"  {k:14}: " + ", ".join(v))
    print("\n# Paste-ready queries")
    for q in res["queries"]:
        print("  " + q)
    print("\nNotes: declension is rule-based and approximate; try the wildcard stem first where the portal "
          "supports it; Cyrillic forms matter only for Russian-language press (check `references/ocr-and-names.md`).")


if __name__ == "__main__":
    main()
