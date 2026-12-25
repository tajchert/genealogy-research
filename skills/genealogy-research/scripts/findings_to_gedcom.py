#!/usr/bin/env python3
"""Convert findings.json (see references/findings-schema.md) into GEDCOM 5.5.1.

Modes:
  findings_to_gedcom.py findings.json --check
      validate only (ids, references, confidence values, event types, living people)
  findings_to_gedcom.py findings.json -o new.ged [--base user_tree.ged]
      a findings-only GEDCOM; with --base, people/families that carry existing_gedcom_id reuse the
      user's xref and _UID so genealogy programs can match them instead of duplicating
  findings_to_gedcom.py findings.json -o merged.ged --merge user_tree.ged
      the user's whole tree with the findings merged in: new events/notes appended to existing people,
      new people/families/sources added, FAMC/FAMS links created.
      --merge only APPENDS: a corrected birth date becomes a second BIRT. To CORRECT the user's tree in
      place (old values kept as notes, change log), use:  gedcom_patch.py tree.ged --apply findings.json

Other options: --privacy family|public (default family: living people = name + birth year;
public: living people omitted), --include-disproven (default: disproven facts are left out).

Per-fact confidence -> citation QUAY: proven 3, almost_certain/probable 2, lead/user_tree 1, disproven 0.
Record participants with a person id become ASSO links (godparent, witness, declarant...).
Stdlib only.
"""
import argparse
import json
import re
import sys
from datetime import date

MON = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
QUAY = {"proven": 3, "almost_certain": 2, "probable": 2, "lead": 1, "possible": 1, "user_tree": 1, "disproven": 0}
CONF = set(QUAY)
EVENTS = {"BIRT", "CHR", "BAPM", "DEAT", "BURI", "MARR", "DIV", "RESI", "OCCU", "EMIG", "IMMI",
          "CENS", "NATU", "MILI", "EVEN", "EDUC", "RELI", "TITL"}
VALUE_EVENTS = {"OCCU", "EVEN", "RESI", "EDUC", "RELI", "TITL"}
PRINCIPAL_ROLES = {"child", "groom", "bride", "deceased", "principal", "spouse"}
ASSO_ROLES = {"godparent", "witness", "declarant", "informant", "priest", "other", "father", "mother"}


def gdate(d):
    if not d:
        return ""
    d = str(d).strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", d)
    if m:
        return f"{int(m.group(3))} {MON[int(m.group(2)) - 1]} {m.group(1)}"
    m = re.fullmatch(r"(\d{4})-(\d{2})", d)
    if m:
        return f"{MON[int(m.group(2)) - 1]} {m.group(1)}"
    return d.upper() if re.match(r"^(ABT|BEF|AFT|BET|EST|CAL|FROM|TO|INT|\d)", d.upper()) else d


def year_of(d):
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", str(d or ""))
    return m.group(1) if m else ""


def clean_xref(prefix, ident):
    if re.fullmatch(r"@[^@]+@", str(ident)):
        return str(ident)
    return f"@{prefix}{re.sub(r'[^A-Za-z0-9_]', '_', str(ident))}@"


def emit_text(lines, level, tag, text):
    parts = str(text).split("\n")
    first = True
    for part in parts:
        chunks = [part[i:i + 200] for i in range(0, len(part), 200)] or [""]
        for j, ch in enumerate(chunks):
            if first:
                lines.append(f"{level} {tag} {ch}".rstrip())
                first = False
            elif j == 0:
                lines.append(f"{level + 1} CONT {ch}".rstrip())
            else:
                lines.append(f"{level + 1} CONC {ch}")


