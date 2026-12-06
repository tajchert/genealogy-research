#!/usr/bin/env python3
"""Turn a GEDCOM file into a prioritised genealogy research queue.

Parses GEDCOM 5.5 / 5.5.1 (stdlib only), numbers ancestors from a root person
(Ahnentafel-style generations), and lists gaps: missing parents, missing
birth/baptism, marriage, death, places, and facts without sources. For each
task it estimates a search year window and guesses the Geneteka region from
the place text.

Usage:
  python3 gedcom_research_queue.py tree.ged                 # root = first person
  python3 gedcom_research_queue.py tree.ged --root @I12@    # or a name: --root "Jan Bielecki"
  python3 gedcom_research_queue.py tree.ged --csv queue.csv --max 40
  python3 gedcom_research_queue.py tree.ged --all           # include non-ancestors
  python3 gedcom_research_queue.py tree.ged --dump @I12@ # one person's full record, notes cleaned
  python3 gedcom_research_queue.py tree.ged --root @I3@ --ancestors-json anc.json   # ancestors as JSON
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict, deque
from datetime import date

THIS_YEAR = date.today().year
LIVING_CUTOFF = 100  # born within this many years and no death -> treat as possibly living

REGION_HINTS = [
    # (regex on folded place text, geneteka code, label)
    (r"wielkopol|poznan|posen|kalisz|konin|gniezno|leszno|pila|ostrow wlkp", "15wp", "wielkopolskie"),
    (r"kujaw|bydgoszcz|bromberg|torun|thorn|wloclawek|inowroclaw|grudziadz|chelmno", "02kp", "kujawsko-pomorskie"),
    (r"pomorsk|gdansk|danzig|gdynia|slupsk|stolp|kartuzy|koscierzyna|wejherowo|starogard|tczew|pelplin|kaszub", "11pm", "pomorskie"),
    (r"zachodniopomor|szczecin|stettin|koszalin|kolobrzeg|stargard|pommern", "16zp", "zachodniopomorskie"),
    (r"warmin|mazur|olsztyn|allenstein|elblag|elbing|ostpreu|east prussia|elk|lyck", "14wm", "warmińsko-mazurskie"),
    (r"lubusk|zielona gora|grunberg|gorzow|landsberg", "04ls", "lubuskie"),
    (r"dolnoslas|wroclaw|breslau|legnica|walbrzych|jelenia gora|niederschles", "01ds", "dolnośląskie"),
    (r"opolsk|opole|oppeln|nysa|neisse|raciborz", "08op", "opolskie"),
    (r"slask|katowice|bytom|gliwice|cieszyn|bielsko|czestochowa|sosnowiec|bedzin|zaglebie|oberschles", "12sl", "śląskie"),
    (r"warszaw|warsaw", "71wa", "Warszawa"),
    (r"biala podl|biala county|biala, siedlce|bialski|radzyn|lukow|wlodawa|parczew|miedzyrzec|janow podl|konstantynow", "03lb", "lubelskie"),
    (r"siedlce|sokolow podl|wegrow|garwolin|losice|minsk maz|wegrow", "07mz", "mazowieckie"),
    (r"mazowie|plock|siedlce|radom|ostroleka|ciechanow|pultusk|mlawa|sochaczew|grojec|garwolin", "07mz", "mazowieckie"),
    (r"lodz|lodzk|piotrkow|sieradz|leczyca|kutno|skierniewice|tomaszow maz|radomsko", "05ld", "łódzkie"),
    (r"lubel|lublin|chelm|zamosc|biala podlaska|krasnystaw|hrubieszow|pulawy", "03lb", "lubelskie"),
    (r"podlas|bialystok|lomza|suwalki|augustow|grajewo|bielsk podl", "10pl", "podlaskie"),
    (r"swietokrz|kielce|sandomierz|opatow|jedrzejow|pinczow|busko|stopnica", "13sk", "świętokrzyskie"),
    (r"malopol|krakow|cracow|krakau|tarnow|nowy sacz|wieliczka|bochnia|myslenice|wadowice|limanowa", "06mp", "małopolskie"),
    (r"podkarp|rzeszow|przemysl|krosno|sanok|jaslo|mielec|lancut|jaroslaw|lesko", "09pk", "podkarpackie"),
    (r"ukrain|lwow|lviv|lemberg|tarnopol|ternopil|stanislaw|ivano|wolyn|volhyn|luck|lutsk|rowne|podol|kijow|kyiv|galicia east", "21uk", "Ukraina"),
    (r"bialorus|belarus|grodno|hrodna|nowogrodek|minsk|pinsk|brzesc|brest|wilejka", "22br", "Białoruś"),
    (r"litw|lithuan|wilno|vilnius|kowno|kaunas|zmudz|samogit", "23lt", "Litwa"),
]

MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def fold(s):
    import unicodedata
    s = (s or "").replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def guess_region(place):
    f = fold(place)
    for rx, code, label in REGION_HINTS:
        if re.search(rx, f):
            return f"{label} ({code})"
    return ""


def years_in(dt):
    return [int(y) for y in re.findall(r"\b(1[0-9]{3}|20[0-9]{2})\b", dt or "")]


def first_year(dt):
    ys = years_in(dt)
    return ys[0] if ys else None


# ---------------------------------------------------------------- parsing
def parse_gedcom(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    records = {}
    stack = []  # list of (level, node)
    line_re = re.compile(r"^\s*(\d+)\s+(@[^@]+@\s+)?(\S+)(?:\s(.*))?$")
    for line in text.splitlines():
        if not line.strip():
            continue
        m = line_re.match(line)
        if not m:
            continue
        level = int(m.group(1))
        xref = (m.group(2) or "").strip() or None
        tag = m.group(3).upper()
        value = (m.group(4) or "").strip()
        node = {"tag": tag, "value": value, "xref": xref, "children": []}
        while stack and stack[-1][0] >= level:
            stack.pop()
        if level == 0:
            if xref:
                records[xref] = node
        elif stack:
            parent = stack[-1][1]
            if tag in ("CONC", "CONT") and parent is not None:
                parent["value"] += ("\n" if tag == "CONT" else "") + value
                continue
            parent["children"].append(node)
        stack.append((level, node))
    return records


def sub(node, tag):
    return [c for c in node["children"] if c["tag"] == tag]


def sub1(node, tag):
    s = sub(node, tag)
    return s[0] if s else None


def val(node, tag):
    n = sub1(node, tag) if node else None
    return n["value"] if n else ""


class Person:
    def __init__(self, xref, node):
        self.id = xref
        name = val(node, "NAME")
        self.surname = (re.search(r"/([^/]*)/", name) or [None, ""])[1].strip()
        self.given = re.sub(r"/[^/]*/", "", name).strip()
        nm = sub1(node, "NAME")
        if nm is not None:
            self.given = val(nm, "GIVN") or self.given
            self.surname = val(nm, "SURN") or self.surname
        self.sex = val(node, "SEX")
        self.events = {}
        for tag in ("BIRT", "CHR", "BAPM", "DEAT", "BURI"):
            e = sub1(node, tag)
            if e is not None:
                self.events[tag] = {
                    "date": val(e, "DATE"), "place": val(e, "PLAC"),
                    "sourced": bool(sub(e, "SOUR")), "flag": e["value"],
                }
        self.sourced = bool(sub(node, "SOUR")) or any(e["sourced"] for e in self.events.values())
        self.famc = [c["value"] for c in sub(node, "FAMC")]
        self.fams = [c["value"] for c in sub(node, "FAMS")]

    @property
    def name(self):
        return f"{self.given} {self.surname}".strip() or self.id

    def ev(self, *tags):
        for t in tags:
            if t in self.events and (self.events[t]["date"] or self.events[t]["place"] or self.events[t]["flag"]):
                return self.events[t]
        return None

    @property
    def birth_year(self):
        e = self.ev("BIRT", "CHR", "BAPM")
        return first_year(e["date"]) if e else None

    @property
    def death_year(self):
        e = self.ev("DEAT", "BURI")
        return first_year(e["date"]) if e else None

    @property
    def has_death(self):
        return self.ev("DEAT", "BURI") is not None

    def any_place(self):
        for t in ("BIRT", "CHR", "BAPM", "DEAT", "BURI"):
            if t in self.events and self.events[t]["place"]:
                return self.events[t]["place"]
        return ""


class Family:
    def __init__(self, xref, node):
        self.id = xref
        self.husb = val(node, "HUSB") or None
        self.wife = val(node, "WIFE") or None
        self.chil = [c["value"] for c in sub(node, "CHIL")]
        m = sub1(node, "MARR")
        self.marr = {"date": val(m, "DATE"), "place": val(m, "PLAC"), "sourced": bool(sub(m, "SOUR"))} if m is not None else None


# ---------------------------------------------------------------- analysis
def load(path):
    recs = parse_gedcom(path)
    people, fams = {}, {}
    for x, n in recs.items():
        if n["tag"] == "INDI":
            people[x] = Person(x, n)
        elif n["tag"] == "FAM":
            fams[x] = Family(x, n)
    return people, fams


def parents_of(p, fams):
    for f in p.famc:
        fam = fams.get(f)
        if fam:
            return fam.husb, fam.wife, fam
    return None, None, None


def find_root(people, root):
    if not root:
        return next(iter(people.values()), None)
    if root in people:
        return people[root]
    r = fold(root)
    for p in people.values():
        if fold(p.name) == r:
            return p
    for p in people.values():
        if r in fold(p.name):
            return p
    raise SystemExit(f"Root '{root}' not found")


def ancestor_generations(root, people, fams):
    gen = {root.id: 0}
    q = deque([root.id])
    while q:
        pid = q.popleft()
        f, m, _ = parents_of(people[pid], fams)
        for par in (f, m):
            if par and par in people and par not in gen:
                gen[par] = gen[pid] + 1
                q.append(par)
    return gen


def possibly_living(p, fams=None, people=None):
    if p.has_death:
        return False
    by = p.birth_year
    if by is None and fams is not None:
        lo, hi = estimate_birth_window(p, fams, people)
        by = hi
    return by is None or by > THIS_YEAR - LIVING_CUTOFF


def child_birth_years(p, fams, people):
    ys = []
    for f in p.fams:
        fam = fams.get(f)
        if not fam:
            continue
        for c in fam.chil:
            if c in people and people[c].birth_year:
                ys.append(people[c].birth_year)
    return ys


def marriage_years(p, fams):
    ys = []
    for f in p.fams:
        fam = fams.get(f)
        if fam and fam.marr:
            y = first_year(fam.marr["date"])
            if y:
                ys.append(y)
    return ys


def family_place(p, fams, people):
    """Fallback place from spouse, children or parents (marked with ~)."""
    ids = []
    for f in p.fams:
        fam = fams.get(f)
        if fam:
            ids += [fam.husb, fam.wife] + fam.chil
    fa, mo, _ = parents_of(p, fams)
    ids += [fa, mo]
    for i in ids:
        if i and i != p.id and i in people and people[i].any_place():
            return "~" + people[i].any_place()
    return ""


def estimate_birth_window(p, fams, people):
    if p.birth_year:
        return p.birth_year, p.birth_year
    kids = child_birth_years(p, fams, people)
    marr = marriage_years(p, fams)
    lo, hi = [], []
    if kids:
        lo.append(min(kids) - 45)
        hi.append(min(kids) - 16)
    if marr:
        lo.append(min(marr) - 40)
        hi.append(min(marr) - 16)
    if p.death_year:
        lo.append(p.death_year - 100)
        hi.append(p.death_year)
    if not lo:
        return None, None
    return max(lo), min(hi) if min(hi) >= max(lo) else max(lo) + 10


def build_queue(people, fams, root, include_all=False):
    gens = ancestor_generations(root, people, fams)
    targets = people.values() if include_all else [people[i] for i in gens]
    tasks = []
    for p in targets:
        g = gens.get(p.id)
        if possibly_living(p, fams, people):
            continue
        place = p.any_place() or family_place(p, fams, people)
        region = guess_region(place)
        lo, hi = estimate_birth_window(p, fams, people)
        window = ("unknown" if not lo else str(lo) if lo == hi else f"{lo}–{hi}")
        father, mother, fam = parents_of(p, fams)
        base = 100 - (g if g is not None else 20) * 8 + (10 if place else 0)

        if not father or not mother:
            missing = "both parents" if not father and not mother else ("father" if not father else "mother")
            if p.birth_year or lo:
                by_lo, by_hi = (p.birth_year, p.birth_year) if p.birth_year else (lo, hi)
                hint = (f"Baptism of {p.given} {p.surname} ({window}) gives parents (mother's maiden name). "
                        f"Then parents' marriage ~{by_lo - 25}–{by_hi}.")
            else:
                hint = "Find own marriage/baptism first to date this person."
            tasks.append((base + 30, p, g, f"Find {missing}", window, region, place, hint))
        if not p.ev("BIRT", "CHR", "BAPM"):
            tasks.append((base + 15, p, g, "Find birth/baptism", window, region, place,
                          "Geneteka B: surname + given name; couple search with parents if known."))
        elif not (p.ev("BIRT", "CHR", "BAPM") or {}).get("place"):
            tasks.append((base + 8, p, g, "Find birth place", window, region, place, ""))
        if not p.has_death:
            dw = f"{(p.birth_year or lo or 0) + 20}–{(p.birth_year or hi or 0) + 95}" if (p.birth_year or lo) else "unknown"
            tasks.append((base + 5, p, g, "Find death/burial", dw, region, place,
                          "Geneteka D; death act names spouse and (often) parents."))
        for f in p.fams:
            fam = fams.get(f)
            if fam and not fam.marr and p.sex != "F":  # report once per couple (via husband)
                kids = [people[c].birth_year for c in fam.chil if c in people and people[c].birth_year]
                mw = f"{min(kids) - 10}–{min(kids)}" if kids else window
                spouse = people.get(fam.wife).name if fam.wife in people else "?"
                tasks.append((base + 12, p, g, f"Find marriage to {spouse}", mw, region, place,
                              "Geneteka S couple search; marriage act gives ages and both sets of parents."))
        if p.events and not p.sourced:
            tasks.append((base, p, g, "Add sources for existing facts", "", region, place,
                          "Facts present but uncited — locate the records."))
    tasks.sort(key=lambda t: -t[0])
    return tasks, gens


def clean_note(text):
    import html as _html
    t = re.sub(r"<br\s*/?>|</p>", "\n", text or "", flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    return _html.unescape(t).strip()


def render(node, level=0, out=None):
    out = [] if out is None else out
    val = clean_note(node["value"]) if node["tag"] in ("NOTE", "TEXT") else node["value"]
    head = f"{level} {node['xref'] + ' ' if node.get('xref') else ''}{node['tag']}"
    lines = (val or "").split("\n")
    out.append(f"{'  ' * level}{head} {lines[0]}".rstrip())
    for extra in lines[1:]:
        out.append(f"{'  ' * level}  | {extra}")
    for c in node["children"]:
        render(c, level + 1, out)
    return out


_CACHE = {}


def dump(path, ident):
    if path not in _CACHE:
        _CACHE[path] = (parse_gedcom(path), *load(path))
    recs, people, fams = _CACHE[path]
    if ident not in recs:
        p = find_root(people, ident)
        ident = p.id
    lines = render(recs[ident])
    if ident in people:
        p = people[ident]
        fa, mo, _ = parents_of(p, fams)
        lines.append(f"-- parents: {people[fa].name + ' ' + fa if fa in people else '?'} / {people[mo].name + ' ' + mo if mo in people else '?'}")
        for f in p.fams:
            fam = fams.get(f)
            if fam:
                sp = fam.wife if fam.husb == ident else fam.husb
                kids = ", ".join(f"{people[c].name} {people[c].birth_year or ''}".strip() for c in fam.chil if c in people)
                lines.append(f"-- family {f}: spouse {people[sp].name + ' ' + sp if sp in people else '?'}; children: {kids or '-'}")
    print("\n".join(lines))


def ancestors_json(people, fams, root, out_path):
    res, q = [], deque([(root.id, 1, 1)])
    seen = set()
    while q:
        pid, gen, sosa = q.popleft()
        if pid in seen or pid not in people:
            continue
        seen.add(pid)
        p = people[pid]
        fa, mo, _ = parents_of(p, fams)
        b, d = p.ev("BIRT", "CHR", "BAPM") or {}, p.ev("DEAT", "BURI") or {}
        res.append({"id": pid, "sosa": sosa, "generation": gen, "name": p.name, "given": p.given, "surname": p.surname,
                    "sex": p.sex, "living": possibly_living(p, fams, people),
                    "birth": {"date": b.get("date", ""), "place": b.get("place", "")},
                    "death": {"date": d.get("date", ""), "place": d.get("place", "")},
                    "father": fa, "mother": mo, "sourced": p.sourced})
        if fa:
            q.append((fa, gen + 1, sosa * 2))
        if mo:
            q.append((mo, gen + 1, sosa * 2 + 1))
    res.sort(key=lambda r: r["sosa"])
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    return len(res)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gedcom")
    ap.add_argument("--root", help="xref (@I1@) or name of the root person")
    ap.add_argument("--csv", help="write the full queue to this CSV file")
    ap.add_argument("--max", type=int, default=30, help="rows to print (default 30)")
    ap.add_argument("--all", action="store_true", help="include non-ancestors of root")
    ap.add_argument("--dump", help="print full records and stop; comma-separated xrefs or names "
                                   "(e.g. @I12@,@I13@ or 'Jan Hofman'); parses the file once")
    ap.add_argument("--find", help="list xref, name, birth/death years of people whose name contains this text, and stop")
    ap.add_argument("--ancestors-json", help="write the root's ancestors (Sosa-numbered) to this JSON file")
    a = ap.parse_args(argv)
    if a.find:
        people, _ = load(a.gedcom)
        q = fold(a.find)
        for p in people.values():
            if all(t in fold(p.name) for t in q.split()):
                print(f"{p.id}\t{p.name}\t{p.birth_year or '?'}–{p.death_year or ('?' if p.has_death else '')}")
        return 0
    if a.dump:
        for i, ident in enumerate(x.strip() for x in a.dump.split(",") if x.strip()):
            if i:
                print("=" * 60)
            dump(a.gedcom, ident)
        return 0

    people, fams = load(a.gedcom)
    if not people:
        raise SystemExit("No INDI records found.")
    root = find_root(people, a.root)
    if a.ancestors_json:
        n = ancestors_json(people, fams, root, a.ancestors_json)
        print(f"Wrote {a.ancestors_json}: {n} people (root + ancestors, Sosa-numbered)")
    tasks, gens = build_queue(people, fams, root, a.all)

    living = sum(1 for p in people.values() if possibly_living(p, fams, people))
    eol = [people[i] for i in gens if not all(parents_of(people[i], fams)[:2])]
    deepest = max(gens.values()) if gens else 0
    print(f"# Research queue – root: {root.name} ({root.id})\n")
    print(f"- People in file: {len(people)}, families: {len(fams)}")
    print(f"- Ancestors of root found: {len(gens) - 1}, deepest generation: {deepest}")
    print(f"- End-of-line ancestors (missing a parent): {len(eol)}")
    print(f"- Possibly living (skipped): {living}")
    print(f"- Tasks: {len(tasks)}\n")
    print("| # | Gen | Person | ID | Task | Years | Place | Geneteka region | Hint |")
    print("|---|---|---|---|---|---|---|---|---|")
    for i, (score, p, g, task, window, region, place, hint) in enumerate(tasks[: a.max], 1):
        gtxt = "" if g is None else str(g)
        print(f"| {i} | {gtxt} | {p.name} | {p.id} | {task} | {window} | {place} | {region} | {hint} |")

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["priority", "generation", "person", "id", "task", "years", "place", "geneteka_region", "hint"])
            for score, p, g, task, window, region, place, hint in tasks:
                w.writerow([score, g, p.name, p.id, task, window, place, region, hint])
        print(f"\nCSV written: {a.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
