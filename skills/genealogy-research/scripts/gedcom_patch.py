#!/usr/bin/env python3
"""Update the user's own GEDCOM in place: correct facts, add people/families/sources, keep every
replaced value as a "Previously in tree: ..." note, log each change, validate, write a change log.

Use it when the user gives a tree and asks to verify/correct it ("zlecenie weryfikacji"): the output
must be THEIR tree with the same xrefs/_UIDs, not a findings-only file and not appended duplicates
(findings_to_gedcom.py --merge only appends: a corrected birth date would end up as a second BIRT).

Library use (write one apply_<date>.py that always reads the ORIGINAL tree, so it can be re-run):

    from gedcom_patch import Ged, KEEP
    g = Ged("tree.ged", lang="pl")                # labels: "Poprzednio w drzewie" / "Pewność"
    s = g.source("@S_SIE_B1871@", "Siedlce RC parish – births 1871", repo="@R_APSI@",
                 caln="AP Siedlce 62/220, 1871", url="https://metryki.genealodzy.pl/id2135-sy1871-kt1")
    g.set_event("@I1@", "BIRT", date="13 MAR 1871", place="Siedlce",
                cite=[(s, "act 45/1871", 3)], conf="proven",
                reason="tree had 'trzydziestego' for 'trzynastego'")
    p = g.add_person("@I_JAKUB_LIS@", "Jakub", "Lis", "M", notes=["father of Józefa (marr. 9/1862)"])
    f = g.add_family("@F_LIS@", husb=p, wife=None, children=["@I2@"], replace_famc=True)
    g.add_note("@I2@", "Agnieszka was her MOTHER's name", replace_containing="calls her Agnieszka")
    g.mark_head("Update 2026-12-05b: see changes.txt", file="tree_b.ged")
    errors = g.validate(); g.write("tree_b.ged"); g.write_changelog("changes.tsv")

CLI:  gedcom_patch.py tree.ged --validate      structural check + warnings (two BIRT/DEAT, empty families,
                                              impossible chronology)
      gedcom_patch.py tree.ged --find Hofman  xref, name, birth, death for name fragments
      gedcom_patch.py tree.ged --apply findings.json -o tree_b.ged --changelog changes.tsv [--lang en]
          apply findings.json (schema: references/findings-schema.md) to the user's tree in place:
          people with existing_gedcom_id get their events corrected/added (old values kept as notes),
          new people/families/sources are added. This keeps findings.json the single source of truth.
Stdlib only.
"""
import argparse
import calendar
import csv
import datetime
import re
import sys
from math import inf

KEEP = object()          # "leave this field as it is" (None means "remove")
LABELS = {"pl": ("Poprzednio w drzewie", "Pewność"), "en": ("Previously in tree", "Confidence")}
QUAY = {"proven": 3, "udowodnione": 3, "almost_certain": 2, "prawie pewne": 2, "probable": 2, "prawdopodobne": 2, "lead": 1, "trop": 1,
        "user_tree": 1, "disproven": 0}
INSERT_BEFORE = ("FAMC", "FAMS", "_UID", "RIN", "REFN", "CHAN", "OBJE")
MAXLEN = 200             # text per line; GEDCOM 5.5.1 allows 255 incl. level, xref and tag


def lvl(line):
    return int(line.split(" ", 1)[0])


def tag(line):
    p = line.split(" ", 2)
    return p[1] if len(p) > 1 else ""


def val(line):
    p = line.split(" ", 2)
    return p[2] if len(p) > 2 else ""


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().upper()


def wrap(level, tg, text):
    """Tag + CONT (newlines) + CONC (long lines). CONC splits mid-word, never next to a space:
    many readers trim CONC values, so a split at a space glues two words together."""
    out = []
    for pi, part in enumerate(str(text).rstrip().split("\n")):
        part = part.rstrip()
        lv, t = (level, tg) if pi == 0 else (level + 1, "CONT")
        chunks, rest = [], part
        while len(rest) > MAXLEN:
            k = MAXLEN
            while k > MAXLEN // 2 and (rest[k - 1] == " " or rest[k] == " "):
                k -= 1
            chunks.append(rest[:k])
            rest = rest[k:]
        chunks.append(rest)
        out.append(f"{lv} {t} {chunks[0]}" if chunks[0] else f"{lv} {t}")
        out += [f"{level + 1} CONC {c}" for c in chunks[1:]]
    return out


def unwrap(lines, i):
    """Full text of the line at i with its CONT/CONC children."""
    s, L = val(lines[i]), lvl(lines[i])
    for l in lines[i + 1:]:
        if lvl(l) <= L:
            break
        if lvl(l) == L + 1 and tag(l) == "CONC":
            s += val(l)
        elif lvl(l) == L + 1 and tag(l) == "CONT":
            s += "\n" + val(l)
    return s


