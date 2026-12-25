#!/usr/bin/env python3
"""Search Polish digital libraries (biblioteki cyfrowe): old books, newspapers, address books, yearbooks, archives.

Subcommands (each has --help):
  libraries   which libraries exist, what they hold, how they can be searched
  search      one query in many libraries at once: descriptions and scanned text
  batch       a file of searches, one after the other; can be stopped and continued
  item        title, date and files of one or more objects
  text        the text of one object with scan numbers, or only the passages with a word
  page        a full-size picture of a page
  check       is each library reachable now, and does the registry still say the truth

Examples:
  library_search.py libraries --region śląskie --min-genealogy 2
  library_search.py search Kowalski --years 1900-1939
  library_search.py search --name "Jan Kowalski" --place Siedlce --type newspaper --fetch-text 3
  library_search.py search '"księga adresowa" (Radom OR Kielce)' --type book --metadata-only
  library_search.py search Kowalski --libraries jagiellonska,kpbc --findings findings.json
  library_search.py item jagiellonska 171316
  library_search.py text jagiellonska 171316 --find 'Kowalski|Kowalska'
  library_search.py page jagiellonska 171316 2
  library_search.py check sbc kpbc
  library_search.py batch queries.tsv results        each line: name<TAB>--name "Jan Kowalski" --place Radom

QUERY takes words (all must occur), "phrases", (a OR b), -word, Kowalsk* and "a b"~5 (words close together).
Libraries closed by robots.txt, a bot wall, a login or a broken certificate are never forced: you get the link.
What could not be searched is always listed, so "no hits" is never mistaken for "nothing exists".
Exit code 0 if anything ran, 1 if nothing could. Standard library only.
"""
import argparse
import collections
import contextlib
import datetime
import io
import json
import os
import queue
import re
import shlex
import sys
import threading
import time
import urllib.parse
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dlibra_client as client  # noqa: E402
import object_pages  # noqa: E402
import portal_common as pc  # noqa: E402
import registry  # noqa: E402

PORTALS = ("dlibra", "fbc_index", "polona", "ia_texts", "crispa", "bibliotekanauki", "bn_bibs")
DEFAULT_PORTALS = ("dlibra", "fbc_index", "polona")
OWN_PORTAL = {"polona": "polona", "crispa": "crispa", "bibliotekanauki": "bibliotekanauki", "fbc": "fbc_index"}
TEXT_ONLY = dict.fromkeys(("ia_texts", "crispa", "polona"), "searches scanned text, not descriptions")
UNSTEMMED = ("ia_texts",)        # needs the declined forms spelled out
PRESS = {"newspaper", "periodical"}
CHECKED = {"dlibra5": 45, "dlibra6": 200, "dlibra7": 500}    # hits the client reads when it must apply a filter itself
CHECK_WORKERS, CHECK_DEADLINE = 40, 55
DROP_AFTER = 3                   # batch: failures in a row after which a library is left alone


# ------------------------------------------------------------------ query

def parse_query(text):
    """'"Jan Kowalski" (Radom OR Kielce) -Nowak "a b"~5' -> dict of portal_common.Query fields."""
    out = {"all": [], "any": [], "phrases": [], "exclude": [], "near": []}
    tokens = re.findall(r'-?"[^"]*"(?:~\d+)?|\(|\)|[^\s()"]+', text or "")
    group, depth, neg, join = [], 0, False, False

    def flush():
        if len(group) > 1:
            out["any"].append(list(group))
        elif group:
            _put(out, group[0])
        group.clear()
    for t in tokens:
        if t == "(":
            flush()
            depth += 1
        elif t == ")":
            flush()
            depth, join = max(0, depth - 1), False
        elif t in ("OR", "|"):
            join = True
        elif t in ("AND", "+"):
            join = False
        elif t == "NOT":
            neg = True
        elif neg or (t.startswith("-") and len(t) > 1):
            out["exclude"].append(t.lstrip("-").strip('"'))
            neg = False
        else:
            if not join:
                flush()
            group.append(t)
            join = False
    flush()
    if depth or join:
        raise ValueError(f"unfinished group or OR in the query {text!r}")
    out["any"] = [[re.sub(r'^"|"(~\d+)?$', "", t) for t in g] for g in out["any"]]
    return out


def _put(out, t):
    m = re.fullmatch(r'"([^"]*)"(?:~(\d+))?', t)
    if not m:
        out["all"].append(t)
    elif m.group(2):
        out["near"].append((m.group(1).split(), int(m.group(2))))
    elif m.group(1).strip():
        out["phrases"].append(m.group(1).strip())


def _csv(values):
    return [x.strip() for v in values or [] for x in v.split(",") if x.strip()]


def build_query(a, portal=None):
    """The search as a portal_common.Query. A name is written the way this portal matches best."""
    f = parse_query(a.query)
    f["all"] += _csv(a.all)
    f["any"] += [_csv([g]) for g in a.any or [] if _csv([g])]
    f["phrases"] += a.phrase or []
    f["exclude"] += _csv(getattr(a, "not"))
    if a.near:
        f["near"].append((a.near.split(), a.distance))
    if a.name:
        parts = a.name.split()
        if len(parts) < 2:
            f["all"].append(a.name)
        elif portal in UNSTEMMED:
            surs, givens = client.name_forms(a.name)
            f["any"].append(list(dict.fromkeys(x for g, s in zip(givens, surs) for x in (f"{g} {s}", f"{s} {g}"))))
        elif portal in (None, "dlibra", "fbc_index"):        # either order, middle names allowed; endings are stemmed
            f["near"].append(([parts[0], parts[-1]], 3))
        else:
            f["phrases"].append(f"{parts[0]} {parts[-1]}")
    lo, hi = pc.parse_years(a.years) or (None, None)
    return pc.Query(**f, fuzzy=a.fuzzy, date_from=a.date_from or str(lo or ""), date_to=a.date_to or str(hi or ""),
                    titles=a.title or [], pub_place=a.pub_place or "", language=a.lang or "", sort=a.sort,
                    place=a.place or "")


def plain_words(a, near=False):
    """Short text for the log, and with near=True for the links a person opens: the name's words close together."""
    name = a.name and (f'"{a.name.split()[0]} {a.name.split()[-1]}"~3' if near and " " in a.name.strip() else a.name)
    words = name or a.query or " ".join(_csv(a.all) + (a.phrase or []) + _csv(a.any)[:1] + ([a.near] if a.near else []))
    if a.place and a.place.lower() not in words.lower():
        words += " " + a.place
    return words.strip()


# ------------------------------------------------------------------ which libraries, which portals

def skipped_ids(a):
    """Ids of --skip-libraries; a merged library stands for the one that took it over. ValueError if unknown."""
    ids = _csv([a.skip_libraries]) if a.skip_libraries else []
    if "all" in ids:
        raise ValueError("--skip-libraries needs library ids, not all")
    return [r["id"] for r in registry.select(",".join(ids))] if ids else []


def choose(a, robots):
    """(libraries for the dlibra portal, FBC provider names or None, portal ids, [(row, reason)] to open by hand)."""
    narrowed = bool(a.libraries not in (None, "", "all") or a.region or a.content)
    rows = registry.select(a.libraries, region=a.region, content=a.content, min_genealogy=1, usable=False)
    skip = skipped_ids(a)
    rows = [r for r in rows if r["id"] not in skip]
    if not rows:
        raise ValueError("no library in the registry fits --libraries / --skip-libraries / --region / --content")
    named = a.libraries not in (None, "", "all")
    dl, by_hand, own = [], [], []
    for r in rows:
        ok = registry.is_usable(r) or (robots == "ignore" and r.get("status") in registry.USABLE + ("robots_closed",))
        if OWN_PORTAL.get(r["id"]):
            own.append(OWN_PORTAL[r["id"]])
        elif r.get("platform", "").startswith("dlibra") and ok:
            dl.append(r)
        elif named or r.get("status") not in ("dead", "merged"):
            why = "" if ok else registry.why_unusable(r)
            by_hand.append((r, why or "no script for this site"))
    if a.portals:
        want = list(PORTALS) if a.portals == "all" else [p.strip() for p in a.portals.split(",") if p.strip()]
        bad = [p for p in want if p not in PORTALS]
        if bad:
            raise ValueError(f"unknown portal(s) {', '.join(bad)}; use {', '.join(PORTALS)}")
    elif narrowed:
        want = ["dlibra", "fbc_index"] + (own if named else [])
    else:
        want = list(DEFAULT_PORTALS)
    want = [p for p in want if p not in [OWN_PORTAL.get(i) for i in skip]]
    providers = list(dict.fromkeys(r["fbc_provider"] for r in rows if r.get("fbc_provider"))) if narrowed else None
    if narrowed and not dl and "dlibra" in want:
        want.remove("dlibra")
    if providers == [] and "fbc_index" in want and not a.portals and "fbc_index" not in own:
        want.remove("fbc_index")
    if "fbc_index" in own and named:
        providers = None
    return dl, providers, list(dict.fromkeys(want)), by_hand