# ------------------------------------------------------------------ validation
def validate(data):
    errors, warnings = [], []
    pids = [p.get("id") for p in data.get("people", [])]
    fids = [f.get("id") for f in data.get("families", [])]
    sids = [s.get("id") for s in data.get("sources", [])]
    for kind, ids in (("person", pids), ("family", fids), ("source", sids)):
        seen = set()
        for i in ids:
            if not i:
                errors.append(f"{kind} without id")
            elif i in seen:
                errors.append(f"duplicate {kind} id {i}")
            seen.add(i)
    P, S = set(pids), set(sids)

    def check_sources(where, srcs):
        for s in srcs or []:
            sid = s if isinstance(s, str) else s.get("id")
            if sid not in S:
                errors.append(f"{where}: unknown source {sid}")

    def check_events(where, evs):
        for e in evs or []:
            t = str(e.get("type", "")).upper()
            if t not in EVENTS:
                warnings.append(f"{where}: unusual event type {t}")
            c = e.get("confidence")
            if c and c not in CONF:
                errors.append(f"{where}: confidence '{c}' not in {sorted(CONF)}")
            check_sources(where, e.get("sources"))

    for p in data.get("people", []):
        check_events(f"person {p.get('id')}", p.get("events"))
        if p.get("living") and p.get("events"):
            warnings.append(f"person {p.get('id')} is living: only name and birth year will be exported")
        if not p.get("given") and not p.get("surname"):
            warnings.append(f"person {p.get('id')} has no name")
    for f in data.get("families", []):
        for r in [f.get("husband"), f.get("wife"), *f.get("children", [])]:
            if r and r not in P:
                errors.append(f"family {f.get('id')}: unknown person {r}")
        check_events(f"family {f.get('id')}", f.get("events"))
        if f.get("confidence") and f["confidence"] not in CONF:
            errors.append(f"family {f.get('id')}: bad confidence {f['confidence']}")
    for r in data.get("records", []):
        if r.get("source") and r["source"] not in S:
            errors.append(f"record {r.get('id')}: unknown source {r['source']}")
        for x in r.get("people", []):
            if x.get("person") and x["person"] not in P:
                errors.append(f"record {r.get('id')}: unknown person {x['person']}")
    for a in data.get("assumptions", []):
        if a.get("confidence") and a["confidence"] not in CONF:
            errors.append(f"assumption '{a.get('text', '')[:40]}': bad confidence")
    return errors, warnings