# ---------------------------------------------------------------------- chronology
# A date is the (earliest, latest) day it can mean, as ordinals. A warning is given only when no reading of
# both dates fits, so "1871", ABT, BEF, AFT and BET never raise one by being vague.
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
YEAR = 365.25
SLACK = round(5 * YEAR)          # ABT/EST/CAL: ages in records are often this far off
ANY = (-inf, inf)
LIFE_EVENTS = ("BIRT", "CHR", "BAPM", "DEAT", "BURI", "CREM", "ADOP", "CHRA", "CONF", "FCOM", "BARM", "BASM", "ORDN",
               "OCCU", "RESI", "EDUC", "GRAD", "RETI", "EMIG", "IMMI", "NATU", "CENS", "EVEN", "TITL", "RELI",
               "PROP", "NATI", "DSCR")                # not WILL/PROB: they may follow death
FAMILY_EVENTS = ("ENGA", "MARB", "MARC", "MARL", "MARS", "MARR", "DIV")


def _day(part):
    """(first day, last day) of '13 MAR 1871', 'MAR 1871' or '1871'; a dual '1699/00' covers both years.
    None if unreadable."""
    m = re.fullmatch(r"(?:(?:(\d{1,2}) )?([A-Z]{3}) )?(\d{3,4})(/\d\d)?", part.strip())
    if not m or (m.group(2) and m.group(2) not in MONTHS):
        return None
    y = int(m.group(3))
    first = MONTHS.index(m.group(2)) + 1 if m.group(2) else 1
    last = first if m.group(2) else 12
    days = []
    for year in (y, y + 1) if m.group(4) else (y,):
        try:
            if m.group(1):
                days.append(datetime.date(year, first, int(m.group(1))).toordinal())
            else:
                days += [datetime.date(year, first, 1).toordinal(),
                         datetime.date(year, last, calendar.monthrange(year, last)[1]).toordinal()]
        except ValueError:
            pass
    return (min(days), max(days)) if days else None