def _types(a):
    ts = _csv([a.type]) if a.type else []
    bad = [t for t in ts if t not in client.TYPES]
    if bad:
        raise ValueError(f"unknown type(s) {', '.join(bad)}; use {', '.join(client.TYPES)}")
    return ts


def polona_plan(mod, types):
    """Arguments of Polona's scanned-text searches: one for the press, one for books and everything else."""
    out, rest = [], [t for t in types if t not in PRESS]
    if not types or len(rest) < len(types):
        out.append({"mode": "newspaper"})
    if "library" in mod.PORTAL.get("kinds", []) and (rest or not types):
        out.append({"mode": "library", "types": rest or None})
    return out


def explain(pid, mod, q, types, dl, providers):
    for args in mod.plan or [None]:
        c = mod.module.compile_query(q, **args) if args else pc.compile_for(mod, q, "newspaper")
        print(f"== {pid}" + (f" ({args['mode']})" if args else "") + f"\n   query:  {c['query']}")
        for k in ("params", "body"):
            if c.get(k):
                print(f"   {k + ':':7} {json.dumps(c[k], ensure_ascii=False)}")
        if types and not args:
            used = client._want_types(types) if pid == "dlibra" else types
            print("   type:   " + (", ".join(t for t in client.TYPES if t in used) + " (as the library names them)"
                                   if pc._accepts(mod.module.search, "types") else "filter not applied here"))
        if c["unsupported"]:
            print(f"   checked on the hits or not applied: {', '.join(c['unsupported'])}")
        print(f"   manual: {c['url']}")
    if pid == "dlibra":
        print(f"   {len(dl)} libraries: {', '.join(r['id'] for r in dl)}")
    if pid == "fbc_index" and providers:
        print(f"   only: {'; '.join(providers)}")


def wrap(mod, a, types, dl, providers, report):
    """The adapter as run_portals() expects it, with this run's libraries, types and limits filled in."""
    pid = mod.PORTAL["id"]
    plan = polona_plan(mod, types) if pid == "polona" else []

    def compile_query(q, mode=None):
        """The request the user can repeat by hand: for Polona the first of its searches."""
        return mod.compile_query(q, **plan[0]) if plan else pc.compile_for(mod, q, mode)

    def call(http, query, mode=None, **kw):
        extra = {}
        if types and pc._accepts(mod.search, "types"):
            extra["types"] = types
        elif types:
            http.note("type filter not applied")
        if pid == "dlibra":
            extra.update(libraries=[r["id"] for r in dl], fulltext=not a.metadata_only, report=report,
                         per_library=a.per_library or (a.limit if len(dl) == 1 else 5))
        elif pid == "fbc_index" and providers:
            extra["providers"] = providers
        if mode and pc._accepts(mod.search, "mode"):
            extra["mode"] = mode
        return mod.search(http, query, **kw, **extra)

    def polona(http, query, **kw):
        lists = [mod.search(http, query, **p, **kw) for p in plan]
        if "library" not in mod.PORTAL.get("kinds", []) and (not types or set(types) - PRESS):
            http.note("books, maps and other non-periodicals were not searched")
        return [x[n] for n in range(max(map(len, lists), default=0)) for x in lists if n < len(x)]

    def search(http, query, *, years=None, place=None, limit=20, q=None):
        kw = {"years": years, "place": place, "limit": limit}
        if q is not None:
            kw["q"] = q
        return polona(http, query, **kw) if pid == "polona" else call(http, query, **kw)
    return SimpleNamespace(PORTAL=mod.PORTAL, compile_query=compile_query, search=search, plan=plan, module=mod,
                           fetch_text=getattr(mod, "fetch_text", None))


# ------------------------------------------------------------------ search

def _reason(e):
    if isinstance(e, pc.WallError):
        return "robots.txt" if "robots.txt" in str(e) else "bot wall"
    if "CERTIFICATE_VERIFY" in str(e):
        return "certificate error"
    if getattr(e, "slow", False):
        return "no answer in time"
    return re.sub(r":? https?://\S+", "", str(e))[:80] or type(e).__name__


def link(row, words):
    if row.get("query_url") or row.get("platform", "").startswith("dlibra"):
        url = row.get("query_url") or client.base_url(row) + "/dlibra/results?q={q}&action=SimpleSearchAction&type=-6&p=0"
        if not row.get("platform", "").startswith("dlibra"):
            words = re.sub(r'"([^"]*)"~\d+', r"\1", words)         # other sites don't know "a b"~3
        return url.replace("{q}", urllib.parse.quote(words))
    return row.get("url") or "(no address)"


def split_minor(by_hand, a):
    """(rows worth a line each, one line about the others). Libraries of little use are counted, never left out silently."""
    named = a.libraries not in (None, "", "all")
    main = [x for x in by_hand if named or (x[0].get("genealogy") or 0) >= 2]
    n = len(by_hand) - len(main)
    if not n:
        return main, ""
    same = "".join(f" --{k} {v}" for k, v in (("region", a.region), ("content", a.content)) if v)
    return main, f"{n} more of little use for genealogy, not searched either (list: library_search.py libraries --by-hand{same})"


def outcome(report, statuses, by_hand, words, hits=(), filters=()):
    """(lines to print, [(what, why, link)] not searched)."""
    lines, missed = [], []
    if report:
        rows = {r["id"]: r for r in report["rows"]}
        totals = report["totals"]
        lines.append(f"dLibra libraries: {len(report['hits'])} of {len(rows)} answered")
        listed = collections.Counter(h.extra.get("library") for h in hits)
        # dLibra 6 and 7 filter by title themselves
        own = {i: [f for f in filters if f != "title" or rows[i]["platform"] == "dlibra5"] for i in totals}
        first = [i for i, n in totals.items() if own[i] and not report["hits"][i]
                 and (n is None or n > CHECKED.get(rows[i]["platform"], 45))]
        for i, n in sorted(totals.items(), key=lambda x: (-(x[1] or 0), x[0])):
            if report["hits"][i]:
                loose = " before the filters" if any(h.extra.get("total_unfiltered") for h in report["hits"][i]) else ""
                if any(h.extra.get("date_from_title") for h in report["hits"][i]):
                    loose += " + some dated only by the title"
                count = "no count given" if n is None else f"{n} matches{loose}"
                lines.append(f"  {i:22} {count}, {listed[i]} listed → {link(rows[i], words)}")
        none = sorted(i for i, n in totals.items() if not report["hits"][i] and i not in first)
        if none:
            lines.append("  no matches: " + ", ".join(none))
        missed += [(i, f"can't filter by {' or '.join(own[i])}: only the first {CHECKED.get(rows[i]['platform'], 45)} "
                    f"of {totals[i] or 'its'} matches checked, none fits", link(rows[i], words)) for i in first]
        missed += [(i, _reason(e), link(rows[i], words)) for i, e in report["errors"].items()]
        missed += [(i, "no answer in time", link(rows[i], words)) for i in report["slow"]]
        missed += [(r["id"], registry.why_unusable(r), link(r, words)) for r in report["closed"]]
    for pid, st in statuses.items():
        if pid == "dlibra" and report and report["rows"]:
            continue
        if st["state"] in ("ok", "none"):
            lines.append(f"{pid}: {st['msg']}")
        else:
            why = {"wall": "wall", "skipped": st["msg"].split(" → ")[0]}.get(st["state"], st["msg"].split(" → ")[0])
            missed.append((pid, why, st["msg"].split(" → ")[-1] if " → " in st["msg"] else st["url"]))
    missed += [(r["id"], why, link(r, words)) for r, why in by_hand]
    return lines, missed