# ------------------------------------------------------------------ base GEDCOM
def read_base(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    blocks, order, head, trailer = {}, [], [], []
    cur = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith("0 "):
            m = re.match(r"0 (@[^@]+@) (\w+)", line)
            if m:
                cur = m.group(1)
                blocks[cur] = {"type": m.group(2), "lines": [line]}
                order.append(cur)
            elif line.startswith("0 TRLR"):
                cur = "TRLR"
            else:
                cur = "HEAD"
                head.append(line)
            continue
        if cur in blocks:
            blocks[cur]["lines"].append(line)
        elif cur == "HEAD":
            head.append(line)
    return head, blocks, order


def uid_of(block):
    for l in block["lines"]:
        m = re.match(r"1 _UID (\S+)", l)
        if m:
            return m.group(1)
    return None


# ------------------------------------------------------------------ emitting
class Emitter:
    def __init__(self, data, args, base_blocks=None):
        self.d, self.a = data, args
        self.base = base_blocks or {}
        self.pid = {}
        for p in data.get("people", []):
            ex = p.get("existing_gedcom_id")
            self.pid[p["id"]] = ex if (ex and (not self.base or ex in self.base)) else clean_xref("I", p["id"])
        self.fid = {}
        for f in data.get("families", []):
            ex = f.get("existing_gedcom_id")
            self.fid[f["id"]] = ex if (ex and (not self.base or ex in self.base)) else clean_xref("F", f["id"])
        self.living = {p["id"] for p in data.get("people", []) if p.get("living")}
        self.public = args.privacy == "public"

    def cite(self, lines, level, srcs, confidence):
        for s in srcs or []:
            s = {"id": s} if isinstance(s, str) else s
            lines.append(f"{level} SOUR {clean_xref('S', s['id'])}")
            if s.get("page"):
                emit_text(lines, level + 1, "PAGE", s["page"])
            q = QUAY.get((s.get("confidence") or confidence or "").lower())
            if q is not None:
                lines.append(f"{level + 1} QUAY {q}")

    def event(self, lines, ev, default_conf):
        conf = (ev.get("confidence") or default_conf or "").lower()
        if conf == "disproven" and not self.a.include_disproven:
            return
        t = str(ev.get("type", "EVEN")).upper()
        lines.append(f"1 {t} {ev['value']}" if (t in VALUE_EVENTS and ev.get("value")) else f"1 {t}")
        if t == "EVEN" and ev.get("label"):
            lines.append(f"2 TYPE {ev['label']}")
        if ev.get("date"):
            lines.append(f"2 DATE {gdate(ev['date'])}")
        if ev.get("place"):
            lines.append(f"2 PLAC {ev['place']}")
        note = ev.get("note") or ""
        if conf:
            note = (note + "\n" if note else "") + f"Confidence: {conf}"
        if note:
            emit_text(lines, 2, "NOTE", note)
        self.cite(lines, 2, ev.get("sources"), conf)

    def person_body(self, p, include_name=True):
        """Lines (level >= 1) for a person; used for new INDI records or appended to existing ones."""
        L = []
        living = p["id"] in self.living
        if include_name:
            given, surname = p.get("given", ""), p.get("surname", "")
            L.append(f"1 NAME {given} /{surname}/".strip())
            if given:
                L.append(f"2 GIVN {given}")
            if surname:
                L.append(f"2 SURN {surname}")
            if p.get("sex"):
                L.append(f"1 SEX {p['sex'][0].upper()}")
        if living:
            by = next((year_of(e.get("date")) for e in p.get("events", []) if str(e.get("type")).upper() in ("BIRT", "CHR")), "")
            if by and include_name:
                L += ["1 BIRT", f"2 DATE {by}"]
            L.append("1 RESN privacy")
            return L
        for alt in p.get("alt_names", []):
            L += [f"1 NAME {alt}", "2 TYPE aka"]
        for ev in p.get("events", []):
            self.event(L, ev, p.get("confidence"))
        for n in p.get("notes", []):
            emit_text(L, 1, "NOTE", n)
        if p.get("confidence"):
            emit_text(L, 1, "NOTE", f"Research confidence (person): {p['confidence']}")
        # ASSO links and unlinked participants from records
        for r in self.d.get("records", []):
            parts = r.get("people", [])
            if not any(x.get("person") == p["id"] and x.get("role") in PRINCIPAL_ROLES for x in parts):
                continue
            label = f"{r.get('type', '')} {r.get('date', '')} act {r.get('act', '')}".strip()
            unlinked = []
            for x in parts:
                if x.get("person") == p["id"]:
                    continue
                role = x.get("role", "other")
                if role not in ASSO_ROLES:
                    continue
                if x.get("person") and x["person"] in self.pid and not (self.public and x["person"] in self.living):
                    L.append(f"1 ASSO {self.pid[x['person']]}")
                    L.append(f"2 RELA {role.capitalize()} ({label})")
                elif x.get("name") and role not in ("father", "mother"):
                    bits = [x["name"]] + ([f"{x['age']}"] if x.get("age") else []) + ([x["note"]] if x.get("note") else [])
                    unlinked.append(f"{role}: {', '.join(bits)}")
            if unlinked:
                emit_text(L, 1, "NOTE", f"{label} — " + "; ".join(unlinked))
        return L

    def family_body(self, f):
        L = []
        if f.get("husband") and not (self.public and f["husband"] in self.living):
            L.append(f"1 HUSB {self.pid[f['husband']]}")
        if f.get("wife") and not (self.public and f["wife"] in self.living):
            L.append(f"1 WIFE {self.pid[f['wife']]}")
        for c in f.get("children", []):
            if not (self.public and c in self.living):
                L.append(f"1 CHIL {self.pid[c]}")
        if not any(x in self.living for x in [f.get("husband"), f.get("wife")]):
            for ev in f.get("events", []):
                self.event(L, ev, f.get("confidence"))
        return L

    def source_record(self, s):
        L = [f"0 {clean_xref('S', s['id'])} SOUR"]
        emit_text(L, 1, "TITL", s.get("title", s["id"]))
        if s.get("author"):
            emit_text(L, 1, "AUTH", s["author"])
        if s.get("repository"):
            emit_text(L, 1, "PUBL", s["repository"])
        if s.get("citation"):
            emit_text(L, 1, "TEXT", s["citation"])
        if s.get("url"):
            emit_text(L, 1, "NOTE", s["url"])
        return L

    def links(self):
        famc, fams = {}, {}
        for f in self.d.get("families", []):
            for c in f.get("children", []):
                famc.setdefault(c, []).append(self.fid[f["id"]])
            for role in ("husband", "wife"):
                if f.get(role):
                    fams.setdefault(f[role], []).append(self.fid[f["id"]])
        return famc, fams

    def header(self):
        return ["0 HEAD", "1 SOUR genealogy-research", "2 NAME findings_to_gedcom.py",
                "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8",
                f"1 DATE {gdate(date.today().isoformat())}", "1 SUBM @SUBM1@",
                "0 @SUBM1@ SUBM", f"1 NAME {self.d.get('meta', {}).get('submitter') or self.d.get('submitter') or 'Researcher'}"]

    def standalone(self):
        out = self.header()
        famc, fams = self.links()
        for p in self.d.get("people", []):
            if self.public and p["id"] in self.living:
                continue
            x = self.pid[p["id"]]
            out.append(f"0 {x} INDI")
            out += self.person_body(p)
            if x in self.base:
                u = uid_of(self.base[x])
                if u:
                    out.append(f"1 _UID {u}")
                out.append(f"1 REFN {x.strip('@')}")
                out.append("2 TYPE user tree id")
            for f in famc.get(p["id"], []):
                out.append(f"1 FAMC {f}")
            for f in fams.get(p["id"], []):
                out.append(f"1 FAMS {f}")
        for f in self.d.get("families", []):
            out.append(f"0 {self.fid[f['id']]} FAM")
            out += self.family_body(f)
        for s in self.d.get("sources", []):
            out += self.source_record(s)
        out.append("0 TRLR")
        return out

    def merged(self, head, order):
        famc, fams = self.links()
        blocks = {k: {"type": v["type"], "lines": list(v["lines"])} for k, v in self.base.items()}
        new_records = []
        for p in self.d.get("people", []):
            x = self.pid[p["id"]]
            if x in blocks:
                existing = "\n".join(blocks[x]["lines"])
                for ev in p.get("events", []):
                    t = str(ev.get("type", "")).upper()
                    if t in ("BIRT", "CHR", "DEAT", "BURI") and re.search(rf"^1 {t}\b", existing, re.M):
                        print(f"warning: {x} already has {t}; --merge appends a second one — use gedcom_patch.py --apply to correct in place",
                              file=sys.stderr)
                add = self.person_body(p, include_name=False)
                add += [f"1 FAMC {f}" for f in famc.get(p["id"], []) if f"1 FAMC {f}" not in existing]
                add += [f"1 FAMS {f}" for f in fams.get(p["id"], []) if f"1 FAMS {f}" not in existing]
                blocks[x]["lines"] += add
            else:
                if self.public and p["id"] in self.living:
                    continue
                rec = [f"0 {x} INDI"] + self.person_body(p)
                rec += [f"1 FAMC {f}" for f in famc.get(p["id"], [])]
                rec += [f"1 FAMS {f}" for f in fams.get(p["id"], [])]
                new_records.append(rec)
        for f in self.d.get("families", []):
            x = self.fid[f["id"]]
            body = self.family_body(f)
            if x in blocks:
                existing = "\n".join(blocks[x]["lines"])
                blocks[x]["lines"] += [l for l in body if not (l.split(" ", 2)[1] in ("HUSB", "WIFE", "CHIL") and l in existing)]
            else:
                new_records.append([f"0 {x} FAM"] + body)
        for s in self.d.get("sources", []):
            x = clean_xref("S", s["id"])
            if x not in blocks:
                new_records.append(self.source_record(s))
        out = head[:] if head else self.header()
        for k in order:
            out += blocks[k]["lines"]
        for rec in new_records:
            out += rec
        out.append("0 TRLR")
        return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file")
    ap.add_argument("-o", "--output", default="findings.ged")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--base", help="user's GEDCOM: reuse xrefs/_UIDs for existing_gedcom_id")
    ap.add_argument("--merge", help="user's GEDCOM: write the whole tree with findings merged in")
    ap.add_argument("--privacy", choices=["family", "public"], default="family")
    ap.add_argument("--include-disproven", action="store_true")
    a = ap.parse_args(argv)
    data = json.load(open(a.json_file, encoding="utf-8"))
    errors, warnings = validate(data)
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    for e in errors:
        print("ERROR:", e, file=sys.stderr)
    if a.check:
        print(f"{len(errors)} errors, {len(warnings)} warnings")
        return 1 if errors else 0
    if errors:
        print("Fix the errors above (or run --check).", file=sys.stderr)
        return 1
    base_path = a.merge or a.base
    head, blocks, order = read_base(base_path) if base_path else ([], {}, [])
    em = Emitter(data, a, blocks)
    if a.base or a.merge:
        missing = [p["existing_gedcom_id"] for p in data.get("people", []) if p.get("existing_gedcom_id") and p["existing_gedcom_id"] not in blocks]
        if missing:
            print(f"warning: existing_gedcom_id not found in base: {missing}", file=sys.stderr)
    lines = em.merged(head, order) if a.merge else em.standalone()
    with open(a.output, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    n_p, n_f = len(data.get("people", [])), len(data.get("families", []))
    mode = "merged into " + a.merge if a.merge else ("linked to " + a.base if a.base else "standalone")
    print(f"Wrote {a.output} ({mode}): {n_p} people, {n_f} families, {len(data.get('sources', []))} sources, privacy={a.privacy}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