def date_span(text):
    """(earliest, latest) day a GEDCOM DATE value can mean; None for phrases, B.C. and other calendars.
    A Julian date also reaches as far as its Gregorian equivalent (10-13 days later, by century)."""
    span = _span(text)
    if span and "@#DJULIAN@" in str(text).upper() and span[1] != inf:
        y = datetime.date.fromordinal(span[1]).year
        return span[0], span[1] + max(0, y // 100 - y // 400 - 2)
    return span


def _span(text):
    t = re.sub(r"@#D(JULIAN|GREGORIAN)@", " ", str(text or "").upper())
    t = re.sub(r"\s+", " ", re.sub(r"\(.*?\)", " ", t)).strip()
    m = re.fullmatch(r"(?:BET (.+) AND (.+))|(?:FROM (.+) TO (.+))", t)
    if m:
        a, b = (_day(x) for x in m.groups() if x)
        return (min(a[0], b[0]), max(a[1], b[1])) if a and b else None      # bounds may be written reversed
    word, _, rest = t.partition(" ")
    if word not in ("ABT", "EST", "CAL", "BEF", "AFT", "FROM", "TO", "INT"):
        word, rest = "", t
    d = _day(rest)
    if not d:
        return None
    if word in ("ABT", "EST", "CAL"):
        return d[0] - SLACK, d[1] + SLACK
    if word in ("BEF", "TO"):
        return -inf, d[1]
    if word in ("AFT", "FROM"):
        return d[0], inf
    return d


def _events(r, tags):
    """(tag, DATE text, span) of every dated level-1 event of a record."""
    cur = None
    for l in r[1:]:
        if lvl(l) == 1:
            cur = tag(l) if tag(l) in tags else None
        elif cur and lvl(l) == 2 and tag(l) == "DATE":
            span = date_span(val(l))
            if span:
                yield cur, val(l), span
            cur = None


def _union(events, *tags):
    """(span, text) of the first of these tags that is dated; alternative dates widen the span."""
    for t in tags:
        found = [(text, span) for tg, text, span in events if tg == t]
        if found:
            return (min(s[0] for _, s in found), max(s[1] for _, s in found)), " / ".join(x for x, _ in found)
    return None, ""


def _age(at, born):
    """(youngest, oldest) age in years that two spans allow."""
    return (at[0] - born[1]) / YEAR, (at[1] - born[0]) / YEAR


class Ged:
    def __init__(self, path, lang="pl"):
        raw = open(path, "rb").read()
        for enc in ("utf-8-sig", "cp1250", "latin-1"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        self.crlf = b"\r\n" in raw[:4000]
        self.recs, cur = [], None
        for line in text.splitlines():
            line = line.rstrip("\r")
            if not line.strip():
                continue
            if line.startswith("0 ") or cur is None:
                cur = [line]
                self.recs.append(cur)
            else:
                cur.append(line)
        self.OLD, self.CONF = LABELS[lang]
        self.log = []
        self._reindex()

    # ---------------------------------------------------------------- lookup
    def _reindex(self):
        self.idx = {}
        for r in self.recs:
            m = re.match(r"0 (@[^@]+@) (\w+)", r[0])
            if m:
                self.idx[m.group(1)] = r
            elif r[0].startswith("0 HEAD"):
                self.idx["HEAD"] = r

    def rec(self, xref):
        if xref not in self.idx:
            raise KeyError(f"{xref} not in tree")
        return self.idx[xref]

    def name(self, xref):
        r = self.idx.get(xref, [])
        n = next((val(l) for l in r if l.startswith("1 NAME")), xref)
        return n.replace("/", "").strip() or xref

    @staticmethod
    def _end(r, i):
        L, j = lvl(r[i]), i + 1
        while j < len(r) and lvl(r[j]) > L:
            j += 1
        return j

    @staticmethod
    def _find(r, tg, nth=0):
        k = 0
        for i, l in enumerate(r):
            if i and lvl(l) == 1 and tag(l) == tg:
                if k == nth:
                    return i
                k += 1
        return None

    @staticmethod
    def _insert_pos(r):
        for k, l in enumerate(r):
            if k and lvl(l) == 1 and tag(l) in INSERT_BEFORE:
                return k
        return len(r)

    def find(self, *fragments):
        """[(xref, name, birth, death)] for INDI whose NAME contains every fragment (case-insensitive)."""
        res = []
        for x, r in self.idx.items():
            if not r[0].endswith(" INDI"):
                continue
            names = " ".join(val(l) for l in r if tag(l) == "NAME").replace("/", "")
            if all(f.lower() in names.lower() for f in fragments):
                ev = {}
                for t in ("BIRT", "DEAT"):
                    i = self._find(r, t)
                    if i is not None:
                        sub = r[i + 1:self._end(r, i)]
                        ev[t] = " ".join(val(l) for l in sub if lvl(l) == 2 and tag(l) in ("DATE", "PLAC"))
                res.append((x, self.name(x), ev.get("BIRT", ""), ev.get("DEAT", "")))
        return res

    def _note(self, kind, xref, field, old, new, cite=None, conf=None, reason=None):
        self.log.append({"kind": kind, "xref": xref, "name": self.name(xref), "field": field,
                         "old": old or "", "new": new or "", "source": cite or "", "confidence": conf or "",
                         "reason": reason or ""})

    # ---------------------------------------------------------------- sources
    def source(self, xref, title, repo=None, caln=None, url=None, note=None):
        """Get-or-create a SOUR record (one per book/year is a good grain). Reuses an existing xref."""
        if xref in self.idx:
            return xref
        if repo and repo not in self.idx:
            raise KeyError(f"repository {repo} not in tree — add it with add_record first")
        L = [f"0 {xref} SOUR"] + wrap(1, "TITL", title)
        if repo:
            L.append(f"1 REPO {repo}")
            if caln:
                L.append(f"2 CALN {caln}")
        elif caln:
            L += wrap(1, "PUBL", caln)
        if url:
            L += wrap(1, "NOTE", f"URL: {url}")
        if note:
            L += wrap(1, "NOTE", note)
        self.add_record(L)
        self._note("new source", xref, "SOUR", "", title)
        return xref

    def _cite_lines(self, cite, level=2):
        out = []
        for c in cite or []:
            s, page, q = (tuple(c) + (None, None))[:3]
            if s not in self.idx:
                raise KeyError(f"source {s} not in tree")
            out.append(f"{level} SOUR {s}")
            if page:
                out += wrap(level + 1, "PAGE", page)
            if q is not None:
                out.append(f"{level + 1} QUAY {QUAY.get(str(q).lower(), q)}")
        return out

    # ---------------------------------------------------------------- facts
    def set_event(self, xref, tg, date=KEEP, place=KEEP, value=KEEP, cite=(), conf=None, notes=(),
                  reason=None, nth=0, create=True, type_=KEEP, keep_richer_place=True):
        """Create or correct one event (BIRT, DEAT, MARR on a FAM, OCCU with value ...).
        Replaced DATE/PLAC/value go into one 'Previously in tree' note; the user's other sub-lines
        (old SOUR, NOTE, _UID) stay. keep_richer_place: 'Siedlce' does not overwrite
        'Siedlce, Mazowieckie, Polska' (no change, no note)."""
        r = self.rec(xref)
        i = self._find(r, tg, nth)
        created = i is None
        if created:
            if not create:
                raise KeyError(f"{xref} has no {tg}")
            i = self._insert_pos(r)
            r[i:i] = [f"1 {tg}"]
        old_val = val(r[i])
        new_head = f"1 {tg}"
        if value is not KEEP and value is not None:
            new_head += f" {value}"
        elif value is KEEP and old_val and old_val != "Y":
            new_head += f" {old_val}"
        j = self._end(r, i)
        sub = r[i + 1:j]
        old = {"DATE": None, "PLAC": None, "TYPE": None}
        keep, skip = [], False
        for l in sub:
            if lvl(l) == 2:
                skip = False
                t = tag(l)
                if t in old and old[t] is None:
                    old[t] = val(l)
                    want = {"DATE": date, "PLAC": place, "TYPE": type_}[t]
                    if want is not KEEP:
                        skip = True
                        continue
                if t == "NOTE" and conf and any(val(l).startswith(c + ":") for _, c in LABELS.values()):
                    skip = True
                    continue
            if skip:
                continue
            keep.append(l)
        if place is not KEEP and place and old["PLAC"] and keep_richer_place:
            if norm(old["PLAC"]).startswith(norm(place)):   # new is a prefix of a richer old value
                place = old["PLAC"]
        changed = []
        if date is not KEEP and old["DATE"] and norm(old["DATE"]) != norm(date):
            changed.append(old["DATE"])
        if place is not KEEP and old["PLAC"] and norm(old["PLAC"]) != norm(place):
            changed.append(old["PLAC"])
        if value is not KEEP and old_val and old_val != "Y" and norm(old_val) != norm(value):
            changed.append(old_val)
        head = []
        if type_ is not KEEP and type_:
            head.append(f"2 TYPE {type_}")
        elif type_ is KEEP and old["TYPE"]:
            pass   # TYPE kept in `keep`
        d = old["DATE"] if date is KEEP else date
        p = old["PLAC"] if place is KEEP else place
        if date is not KEEP and d:
            head.append(f"2 DATE {d}")
        if place is not KEEP and p:
            head.append(f"2 PLAC {p}")
        body = head + keep
        if changed:
            txt = f"{self.OLD}: {', '.join(changed)}" + (f" ({reason})" if reason else "")
            if not any(self.OLD in l and ", ".join(changed) in l for l in keep):
                body += wrap(2, "NOTE", txt)
        # skip citations already present (same SOUR + PAGE) so re-runs stay idempotent
        have = set()
        for k, l in enumerate(keep):
            if lvl(l) == 2 and tag(l) == "SOUR":
                pg = next((val(m) for m in keep[k + 1:k + 4] if lvl(m) == 3 and tag(m) == "PAGE"), None)
                have.add((val(l), pg))
        cite = [c for c in (cite or []) if (c[0], (tuple(c) + (None,))[1]) not in have]
        body += self._cite_lines(cite)
        for n in notes:
            if any(tag(l) == "NOTE" and val(l) == str(n).split("\n")[0][:MAXLEN] for l in keep):
                continue
            body += wrap(2, "NOTE", n)
        if conf:
            body.append(f"2 NOTE {self.CONF}: {conf}")
        r[i:j] = [new_head] + body
        new_desc = ", ".join(str(x) for x in (d if date is not KEEP else None, p if place is not KEEP else None,
                                               value if value is not KEEP else None) if x)
        kind = "added" if created or not (old["DATE"] or old["PLAC"] or (old_val and old_val != "Y")) else \
               ("corrected" if changed else "confirmed")
        cites = "; ".join(f"{c[0]} {c[1] or ''}".strip() for c in cite or [])
        self._note(kind, xref, tg, ", ".join(changed), new_desc, cites, conf, reason)
        return kind

    def set_name(self, xref, given, surname, conf=None, reason=None):
        r = self.rec(xref)
        i = self._find(r, "NAME")
        j = self._end(r, i)
        old = val(r[i])
        new = f"{given} /{surname}/".strip()
        rest = [l for l in r[i + 1:j] if tag(l) not in ("GIVN", "SURN")
                and not (conf and tag(l) == "NOTE" and val(l).startswith(self.CONF + ":"))]
        body = [f"1 NAME {new}"] + ([f"2 GIVN {given}"] if given else []) + ([f"2 SURN {surname}"] if surname else [])
        body += rest
        if norm(old) != norm(new):
            body += wrap(2, "NOTE", f"{self.OLD}: {old}" + (f" ({reason})" if reason else ""))
        if conf:
            body.append(f"2 NOTE {self.CONF}: {conf}")
        r[i:j] = body
        self._note("corrected" if norm(old) != norm(new) else "confirmed", xref, "NAME", old, new, conf=conf, reason=reason)

    def set_sex(self, xref, sex):
        r = self.rec(xref)
        i = self._find(r, "SEX")
        old = val(r[i]) if i is not None else ""
        if i is None:
            n = self._find(r, "NAME")
            r.insert(self._end(r, n) if n else 1, f"1 SEX {sex}")
        else:
            r[i] = f"1 SEX {sex}"
        if old != sex:
            self._note("corrected" if old else "added", xref, "SEX", old, sex)

    # ---------------------------------------------------------------- notes
    def add_note(self, xref, text, replace_containing=None):
        """Add a level-1 NOTE; with replace_containing, replace the first note whose (unwrapped)
        text contains that string. Returns 'replaced' | 'added'."""
        r = self.rec(xref)
        if replace_containing:
            for k, l in enumerate(r):
                if lvl(l) == 1 and tag(l) == "NOTE" and replace_containing in unwrap(r, k):
                    old = unwrap(r, k)
                    r[k:self._end(r, k)] = wrap(1, "NOTE", text)
                    self._note("note replaced", xref, "NOTE", old[:120], text[:120])
                    return "replaced"
            print(f"warning: {xref}: no note containing {replace_containing!r}; adding instead", file=sys.stderr)
        ins = self._insert_pos(r)
        r[ins:ins] = wrap(1, "NOTE", text)
        self._note("note added", xref, "NOTE", "", text[:120])
        return "added"

    def remove_note_containing(self, xref, needle):
        r = self.rec(xref)
        for k, l in enumerate(r):
            if lvl(l) == 1 and tag(l) == "NOTE" and needle in unwrap(r, k):
                old = unwrap(r, k)
                del r[k:self._end(r, k)]
                self._note("note removed", xref, "NOTE", old[:120], "")
                return True
        return False

    # ---------------------------------------------------------------- records and links
    def add_record(self, lines):
        x = lines[0].split()[1]
        if x in self.idx:
            raise KeyError(f"{x} already exists")
        kind = lines[0].split()[2]
        pos = len(self.recs) - 1 if self.recs[-1][0].startswith("0 TRLR") else len(self.recs)
        if kind in ("INDI", "FAM"):     # people/families before the first SOUR/REPO/OBJE record
            for k, r in enumerate(self.recs):
                if re.match(r"0 @[^@]+@ (SOUR|REPO|OBJE|NOTE)\b", r[0]):
                    pos = k
                    break
        self.recs.insert(pos, list(lines))
        self._reindex()
        return x

    def add_person(self, xref, given, surname, sex, married=None, notes=(), conf=None):
        L = [f"0 {xref} INDI", f"1 NAME {given} /{surname}/".replace("  ", " ")]
        L += ([f"2 GIVN {given}"] if given else []) + ([f"2 SURN {surname}"] if surname else [])
        if married:
            L.append(f"2 _MARNM {married}")
        L.append(f"1 SEX {sex}")
        for n in notes:
            L += wrap(1, "NOTE", n)
        if conf:
            L.append(f"1 NOTE {self.CONF} (osoba): {conf}" if self.CONF == "Pewność" else f"1 NOTE {self.CONF} (person): {conf}")
        self.add_record(L)
        self._note("new person", xref, "INDI", "", f"{given} {surname}".strip(), conf=conf)
        return xref

    def add_family(self, xref, husb=None, wife=None, children=(), notes=(), replace_famc=False):
        L = [f"0 {xref} FAM"]
        for n in notes:
            L += wrap(1, "NOTE", n)
        self.add_record(L)
        if husb:
            self.link_spouse(xref, "HUSB", husb)
        if wife:
            self.link_spouse(xref, "WIFE", wife)
        for c in children:
            self.link_child(xref, c, replace_famc=replace_famc)
        self._note("new family", xref, "FAM", "", f"{self.name(husb) if husb else '?'} × {self.name(wife) if wife else '?'}")
        return xref

    def link_spouse(self, fam, role, indi):
        f = self.rec(fam)
        if f"1 {role} {indi}" not in f:
            f.insert(1, f"1 {role} {indi}")
        r = self.rec(indi)
        if f"1 FAMS {fam}" not in r:
            r.insert(self._insert_pos(r) if tag(r[self._insert_pos(r) - 1]) != "FAMC" else self._insert_pos(r), f"1 FAMS {fam}")

    def link_child(self, fam, child, replace_famc=False):
        """Add child to family. replace_famc=True first unlinks the child from its other parent
        families (moving a person to the right parents instead of giving them two sets)."""
        c = self.rec(child)
        if replace_famc:
            for old in [val(l) for l in c if lvl(l) == 1 and tag(l) == "FAMC" and val(l) != fam]:
                c[:] = [l for l in c if l != f"1 FAMC {old}"]
                if old in self.idx:
                    self.idx[old][:] = [l for l in self.idx[old] if l != f"1 CHIL {child}"]
                self._note("unlinked", child, "FAMC", old, fam)
        f = self.rec(fam)
        if f"1 CHIL {child}" not in f:
            ins = len(f)
            for k, l in enumerate(f):
                if k and lvl(l) == 1 and tag(l) not in ("HUSB", "WIFE", "CHIL"):
                    ins = k
                    break
            f.insert(ins, f"1 CHIL {child}")
        if f"1 FAMC {fam}" not in c:
            c.insert(self._insert_pos(c), f"1 FAMC {fam}")

    def mark_head(self, note, file=None):
        h = self.idx["HEAD"]
        if file:
            h[:] = [f"1 FILE {file}" if l.startswith("1 FILE ") else l for l in h]
        if not any(note[:60] in unwrap(h, k) for k, l in enumerate(h) if tag(l) == "NOTE"):
            h += wrap(1, "NOTE", note)

    # ---------------------------------------------------------------- output
    def lines(self):
        out = [l for r in self.recs for l in r]
        if not out or out[-1] != "0 TRLR":
            out = [l for l in out if l != "0 TRLR"] + ["0 TRLR"]
        return out

    def validate(self):
        errs, recs, prev = [], {}, -1
        L = self.lines()
        for n, l in enumerate(L, 1):
            m = re.match(r"^(\d+) (\S+)(?: (.*))?$", l)
            if not m:
                errs.append(f"line {n}: malformed {l[:60]!r}")
                continue
            lv = int(m.group(1))
            if lv > prev + 1:
                errs.append(f"line {n}: level jump {l[:60]!r}")
            prev = lv
            if len(l) > 255:
                errs.append(f"line {n}: longer than 255")
            if m.group(2) == "CONC" and m.group(3) and (m.group(3).startswith(" ") or l.endswith(" ")):
                errs.append(f"line {n}: CONC starts/ends with a space (readers trim it)")
            if lv == 0 and m.group(2).startswith("@"):
                if m.group(2) in recs:
                    errs.append(f"duplicate xref {m.group(2)}")
                recs[m.group(2)] = m.group(3)
        links, cur = set(), None
        for l in L:
            m = re.match(r"^0 (@[^@]+@) (\w+)", l)
            if m:
                cur = m.group(1)
                continue
            m = re.match(r"^\d+ (FAMC|FAMS|HUSB|WIFE|CHIL|SOUR|REPO|SUBM|ASSO) (@[^@]+@)$", l)
            if m:
                if m.group(2) not in recs:
                    errs.append(f"{cur}: dangling {m.group(1)} {m.group(2)}")
                links.add((cur, m.group(1), m.group(2)))
        for a, t, b in links:
            if t == "FAMS" and (b, "HUSB", a) not in links and (b, "WIFE", a) not in links:
                errs.append(f"{a} FAMS {b} without HUSB/WIFE back-link")
            if t in ("HUSB", "WIFE") and (b, "FAMS", a) not in links:
                errs.append(f"{a} {t} {b} without FAMS back-link")
            if t == "CHIL" and (b, "FAMC", a) not in links:
                errs.append(f"{a} CHIL {b} without FAMC back-link")
            if t == "FAMC" and (b, "CHIL", a) not in links:
                errs.append(f"{a} FAMC {b} without CHIL back-link")
        for x, r in self.idx.items():
            if r[0].endswith(" INDI") and not any(tag(l) == "NAME" for l in r):
                errs.append(f"{x}: INDI without NAME")
        return errs

    def warnings(self):
        """Softer checks: typical damage after naive merges."""
        out = []
        if not self.recs or not self.recs[0][0].startswith("0 HEAD"):
            out.append("file does not start with 0 HEAD")
        for x, r in self.idx.items():
            if x == "HEAD":
                continue
            if r[0].endswith(" INDI"):
                for t in ("BIRT", "DEAT"):
                    n = sum(1 for l in r if l == f"1 {t}" or l.startswith(f"1 {t} "))
                    if n > 1:
                        out.append(f"{x} {self.name(x)}: {n}× {t} (alternative facts or a duplicate from a merge?)")
            if r[0].endswith(" FAM") and not any(tag(l) in ("HUSB", "WIFE", "CHIL") for l in r):
                out.append(f"{x}: empty family")
        return out + self.chronology()

    def _lifetime(self, xref):
        """Birth and death as spans with their text. A christening or burial alone only says "no later than"."""
        ev = list(_events(self.idx.get(xref, []), LIFE_EVENTS))
        born, btext = _union(ev, "BIRT")
        if not born:
            born, btext = _union(ev, "CHR", "BAPM")
            born = born and (-inf, born[1])
        died, dtext = _union(ev, "DEAT")
        if not died:
            died, dtext = _union(ev, "BURI", "CREM")
            died = died and (-inf, died[1])
        return born, btext, died, dtext, ev

    def _sublines(self, xref, head):
        """The lines under the first line of a record that reads head (trailing spaces ignored)."""
        r = self.idx.get(xref, [])
        i = next((k for k, l in enumerate(r) if l.rstrip() == head), None)
        return r[i + 1:self._end(r, i)] if i is not None else []

    def _not_birth_child(self, child, fam, role):
        """Adopted, foster or step: the parent age checks do not apply."""
        rel = "_FREL" if role == "HUSB" else "_MREL"
        pedi = ""
        for l in self._sublines(child, f"1 FAMC {fam}") + self._sublines(fam, f"1 CHIL {child}"):
            value = val(l).strip().lower()
            if tag(l) == "PEDI":
                pedi = value
            if tag(l) in ("PEDI", rel) and value not in ("birth", "natural"):
                return True
        if pedi:
            return False
        r = self.idx.get(child, [])
        for i, l in enumerate(r):          # an ADOP event: of the family it names, or of any if it names none
            if lvl(l) == 1 and tag(l) == "ADOP":
                sub = r[i + 1:self._end(r, i)]
                named = [val(x).strip() for x in sub if tag(x) == "FAMC"]
                by = [val(x).strip() for x in sub if lvl(x) == 3 and tag(x) == "ADOP"]
                if not named or (fam in named and (not by or by[0] in (role, "BOTH"))):
                    return True
        return False

    def chronology(self):
        """Dates that cannot all be true. Warnings only: the user decides, nothing is changed."""
        out, life = [], {}
        for x, r in self.idx.items():
            if not r[0].endswith(" INDI"):
                continue
            born, btext, died, dtext, ev = life[x] = self._lifetime(x)
            who = f"{x} {self.name(x)}"
            deat = _union(ev, "DEAT")[0]
            for tg, text, (lo, hi) in ev:
                if born and tg != "BIRT" and hi < born[0]:
                    out.append(f"{who}: {tg} {text} is before birth ({btext})")
                if tg in ("BURI", "CREM"):
                    if deat and hi < deat[0]:
                        out.append(f"{who}: {tg} {text} is before death ({dtext})")
                elif died and tg not in ("BIRT", "DEAT", "EVEN", "PROP") and lo > died[1]:
                    # EVEN is free-form and PROP is an estate: memorials, exhumations and notices do come after a death
                    out.append(f"{who}: {tg} {text} is after death ({dtext})")
            if born and died and _age(died, born)[0] > 105:
                out.append(f"{who}: more than 105 years old at death ({btext} – {dtext})")
        nobody = (None, "", None, "", [])
        for fx, r in self.idx.items():
            if not r[0].endswith(" FAM"):
                continue
            spouses = list(dict.fromkeys((tag(l), val(l).strip()) for l in r
                                         if lvl(l) == 1 and tag(l) in ("HUSB", "WIFE") and val(l).strip() in life))
            events = list(_events(r, FAMILY_EVENTS))
            for _, x in spouses:
                born, btext, died, dtext, _ev = life[x]
                who = f"{x} {self.name(x)}"
                for tg, text, span in events:
                    if born and span[1] < born[0]:
                        out.append(f"{who}: {tg} {text} ({fx}) is before birth ({btext})")
                    elif born and tg == "MARR" and _age(span, born)[1] < 14:
                        out.append(f"{who}: married under 14 (born {btext}, MARR {text}, {fx})")
                    if died and span[0] > died[1]:
                        out.append(f"{who}: {tg} {text} ({fx}) is after death ({dtext})")
            for child in dict.fromkeys(val(l).strip() for l in r if lvl(l) == 1 and tag(l) == "CHIL"):
                born, btext = life.get(child, nobody)[:2]
                if not born:
                    continue
                for role, x in spouses:
                    pborn, pbtext, pdied, pdtext, _ev = life[x]
                    if self._not_birth_child(child, fx, role):
                        continue
                    sex = next((val(l).strip() for l in self.idx[x] if lvl(l) == 1 and tag(l) == "SEX"), "")
                    mother = sex == "F" if sex in ("M", "F") else role == "WIFE"
                    word = "mother" if mother else "father"
                    who = f"{child} {self.name(child)}"
                    parent = f"{word} {x} {self.name(x)}"
                    if pborn:
                        youngest, oldest = _age(born, pborn)
                        if oldest < 14:
                            out.append(f"{who}: born {btext} when {parent} (born {pbtext}) was under 14")
                        elif youngest > (50 if mother else 75):
                            out.append(f"{who}: born {btext} when {parent} (born {pbtext}) was over "
                                       f"{50 if mother else 75}")
                    if pdied and born[0] > pdied[1] + (0 if mother else round(10 * YEAR / 12)):
                        out.append(f"{who}: born {btext}, {'' if mother else 'more than 10 months '}after the death "
                                   f"of {parent} ({pdtext})")
        return out

    def write(self, path):
        nl = "\r\n" if self.crlf else "\n"
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(nl.join(self.lines()) + nl)

    def write_changelog(self, path):
        """TSV (or .md table) of every logged change — the skeleton/cross-check for the human
        change log; counts in the prose ('17 people, 29 corrections') come from here."""
        cols = ["kind", "xref", "name", "field", "old", "new", "source", "confidence", "reason"]
        if path.endswith(".md"):
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n")
                for e in self.log:
                    fh.write("| " + " | ".join(str(e[c]).replace("|", "/").replace("\n", " ") for c in cols) + " |\n")
        else:
            with open(path, "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, cols, delimiter="\t")
                w.writeheader()
                w.writerows(self.log)

    def summary(self):
        from collections import Counter
        return dict(Counter(e["kind"] for e in self.log))


def _gdate(d):
    mon = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    d = str(d or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", d)
    if m:
        return f"{int(m.group(3))} {mon[int(m.group(2)) - 1]} {m.group(1)}"
    m = re.fullmatch(r"(\d{4})-(\d{2})", d)
    if m:
        return f"{mon[int(m.group(2)) - 1]} {m.group(1)}"
    return d.upper() if re.match(r"^(ABT|BEF|AFT|BET|EST|CAL|FROM|TO|INT)\b", d.upper()) else d


def apply_findings(g, data, include_disproven=False):
    """Apply findings.json to the tree in place. Returns {finding id: tree xref}."""
    def xr(prefix, ident):
        return ident if re.fullmatch(r"@[^@]+@", str(ident)) else "@" + prefix + re.sub(r"[^A-Za-z0-9_]", "_", str(ident)) + "@"
    for s in data.get("sources", []):
        g.source(s.get("existing_gedcom_id") or xr("S", s["id"]), s.get("title", s["id"]),
                 repo=s.get("repo") if s.get("repo") in g.idx else None,
                 caln=s.get("citation"), url=s.get("url"),
                 note=s.get("repository") if s.get("repository") and s.get("repo") not in g.idx else None)
    sid = {s["id"]: (s.get("existing_gedcom_id") or xr("S", s["id"])) for s in data.get("sources", [])}
    pid = {}
    for p in data.get("people", []):
        ex = p.get("existing_gedcom_id")
        if ex and ex in g.idx:
            pid[p["id"]] = ex
        else:
            x = xr("I", p["id"])
            if x not in g.idx:
                g.add_person(x, p.get("given", ""), p.get("surname", ""), (p.get("sex") or "U")[0].upper(),
                             notes=p.get("notes", []) if not ex else p.get("notes", []) + [f"(id {ex} not found in tree)"],
                             conf=p.get("confidence"))
            pid[p["id"]] = x
    for p in data.get("people", []):
        x = pid[p["id"]]
        if p.get("living"):
            continue
        for e in p.get("events", []):
            conf = (e.get("confidence") or p.get("confidence") or "").lower() or None
            if conf == "disproven" and not include_disproven:
                continue
            cite = []
            for c in e.get("sources", []) or []:
                c = {"id": c} if isinstance(c, str) else c
                if c["id"] in sid:
                    cite.append((sid[c["id"]], c.get("page"), c.get("confidence") or conf))
            t = str(e.get("type", "EVEN")).upper()
            kw = dict(cite=cite, conf=conf, notes=[e["note"]] if e.get("note") else [], reason=e.get("reason"))
            if e.get("date"):
                kw["date"] = _gdate(e["date"])
            if e.get("place"):
                kw["place"] = e["place"]
            if e.get("value") is not None and t in ("OCCU", "RESI", "EVEN", "EDUC", "RELI", "TITL"):
                kw["value"] = e["value"]
                # several occupations: add, don't overwrite, unless the finding says it corrects one
                heads = [l for l in g.rec(x) if l == f"1 {t}" or l.startswith(f"1 {t} ")]
                match = [k for k, l in enumerate(heads) if norm(val(l)) == norm(e["value"])]
                kw["nth"] = match[0] if match else (0 if e.get("replaces") else len(heads))
            g.set_event(x, t, **kw)
    for f in data.get("families", []):
        ex = f.get("existing_gedcom_id")
        if ex and ex in g.idx:
            fx = ex
            if f.get("husband"):
                g.link_spouse(fx, "HUSB", pid[f["husband"]])
            if f.get("wife"):
                g.link_spouse(fx, "WIFE", pid[f["wife"]])
            for c in f.get("children", []):
                g.link_child(fx, pid[c], replace_famc=bool(f.get("replace_famc")))
        else:
            fx = xr("F", f["id"])
            if fx not in g.idx:
                g.add_family(fx, husb=pid.get(f.get("husband")), wife=pid.get(f.get("wife")),
                             children=[pid[c] for c in f.get("children", [])], replace_famc=bool(f.get("replace_famc")))
        for e in f.get("events", []):
            conf = (e.get("confidence") or f.get("confidence") or "").lower() or None
            if conf == "disproven" and not include_disproven:
                continue
            cite = [(sid[c if isinstance(c, str) else c["id"]], None if isinstance(c, str) else c.get("page"), conf)
                    for c in e.get("sources", []) or [] if (c if isinstance(c, str) else c["id"]) in sid]
            kw = dict(cite=cite, conf=conf, notes=[e["note"]] if e.get("note") else [])
            if e.get("date"):
                kw["date"] = _gdate(e["date"])
            if e.get("place"):
                kw["place"] = e["place"]
            g.set_event(fx, str(e.get("type", "MARR")).upper(), **kw)
    return pid


def print_warnings(warnings, show_all=False):
    for x in warnings if show_all else warnings[:50]:
        print("   warning:", x)
    if len(warnings) > 50 and not show_all:
        print(f"   ... and {len(warnings) - 50} more (--all-warnings shows them)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gedcom")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--all-warnings", action="store_true", help="print every warning, not only the first 50")
    ap.add_argument("--find", nargs="+", metavar="FRAGMENT", help="name fragments, all must match")
    ap.add_argument("--apply", metavar="FINDINGS_JSON", help="apply findings.json to the tree in place")
    ap.add_argument("-o", "--output", help="output GEDCOM for --apply (default <tree>_b.ged)")
    ap.add_argument("--changelog", help="change list for --apply (.tsv or .md)")
    ap.add_argument("--lang", default="pl", choices=["pl", "en"], help="labels of the old-value/confidence notes")
    ap.add_argument("--head-note", help="note added to HEAD with --apply")
    a = ap.parse_args(argv)
    g = Ged(a.gedcom, lang=a.lang)
    if a.apply:
        import json
        data = json.load(open(a.apply, encoding="utf-8"))
        apply_findings(g, data)
        out = a.output or re.sub(r"\.ged$", "", a.gedcom) + "_b.ged"
        if a.head_note:
            g.mark_head(a.head_note, file=out.rsplit("/", 1)[-1])
        e = g.validate()
        g.write(out)
        if a.changelog:
            g.write_changelog(a.changelog)
        print(f"Wrote {out}: {g.summary()} — {len(e)} problems")
        w = g.warnings()
        for x in e[:30]:
            print("  ", x)
        print_warnings(w, a.all_warnings)
        return 1 if e else 0
    if a.find:
        for x, n, b, d in g.find(*a.find):
            print(f"{x}\t{n}\tb. {b}\td. {d}")
    if a.validate or not a.find:
        e = g.validate()
        kinds = {}
        for r in g.recs:
            k = r[0].split()[-1]
            kinds[k] = kinds.get(k, 0) + 1
        w = g.warnings()
        print(f"{kinds} — {len(e)} problems, {len(w)} warnings")
        for x in e[:50]:
            print("  ", x)
        print_warnings(w, a.all_warnings)
        return 1 if e else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