REST = "; rest no answer"        # end of a cell: some of the requests of this query got no answer


def cells(report, statuses, missed, limit):
    """({library or portal id: hits as text | none | part | no answer | not asked}, ids where asking again is useless).
    Hits and part can end in REST."""
    out, stop = {}, set()
    if report:
        for i, n in report["totals"].items():
            hits = report["hits"][i]
            loose = n is None or any(h.extra.get("total_unfiltered") for h in hits)
            out[i] = (f"{len(hits)}+" if loose else str(n)) if hits else "none"
        out.update({r["id"]: "no answer" for r in report["rows"] if r["id"] not in out})
        stop = {i for i, e in report["errors"].items()
                if isinstance(e, pc.WallError) or _reason(e) == "certificate error"}
    for pid, st in statuses.items():
        if pid == "dlibra" and report and report["rows"]:
            continue
        if st["state"] in ("ok", "none"):
            out[pid] = f"{st['n']}{'+' if st['n'] >= limit else ''}" if st["n"] else "part" if st["partial"] else "none"
            if any(p.startswith("not asked successfully") for p in st["partial"]):
                out[pid] += REST
        elif st["state"] == "skipped" or any(c.get("refused") for c in st["sent"].values()):
            out[pid] = "not asked"
        else:
            out[pid] = "no answer"
            if st["state"] == "wall" or st.get("cert"):
                stop.add(pid)
    for i, why, _ in missed:
        if why.startswith("can't filter"):
            out[i] = "part"
        out.setdefault(i, "not asked")
    return out, stop


def print_missed(missed, more="", brief=False):
    if brief:
        why = {}
        for i, w, _ in missed:
            why.setdefault(w, []).append(i)
        print(f"not searched: {len(missed) or 'see below' if more else len(missed) or 'none of the chosen ones'}"
              + "".join(f"; {w}: {', '.join(ids)}" for w, ids in why.items()) + (f"; and {more}" if more else ""))
        return
    print(f"not searched: {f'{len(missed)} (open these yourself)' if missed else 'see below' if more else 'none of the chosen ones'}")
    for i, why, url in missed:
        print(f"  {i:22} {why}" + (f" → {url}" if url else ""))
    if more:
        print(f"  … and {more}")


def print_skipped(a):
    if a.skip_libraries:
        print(f"left out on request: {', '.join(skipped_ids(a))}")


def log_entries(a, statuses, report, missed, words, more="", unopened=0):
    params = "; ".join(f"{k} {v}" for k, v in (
        ("years", a.years), ("place", a.place), ("type", a.type), ("libraries", a.libraries),
        ("without libraries", a.skip_libraries), ("region", a.region),
        ("content", a.content), ("title", "; ".join(a.title or [])), ("limit", a.limit)) if v) + ("; descriptions only" if a.metadata_only else "")
    out = pc.findings_log_entries(statuses, params, "library_search.py", question=f"digital libraries: {words}")
    gone = [f"{i} ({why})" for i, why, _ in missed] + ([more] if more else [])
    gone = "not searched: " + ", ".join(gone) if gone else ""
    main = next((e for e in out if e["source"] == "dlibra"), out[-1] if out else None)
    if main is None:
        main = pc.log_entry("digital libraries", words, params, "not searched", "library_search.py")
        out.append(main)
    if main["source"] == "dlibra" and report:
        n = sum(map(len, report["hits"].values()))
        main["params"] += "; matches: " + ", ".join(f"{i} {'?' if t is None else t}" for i, t in
                                                    sorted(report["totals"].items()))
        if main["result"].startswith("partial"):
            main["result"] = f"partial: {n} hits"
    if unopened:
        main["result"] += f"; {unopened} hits without the name in title or snippet not opened"
    if gone:
        main["result"] += "; " + gone
        main["next"] = "open by hand: " + " ".join(u for _, _, u in missed[:12] if u)
    return out


def excerpts(text, forms, width=220, most=3):
    folded, idx = pc.fold_map(text)
    out, end = [], -1
    for a, b in pc.find_forms(folded, forms):
        lo, hi = max(0, idx[a] - width), min(len(text), idx[b - 1] + width)
        if lo > end:
            out.append(re.sub(r"\s+", " ", text[lo:hi]).strip())
            end = hi
        if len(out) == most:
            break
    return out


def _level(h, a, find, text):
    """name | surname only | place only | unknown for a --name search; else in text | unknown."""
    if a.name:
        return pc.match_spans(text, [client.name_forms(a.name)], [a.place, a.place[:-1] + "*"] if a.place else [])[0]
    f = pc.fold(text)
    return "in text" if any(all(x.search(f) for x in alt) for alt in client._find_rx(find)) else "unknown"


def unseen(a, find, hits):
    """Hits that show neither the name nor a searched word in title and snippet: nobody knows yet why they matched."""
    if a.metadata_only or not find:
        return []
    return [h for h in hits if (h.extra.get("match") if a.name else _level(h, a, find, f"{h.title} {h.snippet}"))
            in ("unknown", "place only")]


def verify(http, a, portals, todo, find):
    """Read the text of up to --verify hits -> [hits that were read]; extra["match"] = the level found there,
    extra["seen"] = the words for the table."""
    read, tried = [], 0
    for h in todo:
        if tried == a.verify:
            break
        eid, fn = h.extra.get("elementId"), getattr(portals.get(h.portal), "fetch_text", None)
        if not (eid if h.portal == "dlibra" else fn):
            continue
        tried += 1
        http.set_portal(h.portal)
        http.take_notes(h.portal)
        try:
            if h.portal == "dlibra":
                parts = client.text(http, registry.get(h.extra["library"]), eid, find=find)
            else:
                parts = [{"page": "", "text": fn(http, h) or ""}]
        except (pc.WallError, pc.FetchError, ValueError, OSError) as e:
            h.extra["seen"] = f"not read ({_reason(e)})"
            continue
        part = http.take_notes(h.portal)
        ranked = sorted(((_level(h, a, find, p["text"]), p["page"]) for p in parts if p["text"]),
                        key=lambda x: pc.MATCH_RANK.get(x[0], 0))
        if not ranked and h.portal != "dlibra":
            h.extra["seen"] = "no text to read"
            continue
        read.append(h)
        level, page = ranked[0] if ranked else ("unknown", "")
        if level in ("unknown", "place only"):
            h.extra["seen"] = "not on the pages read" if part else "not found in its text"
        else:
            h.extra["match"], h.extra["seen"] = level, level + (f", p. {page}" if page != "" else "") + " (read)"
    return read


def print_brief(hits, rows):
    for n, h in enumerate(hits, 1):
        if h in rows:
            print(f"#{n} {h.date} | {h.extra.get('match') or 'word in snippet'} | {pc._cell(h.title, 90)}"
                  f"{f' p. {h.page}' if h.page else ''} | {h.extra.get('library') or h.portal} | {h.url}\n"
                  f"   {pc._cell(h.snippet, 160)}")


def fetch_texts(http, a, portals, hits, forms):
    os.makedirs(a.texts_dir, exist_ok=True)
    done = 0
    for n, h in enumerate(hits, 1):
        if done == a.fetch_text:
            break
        fn = getattr(portals.get(h.portal), "fetch_text", None)
        if not fn:
            continue
        done += 1
        http.set_portal(h.portal)
        http.take_notes(h.portal)
        try:
            text = fn(http, h)
        except (pc.WallError, pc.FetchError) as e:
            print(f"\n#{n} text not read ({_reason(e)}) → {h.url}")
            continue
        note = "".join(f" [{x}]" for x in http.take_notes(h.portal))
        if not text:
            print(f"\n#{n} no text layer{note} → {h.url}")
            continue
        path = os.path.join(a.texts_dir, f"{h.extra.get('library') or h.portal}_{n}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# {h.title} | {h.date} | {h.holder} | {h.url}{note}\n\n{text}\n")
        print(f"\n#{n} {h.title} ({h.date}, {h.holder}) → {path}{note}")
        for s in excerpts(text, forms) or [re.sub(r"\s+", " ", text[:400])]:
            print(f"   … {s} …")


def prepare(a):
    """(types, Query, *choose()) of a search. ValueError when the arguments make no search."""
    types, q0 = _types(a), build_query(a)
    chosen = choose(a, a.robots)
    if not (q0.all or q0.any or q0.phrases or q0.near or q0.place or q0.titles):
        raise ValueError('give QUERY, --name "Given Surname" or search terms (--all, --any, --phrase, --near)')
    if any(t.isdigit() for t in q0.titles) and len(chosen[0]) != 1:
        raise ValueError("a numeric --title id belongs to one library: add --libraries ID, or use the title's words")
    return (types, q0, *chosen)


def cmd_search(a, ap):
    return run_search(a)[0]


def run_search(a, dropped=()):
    """One search, printed -> (exit code, *cells()). dropped: ids a batch gave up on, not asked here."""
    types, q0, dl, providers, want, by_hand = prepare(a)
    mods, report, words, near = pc.load_portals(None), {}, plain_words(a), plain_words(a, near=True)
    by_hand, more = split_minor(by_hand, a)
    skipped = [(p, "missing adapter", "") for p in want if p not in mods]
    if a.metadata_only:
        skipped += [(p, TEXT_ONLY[p], pc.manual_url(mods[p], words) if p in mods else "") for p in want if p in TEXT_ONLY]
        want = [p for p in want if p not in TEXT_ONLY]
    if dropped:
        gone = f"left alone in this batch: it failed {DROP_AFTER} times in a row or is closed"
        skipped += [(r["id"], gone, link(r, near)) for r in dl if r["id"] in dropped]
        skipped += [(p, gone, pc.manual_url(mods[p], words) if p in mods else "") for p in want if p in dropped]
        dl = [r for r in dl if r["id"] not in dropped]
        want = [p for p in want if p not in dropped and (p != "dlibra" or dl)]
    portals = {p: wrap(mods[p], a, types, dl, providers, report) for p in want if p in mods}

    def queries_for(mod):
        return [build_query(a, mod.PORTAL["id"])]
    if a.explain:
        for pid, mod in portals.items():
            explain(pid, mod, queries_for(mod)[0], types, dl, providers)
        print_missed(skipped + [(r["id"], why, link(r, near)) for r, why in by_hand], more)
        print_skipped(a)
        return 0 if portals else 1, {}, set()

    surs, givens = client.name_forms(a.name) if a.name else ([], [])
    forms = surs or [t for t in q0.all + q0.phrases + [x for g in q0.any for x in g] + [x for t, _ in q0.near for x in t]]
    find = " OR ".join(f'"{x}"' if " " in x else x for x in forms)
    with pc.make_http(a) as http:
        hits, statuses = pc.run_portals(http, portals, queries_for, limit=a.limit, mode="newspaper", strict=a.strict,
                                        log=lambda m: None)
        if a.name:
            places = [a.place, a.place[:-1] + "*"] if a.place else []
            for h in hits:
                h.extra["match"] = pc.match_spans(f"{h.title} {h.snippet}", [(surs, givens)], places)[0]
            hits = pc.sort_by_match(hits)
        doubt = unseen(a, find, hits)
        read = verify(http, a, portals, doubt, find) if a.verify else []
        unopened = len(doubt) - len(read)
        if a.name:
            hits = pc.sort_by_match(hits)
        hits = pc.sort_by_post_filter(hits)
        good = [h for h in hits if h not in doubt or h.extra.get("match") not in (None, "unknown", "place only")]
        for h in hits:
            h.extra["match"] = h.extra.pop("seen", None) or h.extra.get("match")
            if not h.extra["match"]:
                del h.extra["match"]
        filters = [n for n, on in (("title", q0.titles), ("year", q0.date_from or q0.date_to), ("type", types),
                                    ("language", q0.language)) if on]
        lines, missed = outcome(report, statuses, by_hand, near, hits, filters)
        missed = skipped + missed
        table = pc.write_outputs(hits, a.json, a.md) if hits else ""
        if a.brief and hits:
            print("\n".join(x for x in lines if not x.startswith("  ")))
            print(f"{len(hits)} hits, {len(good)} show the name or word" + (f"; all of them: {a.md}" if a.md else ""))
            print_brief(hits, good)
        else:
            print("\n".join(lines) + "\n")
            print(table or "No hits in the libraries that answered.")
        if unopened:
            print(f"{unopened} hit(s) without the {'name' if a.name else 'words'} in title or snippet were not opened: "
                  "--verify N reads the first N, or `text <link> --find`. Not opened is not a negative.")
        unsure = sum(bool(h.extra.get("not_checked")) for h in hits)
        if unsure:
            print(f"{unsure} hit(s) give no date or type to check against your filters: look before you use them.")
        ran = [s for s in statuses.values() if s["state"] in ("ok", "none")]
        if not hits and (missed or more):
            print("This is not proof of absence: the libraries listed below were not "
                  "searched, and scanned text is full of reading errors.")
        print_missed(missed, more, a.brief)
        certs = sum("certificate error" in why and not why.startswith("TLS") for _, why, _ in missed)
        if certs > 1 or (certs and not ran):
            print(pc.CERT_HINT)
        print_skipped(a)
        limit = datetime.date.today().year - 100
        recent = sum(int(m.group(1)) > limit for m in (re.search(r"\b(1[5-9]\d\d|20\d\d)\b", h.date or "") for h in hits) if m)
        if recent:
            print(f"Privacy: {recent} hit(s) are from the last 100 years and may name living people. Use only what "
                  "concerns people known to be dead.")
        if a.fetch_text and hits:
            fetch_texts(http, a, portals, hits, forms)
        if a.findings:
            entries = log_entries(a, statuses, report, missed, words, more, unopened)
            pc.append_findings(a.findings, entries)
            print(f"Logged {len(entries)} queries to {a.findings}")
    return (0 if ran else 1, *cells(report, statuses, missed, a.limit))


# ------------------------------------------------------------------ batch

def read_batch(path, common, outdir):
    """[(name, text of its arguments, parsed arguments)]. ValueError names the line, before anything is asked."""
    out, seen = [], set()
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, _, args = (x.strip() for x in line.partition("\t"))
            err = io.StringIO()
            try:
                if not args:
                    raise ValueError("need name<TAB>search arguments")
                if not re.fullmatch(r"\w[\w.-]*", name) or name.lower() in ("summary", "batch"):
                    raise ValueError(f"{name!r} can't be a file name: use letters, digits, . _ -")
                if name.lower() in seen:
                    raise ValueError(f"the name {name} is used twice")
                with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                    a = parser().parse_args(["search", *common, *shlex.split(args)])
                if a.explain or a.list:
                    raise ValueError("--explain and --list don't search")
                prepare(a)
            except SystemExit:
                why = (err.getvalue().strip().splitlines() or ["--help doesn't search"])[-1].split("error: ")[-1]
                raise ValueError(f"{path} line {n}: {why}" + (" (a query of several words goes in quotes, as in the shell)"
                                                              if why.startswith("unrecognized") else "")) from None
            except ValueError as e:
                raise ValueError(f"{path} line {n}: {e}") from None
            seen.add(name.lower())
            a.stale = None if a.json else os.path.join(outdir, name + ".jsonl")      # ours to replace
            a.json = a.json or a.stale
            if a.texts_dir == "texts":
                a.texts_dir = os.path.join(outdir, "texts", name)
            out.append((name, args, a))
    if not out:
        raise ValueError(f"{path}: no queries")
    return out


def _save(path, text):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def _by_cell(res):
    out = {}
    for i, c in res.items():
        kind = c.removesuffix(REST)
        out.setdefault(kind if kind in ("none", "part", "no answer", "not asked", "dropped") else "hits", []).append(i)
        if c.endswith(REST):
            out.setdefault("partly no answer", []).append(i)
    return out


def _failed(res):
    """Did a library leave this query, or a part of it, without an answer?"""
    return any(c in ("no answer", "dropped") or c.endswith(REST) for c in res.values())


def _answered(res):
    return any(c not in ("no answer", "not asked", "dropped") for c in res.values())


def cmd_batch(a, ap):
    common = ["--robots", a.robots, "--timeout", str(a.timeout), "--retries", str(a.retries), "--cache", a.cache,
              "--min-interval", str(a.min_interval)]
    common += ["--patient"] * a.patient + (["--record", a.record] if a.record else [])
    common += ["--no-cache"] * a.no_cache + (["--findings", a.findings] if a.findings else [])
    common += ["--offline", *filter(None, [a.offline])] if a.offline is not None else []
    if a.offline == "":
        common.append("--limit=40")         # keeps a bare --offline from taking the query as its folder
    try:
        todo = read_batch(a.queries, common, a.outdir)
    except OSError as e:
        ap.error(str(e))
    os.makedirs(a.outdir, exist_ok=True)
    state_path = os.path.join(a.outdir, "batch.json")
    done = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            done = json.load(f)
    fails, dropped, asked, kept = collections.Counter(), set(), 0, 0
    for n, (name, args, q) in enumerate(todo, 1):
        old = done.get(name)
        if old and old["args"] == args and not (_failed(old["cells"]) and (a.retry_failed or not _answered(old["cells"]))):
            kept += 1
            continue
        if q.stale and os.path.exists(q.stale):
            os.remove(q.stale)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            _, res, stop = run_search(q, dropped)
        res = {i: "dropped" if i in dropped and c == "not asked" else c for i, c in res.items()}
        path = os.path.join(a.outdir, name + ".md")
        _save(path, f"# {name}: {args}\n\n{out.getvalue()}")
        done[name] = {"args": args, "cells": res}
        _save(state_path, json.dumps(done, ensure_ascii=False, indent=1))
        asked += 1
        by = _by_cell(res)
        print(f"[{n}/{len(todo)}] {name}: hits: " + (", ".join(f"{i} {res[i]}" for i in by.get("hits", [])) or "-")
              + f"; none: {len(by.get('none', []))}"
              + "".join(f"; {k}: {', '.join(by[k])}" for k in ("part", "no answer", "partly no answer") if k in by)
              + f"; not asked: {len(by.get('not asked', []) + by.get('dropped', []))} → {path}", flush=True)
        for i, c in res.items():
            if c == "no answer":
                fails[i] += 1
                if fails[i] >= DROP_AFTER or i in stop:
                    dropped.add(i)
                    print(f"  {i} is left alone from here on: "
                          + ("closed to scripts (bot wall, robots.txt or certificate)" if i in stop else
                             f"{fails[i]} failures in a row"), flush=True)
            elif c not in ("not asked", "dropped"):
                fails[i] = 0
    if kept:
        print(f"{kept} done before, not asked again (their answers are in {a.outdir})")
    return batch_summary(a.outdir, [(name, done[name]["cells"]) for name, _, _ in todo])


def batch_summary(outdir, rows):
    """summary.tsv: a line per query, a column per library that was asked at least once."""
    libs = sorted({i for _, res in rows for i in res})
    used = [i for i in libs if any(res.get(i, "not asked") not in ("not asked",) for _, res in rows)]
    text = "\t".join(["query", *used]) + "\n"
    for name, res in rows:
        text += "\t".join([name, *(res.get(i, "not asked").replace("dropped", "not asked") for i in used)]) + "\n"
    path = os.path.join(outdir, "summary.tsv")
    _save(path, text)
    print(f"\nquery x library → {path} (hits; none; part = only partly searched; no answer; not asked)")
    bad = [n for n, res in rows if _failed(res)]
    if bad:
        print(f"No answer from some libraries in {len(bad)} queries: that is not \"none\". Ask those again: same command "
              "with --retry-failed.")
    never = [i for i in libs if i not in used]
    if never:
        print(f"never asked ({len(never)}, links in each result file): {', '.join(never)}")
    return 0 if any(_answered(res) for _, res in rows) else 1


# ------------------------------------------------------------------ libraries

def cmd_libraries(a, ap):
    rows = registry.select(_csv(a.ids), region=a.region, content=a.content, platform=a.platform,
                           min_genealogy=a.min_genealogy, usable=False)
    if a.by_hand:
        rows = [r for r in rows if (r.get("genealogy") or 0) >= 1 and r.get("status") not in ("dead", "merged")
                and not OWN_PORTAL.get(r["id"]) and not _may_ask(r, "explicit")]
    if a.status:
        rows = [r for r in rows if r.get("status") in _csv([a.status])]
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return 0 if rows else 1
    print("| id | name | status | platform | API | parallel | genealogy | holds | url |\n|" + "---|" * 9)
    for r in rows:
        api = r.get("api") or {}
        apis = " + ".join(x for x in (api.get("search") if api.get("search") != "none" else "", "OAI" if api.get("oai") else "")
                          if x) or "-"
        why = registry.why_unusable(r)
        status = r["status"] + (f" ({why})" if why and r["status"] in registry.USABLE else "")
        if r.get("successor"):
            status += f" → {r['successor']}"
        print("| " + " | ".join(pc._cell(x) for x in (
            r["id"], r["name"], status, r.get("platform"), apis, r.get("parallel"), r.get("genealogy"), r.get("holds"),
            r.get("url") or "-")) + " |")
    print(f"\n{len(rows)} libraries, " + ("no script searches them, open them yourself" if a.by_hand else
          f"{sum(map(registry.is_usable, rows))} open to scripts") + " (checked Dec 2026)")
    return 0 if rows else 1


# ------------------------------------------------------------------ item and text

def _row(a, ap):
    """The registry row; a link alone is enough, the library is then found by its address."""
    lib = a.library
    if lib.startswith("http"):
        def key(u):
            return re.sub(r"^https?://(www\.)?", "", u or "").rstrip("/").removesuffix("/dlibra") + "/"
        a.id, link_ = lib, key(lib)
        fits = [(len(key(u)), r["id"]) for r in registry.select(usable=False) for u in (r.get("url"), r.get("old_url"))
                if u and link_.startswith(key(u))]
        if not fits:
            ap.error(f"no library in the registry has this address: {lib}")
        lib = max(fits)[1]
    elif not a.id:
        ap.error("give LIBRARY and ID, or the link of the object")
    try:
        return registry.get(lib)
    except ValueError as e:
        ap.error(f"{e} (see: library_search.py libraries)")


def _may_ask(row, robots):
    return row.get("platform", "").startswith("dlibra") and (
        registry.is_usable(row) or (robots == "ignore" and row.get("status") in registry.USABLE + ("robots_closed",)))


def _object_url(row, eid):
    """Address of an object, also for a library whose software the registry does not know (closed when checked)."""
    if str(eid).startswith("http"):
        return str(eid)
    try:
        return client.item_url(row, client._eid(eid))
    except pc.FetchError:
        return f"{client.base_url(row)}/dlibra/publication/edition/{client._eid(eid)}" if row.get("url") else ""


def _closed_reason(row):
    return registry.why_unusable(row) or f"no script for its software ({row.get('platform')})"


_UUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def _objects(a, ap, tokens):
    """[(library or link, id or None)] from the words of the command line: LINK LINK ... or LIBRARY ID [LIBRARY ID ...]."""
    out, lib, fresh = [], None, False
    for t in tokens:
        if t.isdigit() or t.startswith("oai:") or (fresh and t.startswith("http")) or (lib == "polona" and _UUID.fullmatch(t)):
            if not lib:
                ap.error(f"{t}: give LIBRARY and ID, or the link of the object")
            out.append((lib, t))
            fresh = False
        elif t.startswith("http"):
            out.append((t, None))
        else:
            if fresh:
                break
            lib, fresh = t, True
    if fresh or not out:
        ap.error("give LIBRARY and ID, or the link of the object")
    return out


def _polona(a, ap):
    """(object id, scan number) when the object is Polona's; a Polona link never goes to the dLibra code."""
    link_ = a.library if a.library.startswith("http") else a.id if a.library == "polona" else None
    if link_ and a.library == "polona" and _UUID.fullmatch(link_):
        return link_.lower(), None
    if link_ and a.library == "polona" and not link_.startswith("http"):
        ap.error("for Polona give the link of the object: https://polona.pl/item-view/<id>?page=N")
    try:
        return object_pages.polona_id(link_) if link_ else None
    except ValueError as e:
        ap.error(str(e))


def _read_item(http, a, ap):
    """(item, library name), or None after saying why not."""
    here = _polona(a, ap)
    if here:
        http.set_portal("polona")
        try:
            return object_pages.polona_item(http, here[0]), "Polona (Biblioteka Narodowa)"
        except (pc.WallError, pc.FetchError) as e:
            print(f"polona: not read ({_reason(e)}) → {object_pages.polona_url(here[0], here[1] or 1)}")
            return None
    row = _row(a, ap)
    if not _may_ask(row, a.robots):
        print(f"{row['id']}: not asked ({_closed_reason(row)}) → {_object_url(row, a.id) or link(row, '')}")
        return None
    http.set_portal("dlibra")
    try:
        return client.item(http, row, a.id), row["name"]
    except (pc.WallError, pc.FetchError) as e:
        print(f"{row['id']}: not read ({_reason(e)}) → {_object_url(row, a.id)}")
        return None


def cmd_item(a, ap):
    objects, found = _objects(a, ap, a.object), []
    with pc.make_http(a) as http:
        for n, (a.library, a.id) in enumerate(objects):
            if n and not a.json:
                print()
            got = _read_item(http, a, ap)
            if got:
                found.append(got[0])
                if not a.json:
                    _print_item(a, *got)
    if a.json and found:
        print(json.dumps(found if len(objects) > 1 else found[0], ensure_ascii=False, indent=1))
    return 0 if found else 1


def _print_item(a, it, holder):
    for k in ("title", "group_title", "creator", "date", "type", "description", "pages", "rights", "url"):
        if it.get(k):
            print(f"{k + ':':13} {it[k]}")
    if client.restricted(it):
        print(f"access:       limited by the library ({it['access']}): the file may open only there or after login")
    if it.get("external_link"):
        print(f"file:         on another site, open it by hand: {it['external_link']}")
    if it.get("text_layer") is False:
        print("text layer:   none (pictures only)")
    for f in it["files"][:a.files]:
        print(f"file:         {f['url']}" + (f"  ({f['label']})" if f["label"] else ""))
    if len(it["files"]) > a.files:
        print(f"              … {len(it['files']) - a.files} more (--files N)")
    print(f"cite:         {it['title']}, {it['date'] or 'no date'}, {holder}, {it['url']}")


def archive_copy(http, row, eid, find):
    """(copy, [{"page", "text", "url"}]) from the Internet Archive; a copy without text has no "text_url"."""
    mod = pc.load_portals(None).get("ia_texts")
    if not mod:
        return None, []
    http.set_portal("ia_texts")
    number, urls = client._eid(eid), [_object_url(row, eid)]
    for base in (row.get("old_url"), row.get("url")):       # copies keep the address the library had when copied
        if base:
            urls.append(f"http://{urllib.parse.urlsplit(base).netloc}/dlibra/doccontent?id={number}")
    for host, name in mod.MIRRORS.items():
        if name in (row.get("name"), row.get("fbc_provider")):
            urls.append(f"http://{host}/dlibra/doccontent?id={number}")
    bare = None
    for u in dict.fromkeys(x for x in urls if x):
        copy = mod.find_copy(http, u)
        bare = bare or copy
        if copy and copy.get("text_url"):
            text = http.get_text(copy["text_url"])
            pages = text.split("\f")
            numbered = len(pages) > 1
            parts = []
            for n, t in enumerate(pages, 1):
                if find:
                    f = pc.fold(t)
                    rx = [r for alt in client._find_rx(find) if all(x.search(f) for x in alt) for r in alt]
                    t = client._passages(t, rx) if rx else ""
                if t.strip():
                    parts.append({"page": n if numbered else "", "text": client._tidy(t), "url": copy["url"]})
            return copy, parts
    return bare, []


def cmd_text(a, ap):
    find, here = client.find_query(a.find), _polona(a, ap)
    if a.find and not find:
        ap.error("--find needs a word")
    if a.max_pages < 1 or a.max_mb < 1:
        ap.error("--max-pages and --max-mb start at 1")
    parts, why, origin, notes = [], "", "", []
    row = {"id": "polona", "name": "Polona (Biblioteka Narodowa)"} if here else _row(a, ap)
    with pc.make_http(a) as http:
        if here:
            http.set_portal("polona")
            oid, scan = here
            url = object_pages.polona_url(oid, scan or 1)
            if scan and not a.pages and not find:
                a.pages = str(scan)
                print(f"Only scan {scan}, the one in the link; use --pages for others.", file=sys.stderr)
            try:
                parts = object_pages.polona_text(http, oid, find=find, pages=a.pages, max_pages=a.max_pages)
            except (pc.WallError, pc.FetchError) as e:
                print(f"polona: not read ({_reason(e)}) → {url}", file=sys.stderr)
                return 1
        else:
            http.set_portal("dlibra")
            if _may_ask(row, a.robots):
                try:
                    parts = client.text(http, row, a.id, find=find, pages=a.pages, max_pages=a.max_pages, max_mb=a.max_mb)
                except (pc.WallError, pc.FetchError) as e:
                    why = _reason(e)
                except ValueError as e:
                    ap.error(str(e))
                notes = http.take_notes("dlibra")
            else:
                why = _closed_reason(row)
            url = _object_url(row, a.id) or link(row, "")
        gap = parts.gap() if isinstance(parts, client.Pages) else ""
        for note in notes:
            if note != gap:
                print(note, file=sys.stderr)
        if why:
            print(f"{row['id']}: not read ({why}) → {url}", file=sys.stderr)
            if not str(row.get("platform")).startswith("dlibra"):       # the Archive's copies are found by dLibra numbers
                return 1
            try:
                copy, parts = archive_copy(http, row, a.id, find)
            except (pc.WallError, pc.FetchError, ValueError) as e:
                copy = None
                print(f"Internet Archive: not asked successfully ({_reason(e)})", file=sys.stderr)
            if copy and copy.get("text_url"):
                origin = f" | read from the Internet Archive's copy {copy['url']}"
                print(f"Text from the Internet Archive's copy, not from the library: \"{copy['title']}\" {copy['url']}"
                      + ("; --pages does not apply to it" if a.pages else ""), file=sys.stderr)
            else:
                print(f"The Internet Archive has a copy without text: \"{copy['title']}\" {copy['url']}" if copy else
                      "No copy found in the Internet Archive. Open the link by hand.", file=sys.stderr)
                return 1
    total = getattr(parts, "total", None)
    none = client.absent(a.pages, total)
    if none and len(none) < len(client._pages_arg(a.pages)):
        gap = f"{gap}\nNo scan {client.spans(none)}: the object has {total}.".strip()
    head = f"# {row['name']} | {url}{origin}\n" + (gap + "\n" if gap else "")
    if not parts:
        body = _nothing(a, parts, find)
    else:
        body = "\n\n".join((f"[scan {p['page']}]\n" if p["page"] != "" else "[scan unknown]\n" if find else "") + p["text"]
                           for p in parts)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(f"{head}\n{body}\n")
        print((f"{len(parts)} page(s), {len(body)} characters" if parts else body) + f" → {a.out}" + (f"\n{gap}" if gap else ""))
    else:
        print(f"{head}\n{body}")
    return 0


def _nothing(a, parts, find):
    """What an empty answer means: not found, not all read, or no text to search."""
    seen, total = getattr(parts, "searched", ()), getattr(parts, "total", None)
    gap = parts.gap() if isinstance(parts, client.Pages) else ""
    none, asked = client.absent(a.pages, total), client._pages_arg(a.pages) or set()
    if none and none == asked:
        return f"No scan {a.pages}: the object has {total}."
    if seen and parts.blank == len(seen):
        out = f"No text layer on the {len(seen)} page(s) read" + (", so nothing could be searched." if find else ".")
    elif not find:
        out = "No text layer in this object."
    elif gap:
        out = "Not found on the pages that were searched; others were not."
    else:
        out = f"Not found on scan(s) {client.spans(asked - none)} (of {total or '?'})." if a.pages else "Not found in this object."
    return out + " Text recognition makes mistakes: look at the page pictures (page <link> N) before you call it a negative."


# ------------------------------------------------------------------ page pictures

MAX_PICTURES = 20


def cmd_page(a, ap):
    words, pages = list(a.object), None
    if len(words) > (1 if words[0].startswith("http") else 2):
        pages = words.pop()
    if len(words) != (1 if words[0].startswith("http") else 2):
        ap.error("give one LINK (or LIBRARY ID) and the scan's number, e.g. page <link> 12")
    a.library, a.id = words[0], words[1] if len(words) > 1 else None
    here = _polona(a, ap)
    if not pages and not (here and here[1]):
        ap.error("which page? Give the scan's number: page <link> 12 (or 3-5)")
    nums = sorted(client._pages_arg(pages) if pages else {here[1]})
    if nums[0] < 1 or a.max_mb < 1 or not 30 <= a.dpi <= 1200:
        ap.error("scans and --max-mb start at 1, --dpi takes 30 to 1200")
    if len(nums) > MAX_PICTURES:
        ap.error(f"at most {MAX_PICTURES} pages at a time")
    single = a.out and re.search(r"\.(png|jpe?g|tiff?)$", a.out, re.I)
    if single and len(nums) > 1:
        ap.error("--out names one file, but several pages were asked for: give a folder")
    row = {"id": "polona", "name": "Polona (Biblioteka Narodowa)"} if here else _row(a, ap)
    url = object_pages.polona_url(here[0], nums[0]) if here else _object_url(row, a.id) or link(row, "")
    if not here and not _may_ask(row, a.robots):
        print(f"{row['id']}: not asked ({_closed_reason(row)}) → {url}")
        return 1
    with pc.make_http(a) as http:
        http.set_portal("polona" if here else "dlibra")
        try:
            if here:
                eid, got = here[0], object_pages.polona_images(http, here[0], nums, a.max_mb)
            else:
                eid = client.resolve(http, row, a.id)
                got = object_pages.dlibra_images(http, row, eid, nums, a.max_mb, a.dpi)
        except (pc.WallError, pc.FetchError) as e:
            file = f"\nfile: {e.url}" if isinstance(e, client.ToolMissing) and e.url != url else ""
            print(f"{row['id']}: no picture ({_reason(e)}) → {url}{file}")
            return 1
    saved = 0
    for p in got:
        if "error" in p:
            print(f"scan {p['page']}: no picture ({p['error']})")
            continue
        folder = (os.path.dirname(a.out) or ".") if single else a.out or "scans"
        os.makedirs(folder, exist_ok=True)
        path = a.out if single else os.path.join(folder, f"{row['id']}-{eid}-scan-{p['page']:04d}.{p['ext']}")
        if single and p["ext"] != re.sub("jpeg", "jpg", path.rsplit(".", 1)[1].lower()).replace("tiff", "tif"):
            path = f"{path.rsplit('.', 1)[0]}.{p['ext']}"           # the name must say what the file is
        with open(path, "wb") as f:
            f.write(p["data"])
        saved += 1
        w, h = p["size"] or (0, 0)
        print(f"{path}  {f'{w} x {h} px' if w else 'size unknown'}, scan {p['page']}"
              + (f", printed page {p['label']}" if p["label"] else "") + f" → {p['url']}")
        real = min(x for x in (w, p["scan_width"]) if x) if w or p["scan_width"] else 0
        if real and real < object_pages.SMALL:
            print(f"  WARNING: only {real} px across, too small to read a name with certainty; look for a better scan.")
    return 0 if saved else 1


# ------------------------------------------------------------------ check

def probe(http, row):
    """(observed state, detail): ok | wall | robots | tls_error | refused | unreachable. One or two small requests."""
    http.set_portal("check")
    try:
        if (row.get("platform") or "") in ("dlibra7", "dlibra6", "dlibra5"):
            _hits, total = client.search(http, row, "Kowalski", limit=1)
            return "ok", f"search works, Kowalski: {'?' if total is None else total}"
        client._get_text(http, row["url"])
        return "ok", "page opens"
    except pc.WallError as e:
        return ("robots", "robots.txt") if "robots.txt" in str(e) else ("wall", "bot wall")
    except pc.FetchError as e:
        if re.search("CERTIFICATE_VERIFY|certificate|SSL|TLS", str(e)):
            return "tls_error", _reason(e)
        if e.status in (401, 403):
            return "refused", f"HTTP {e.status}"
        m = re.search(r"HTTP \d+|not JSON|unexpected results page|GraphQL error|timeout|[Tt]imed out|Name or service|nodename", str(e))
        return "unreachable", m.group(0) if m else _reason(e)
    except Exception as e:  # noqa: BLE001 - one odd site must not end the check
        return "unreachable", f"{type(e).__name__}: {str(e)[:60]}"


SAME = {"ok": ("ok",), "slow": ("ok", "unreachable"), "moved": ("ok",), "wall": ("wall", "refused"), "login": ("ok", "refused"),
        "tls_error": ("tls_error",), "dead": ("unreachable", "refused", "wall", "ok"), "robots_closed": ("robots",)}


def cmd_check(a, ap):
    a.ids = _csv(a.ids)
    rows = registry.select(a.ids, usable=False) if a.ids else registry.select(
        usable=False, min_genealogy=0 if a.all else 2)
    closed = [r for r in rows if r.get("robots") in ("closed", "names_ai") and not (a.ids and a.robots == "ignore")]
    skip = {r["id"] for r in closed}
    todo = [r for r in rows if r["id"] not in skip and r.get("url") and r.get("status") != "merged"]
    a.no_cache, results, jobs, done = True, {}, queue.Queue(), queue.Queue()
    if not todo:
        for r in closed:
            print(f"{r['id']}: not asked ({registry._ROBOTS[r['robots']]}) → {r['url']}")
        print("nothing to check")
        return 1
    for r in todo:
        jobs.put(r)
    http = pc.make_http(a)

    def work():
        while True:
            try:
                r = jobs.get_nowait()
            except queue.Empty:
                return
            done.put((r["id"], probe(http, r)))
    for _ in range(min(CHECK_WORKERS, len(todo))):
        threading.Thread(target=work, daemon=True).start()
    end = time.monotonic() + CHECK_DEADLINE
    while len(results) < len(todo) and time.monotonic() < end:
        try:
            i, res = done.get(timeout=0.3)
            results[i] = res
        except queue.Empty:
            pass
    differ, by_id = 0, {r["id"]: r for r in todo}
    for r in todo:
        state, detail = results.get(r["id"], ("unreachable", f"no answer within {CHECK_DEADLINE} s"))
        same = state in SAME.get(r["status"], ())
        if r["status"] == "dead" and detail.startswith("search works"):     # an open page alone may be a parked domain
            same = False
        differ += not same
        if a.ids or a.verbose or not same:
            print(f"{'same   ' if same else 'DIFFERS'} {r['id']:22} registry: {r['status']}; now: {state} ({detail}) → {r['url']}")
    if sum(s == "tls_error" and by_id[i]["status"] == "ok" for i, (s, _) in results.items()) > 1:
        print(pc.CERT_HINT)
    if closed:
        print("not asked (robots.txt): " + ", ".join(r["id"] for r in closed))
    ok = sum(s == "ok" for s, _ in results.values())
    print(f"{len(todo)} checked, {ok} reachable, {differ} differ from the registry (assets/libraries.json, Dec 2026)")
    return 0 if results else 1


# ------------------------------------------------------------------ command line

def _http_defaults():
    p = argparse.ArgumentParser()
    pc.add_common_args(p)
    return vars(p.parse_args([]))


def _cache_args(p):
    """--cache DIR and --no-cache, the same as in search; for subcommands that use _http_args."""
    pc.add_cache_args(p)


def _http_args(p, timeout, retries):
    """The connection options of portal_common.add_common_args for the subcommands that are not a portal search."""
    p.set_defaults(**{**_http_defaults(), "timeout": timeout, "retries": retries})
    p.add_argument("--robots", choices=pc.ROBOTS_MODES, default="explicit",
                   help="ignore: also ask libraries closed by robots.txt (your responsibility)")
    p.add_argument("--timeout", type=int, default=timeout, help=f"seconds per request (default {timeout})")
    p.add_argument("--retries", type=int, default=retries)
    p.add_argument("--offline", nargs="?", const="", metavar="FIXTURES", help=pc.OFFLINE_HELP)
    p.add_argument("-v", "--verbose", action="store_true")


def parser():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, text):
        p = sub.add_parser(name, help=text, description=text)
        p.set_defaults(fn=fn, sub=p)
        return p

    p = add("libraries", cmd_libraries, "List the libraries of the registry.")
    p.add_argument("ids", nargs="*", metavar="ID", help="ids, with commas or spaces (default: all)")
    p.add_argument("--region", help="voivodeship(s), e.g. śląskie or slaskie; pl = nationwide")
    p.add_argument("--content", help="newspapers, periodicals, books, archives, manuscripts, photos, maps, ...")
    p.add_argument("--platform", help="dlibra7, dlibra6, dlibra5, dspace, other, ...")
    p.add_argument("--min-genealogy", type=int, default=0, choices=range(4), help="usefulness for genealogy, 0-3")
    p.add_argument("--status", help="ok, slow, moved, wall, tls_error, robots_closed, merged, dead")
    p.add_argument("--by-hand", action="store_true", help="only those no script searches, whatever their use for genealogy")
    p.add_argument("--json", action="store_true", help="print the full rows as JSON")

    p = add("search", cmd_search, "Search many libraries at once.")
    p.add_argument("query", nargs="?", metavar="QUERY", help='words, "phrases", (a OR b), -word, Kowalsk*, "a b"~5')
    p.add_argument("--name", help='"Given Surname", in either order in the text; declined forms are found too')
    p.add_argument("--place", help="a word that must occur too")
    p.add_argument("--type", metavar="T1,T2", help=", ".join(client.TYPES))
    p.add_argument("--libraries", metavar="IDS", help="comma list of library ids (default: all of use for genealogy)")
    p.add_argument("--skip-libraries", metavar="IDS", help="leave these out, e.g. already asked by newspaper_search.py")
    p.add_argument("--region", help="only libraries of these voivodeships")
    p.add_argument("--content", help="only libraries holding this: newspapers, books, archives, ...")
    p.add_argument("--per-library", type=int, metavar="N", help="hits read from one dLibra library (default 5)")
    p.add_argument("--metadata-only", action="store_true", help="search titles and descriptions, not the scanned text")
    p.add_argument("--fetch-text", type=int, default=0, metavar="N", help="save and print the text around the first N hits")
    p.add_argument("--texts-dir", default="texts")
    p.add_argument("--verify", type=int, default=0, metavar="N",
                   help="read the text of the first N hits that don't show the name or words, and say what is there")
    p.add_argument("--brief", action="store_true",
                   help="print only the hits that show the name or words; --md and --json still get all")
    g = p.add_argument_group("advanced query")
    g.add_argument("--all", action="append", metavar="T1,T2", help="terms that must all occur")
    g.add_argument("--any", action="append", metavar="T1,T2", help="at least one of these (repeatable: one group per flag)")
    g.add_argument("--phrase", action="append", metavar="TEXT", help="exact phrase (repeatable)")
    g.add_argument("--not", action="append", metavar="T1,T2", help="terms that must not occur")
    g.add_argument("--near", metavar='"T1 T2"', help="terms within --distance words of each other")
    g.add_argument("--distance", type=int, default=10)
    g.add_argument("--fuzzy", action="store_true", help="allow one wrong letter where the library can")
    g.add_argument("--date-from", metavar="YYYY[-MM[-DD]]")
    g.add_argument("--date-to", metavar="YYYY[-MM[-DD]]")
    g.add_argument("--title", action="append", metavar="WORDS|ID", help="words of the newspaper's or book's title")
    g.add_argument("--pub-place", help="place of publication")
    g.add_argument("--lang", help="language, ISO 639-1 (pl, de, ru, la, ...)")
    g.add_argument("--sort", choices=pc.SORTS, default="relevance")
    g.add_argument("--strict", action="store_true", help="drop hits that fail a check the library could not apply")
    g.add_argument("--explain", action="store_true", help="show the native queries and links, without searching")
    pc.add_common_args(p)
    p.set_defaults(portals=None, limit=40, timeout=30, retries=1)
    for act in p._actions:                # say what differs from the shared defaults
        act.help = {"portals": f"comma list or all; default {','.join(DEFAULT_PORTALS)}; also {', '.join(PORTALS[3:])}",
                    "limit": "max hits per portal (default 40)", "timeout": "seconds per request (default 30)",
                    "retries": "retries on timeout/5xx/429 (default 1)"}.get(act.dest, act.help)

    p = add("batch", cmd_batch, "Run a file of searches one after the other. Each answered one is kept: run the same "
                                "command again to go on where it stopped.")
    p.add_argument("queries", metavar="QUERIES.tsv", help='a line per search: name<TAB>search arguments, e.g. '
                   'kowalski<TAB>--name "Jan Kowalski" --place Radom; # starts a comment')
    p.add_argument("outdir", metavar="OUTDIR", help="gets NAME.md and NAME.jsonl per search, and summary.tsv")
    p.add_argument("--retry-failed", action="store_true", help="also repeat searches that only some libraries answered")
    p.add_argument("--findings", metavar="findings.json", help="log every search there")
    _http_args(p, 30, 1)
    p.add_argument("--min-interval", type=float, default=1.0, help="seconds between requests per host")
    p.add_argument("--patient", action="store_true", help="wait longer for slow libraries, as in search")
    p.add_argument("--record", metavar="DIR", help="for developers: save live responses as test fixtures")
    _cache_args(p)

    p = add("item", cmd_item, "Show title, date, files and citation of objects of a dLibra library or Polona.")
    p.add_argument("object", metavar="LINK | LIBRARY ID", nargs="+", help="one or more links (quote those with a ?), or a "
                   "library id and edition ids")
    _http_args(p, 30, 1)
    _cache_args(p)
    p.add_argument("--files", type=int, default=5, metavar="N", help="files to list (default 5)")
    p.add_argument("--json", action="store_true")

    p = add("text", cmd_text, "Read the text of one object; if the library is closed, of its Internet Archive copy.")
    p.add_argument("library", metavar="LIBRARY|LINK", help="library id, or just the object's link (dLibra or Polona)")
    p.add_argument("id", metavar="ID", nargs="?", help="edition id, item link or oai: identifier")
    p.add_argument("--find", metavar="WORD", action="append",
                   help="only the passages with this word or \"phrase\"; for several names repeat it or write 'A|B'")
    p.add_argument("--pages", help="scan numbers, not printed page numbers: 3, 2-4 or 1,5")
    p.add_argument("--max-pages", type=int, default=client.MAX_PAGE_FILES, metavar="N",
                   help=f"where each page is a file of its own: pages read in one run, 1 s each (default {client.MAX_PAGE_FILES})")
    p.add_argument("--max-mb", type=int, default=client.MAX_MB, metavar="N", help=f"largest file to fetch (default {client.MAX_MB})")
    p.add_argument("--out", metavar="FILE", help="write the text to a file")
    _http_args(p, 60, 1)
    _cache_args(p)

    p = add("page", cmd_page, "Save a full-size picture of a page (Polona, dLibra), to check a name or keep as evidence.")
    p.add_argument("object", metavar="LINK N | LIBRARY ID N", nargs="+", help="the object and the scan's number as in "
                   "[scan N], counted from 1: 12, 3-5 or 1,4; a Polona link with ?page= needs no number")
    p.add_argument("--out", metavar="FILE|DIR", help="file for one page, or a folder (default: scans)")
    p.add_argument("--dpi", type=int, default=object_pages.DPI, help="for PDF pages (default 300)")
    p.add_argument("--max-mb", type=int, default=client.MAX_MB, metavar="N", help=f"largest file to fetch (default {client.MAX_MB})")
    _http_args(p, 60, 1)
    _cache_args(p)

    p = add("check", cmd_check, "Ask each library now (at most a few small requests, under a minute in all) and show "
                                "where the registry is out of date. Default: libraries useful for genealogy.")
    p.add_argument("ids", nargs="*", metavar="ID", help="ids, with commas or spaces")
    p.add_argument("--all", action="store_true", help="every library with an address, except those closed by robots.txt")
    _http_args(p, 15, 0)
    return ap


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "search" and a.list:
        mods = pc.load_portals(None)
        pc.print_portal_list({p: mods[p] for p in PORTALS if p in mods})
        return 0
    try:
        return a.fn(a, a.sub)
    except ValueError as e:
        a.sub.error(str(e))


if __name__ == "__main__":
    sys.exit(main())
