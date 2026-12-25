#!/usr/bin/env python3
"""Search digitised newspapers on the portals that allow automation; merged, numbered, cited hit list.

--name expands a person's name with name_forms.py into a few high-yield queries per portal, using
the portal's own syntax (phrases, OR, wildcards: PORTAL["syntax"] in each adapter). --fetch-text N
downloads the OCR text of the top N hit pages to texts/<portal>_<n>.txt and prints the context
around the name, so the notice can be read and cited without opening the viewer.

Relevance: every hit is scored against the name forms (accent-folded, tolerant to OCR confusions such
as rn/m, l/1/i, long s) in its title and snippet: match = name | surname only | place only | unknown.
Name matches are listed first, nothing is dropped, --fetch-text takes matched hits first, re-checks the
fetched text and centres the printed context on the name, not on the place. --patient waits longer
for slow portals (300 s per request; slow dLibra libraries get 300 s instead of 75 s).

Polite by design: >=1 s between requests per host, 90 s timeout, 3 retries with backoff on slow
portals ("slow - retried 3x", not "dead"), on-disk cache. Bot walls are never bypassed: the portal
stops and you get a one-click URL. Browser portals need Playwright
(pip install playwright && python -m playwright install chromium) and are skipped without it.

Examples:
  newspaper_search.py --name "Jan Kowalski" --place Siedlce --years 1900-1939 --country pl
  newspaper_search.py --name "Anna Kowalska" --maiden "Anna Nowak" --country pl,at --fetch-text 3 --md hits.md
  newspaper_search.py --query '"Jana Kowalskiego"' --portals polona --findings findings.json
  newspaper_search.py --name "Jan Kowalski" --country us-mi,ca --years 1900-1939    # only portals for those places
  newspaper_search.py --list --country it
  newspaper_search.py --name "Jan Kowalski" --offline   # replay test fixtures, no network

Advanced query (one portal-neutral query, compiled by each adapter to its native syntax and filters;
what a portal cannot do is post-filtered on the snippet and named in its status line):
  newspaper_search.py --near "Stanisław Wróbel" --distance 5 --date-from 1925-03-01 --date-to 1925-03-31
  newspaper_search.py --any "Wróbel,Wróbla,Wróblowa" --all Siedlce --not Wróblewski --lang pl --sort date_asc
  newspaper_search.py --phrase "Jana Kowalskiego" --title "Gazeta Świąteczna" --pub-place Warszawa
  newspaper_search.py --name "Jan Kowalski" --years 1900-1939 --explain     # native queries + URLs, no search
  newspaper_search.py --raw 'ddb_zeitungsportal="Wilhelm Wrobel"~5 AND Kattowitz' --years 1900-1939

--md, --json and --findings are written as each portal finishes, so a run stopped by a time limit keeps
what it has. Until the run ends the --md file starts with INCOMPLETE and --json has an OUT.jsonl.incomplete
file beside it, both naming what is missing.

Exit code 0 if any portal ran, 1 if none could, 130 if interrupted. Standard library only.
"""
import argparse
import datetime
import json
import os
import queue
import re
import signal
import sys
import threading
from dataclasses import replace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gov_places  # noqa: E402
import name_forms  # noqa: E402
import portal_common as pc  # noqa: E402

DEFAULT_SYNTAX = {"or": None, "wildcard": None, "phrase": True, "max_terms": 6}


def name_queries(name, maiden=None, syntax=None, max_queries=3):
    """High-yield queries for one person, in the portal's syntax. Most specific first."""
    syn = dict(DEFAULT_SYNTAX, **(syntax or {}))
    quote = (lambda s: f'"{s}"') if syn.get("phrase") else (lambda s: s)
    parts = name.split()
    sur, given = parts[-1], " ".join(parts[:-1])
    sf = name_forms.surname_forms(sur)
    out = []
    if given:
        g = given.split()[0]
        out.append(quote(f"{g} {sur}"))
        g_gen = name_forms.decline_noun(g)[1:2]
        s_gen = sf["male"][1:2] if len(sf["male"]) > 1 else []
        if g_gen and s_gen:
            out.append(quote(f"{g_gen[0]} {s_gen[0]}"))
    if maiden:
        out.append(quote(maiden))
    forms = [x for k, v in sf.items() if k != "wildcard" for x in v]
    if syn.get("or"):
        out.append(f" {syn['or']} ".join(quote(x) for x in list(dict.fromkeys(forms))[: syn.get("max_terms", 6)]))
    elif syn.get("wildcard") and sf.get("wildcard"):
        out.append(sf["wildcard"][0].replace("*", syn["wildcard"]))
    else:
        out.append(sur)
    return list(dict.fromkeys(out))[:max_queries]


def person_forms(name):
    """(surname_forms, given_forms) for one "Given Surname", for pc.match_spans: declined, old-spelling,
    German, English/French and Russian forms. Search wildcards (Wróbl*) are not used for matching: they
    would accept other surnames (Wróblewski)."""
    parts = name.split()
    sur, given = parts[-1], parts[:-1]
    sf = name_forms.surname_forms(sur)
    surs = [x for k, v in sf.items() if k != "wildcard" for x in v]
    for fn in (name_forms.old_spelling, name_forms.german, name_forms.english_french, name_forms.russian):
        surs += fn(sur)
    givens = []
    if given:
        g = given[0]
        givens = [g, g[0] + "."] + name_forms.decline_noun(g)
        for fn in (name_forms.old_spelling, name_forms.german, name_forms.english_french, name_forms.russian):
            givens += fn(g)
    return list(dict.fromkeys(surs)), list(dict.fromkeys(givens))


def place_forms(place):
    if not place:
        return []
    forms = [place]
    if len(place) > 5:
        forms.append(place[:-1] + "*")     # Siedlce -> Siedlc* (locative Siedlcach)
    return list(dict.fromkeys(forms))


def make_matcher(name, maiden=None, place=None, extra_places=()):
    persons = [person_forms(n) for n in (name, maiden) if n and n.strip()]
    places = list(dict.fromkeys(place_forms(place) + [f for f in extra_places if f]))
    return lambda text: pc.match_spans(text, persons, places)


def annotate(hits, matcher):
    """Set hit.extra["match"] from title + snippet (never drops a hit)."""
    for h in hits:
        h.extra["match"] = matcher(f"{h.title} {h.snippet}")[0]
    return hits


def centred_context(text, spans, width=220, max_snips=3):
    """Excerpts centred on the given (start, end) spans of text (the name evidence), no overlaps."""
    out, taken = [], []
    for a, b in spans:
        lo, hi = max(0, a - width), min(len(text), b + width)
        if any(lo < y and hi > x for x, y in taken):
            continue
        taken.append((lo, hi))
        out.append(re.sub(r"\s+", " ", text[lo:hi]).strip())
        if len(out) >= max_snips:
            break
    return out


def context(text, query, width=220, max_snips=3):
    """Snippets of text around the query's words (wildcards honoured, quotes ignored)."""
    words = [w for w in re.findall(r"[\w*]+", query) if len(w.strip("*")) >= 3 and w.upper() not in ("OR", "AND")]
    words = [w for w in words if len(w.strip("*")) >= 5] or words   # skip short given names if possible
    if not words:
        return []
    # crude stem so declined forms match (Kowalskiego -> Kowalsk…, Kowalski -> Kowal…)
    stems = [w.rstrip("*") if w.endswith("*") else w[:max(4, len(w) - 3)] for w in words]
    spans = []
    for s in sorted(dict.fromkeys(stems), key=len, reverse=True):   # longest word (surname) first
        for m in re.finditer(re.escape(s) + r"\w*", text, re.I):
            a, b = max(0, m.start() - width), min(len(text), m.end() + width)
            if any(a < y and b > x for x, y in spans):
                continue
            spans.append((a, b))
            if len(spans) >= max_snips:
                break
        if len(spans) >= max_snips:
            break
    return [re.sub(r"\s+", " ", text[a:b]).strip() for a, b in spans]


def _csv(values):
    return [x.strip() for v in values or [] for x in v.split(",") if x.strip()]


def split_query(text):
    """'"Jana Kowalskiego" Siedlce -Nowak' -> (all=[Siedlce], phrases=[Jana Kowalskiego], exclude=[Nowak])."""
    phrases = re.findall(r'"([^"]+)"', text or "")
    rest = re.sub(r'"[^"]*"', " ", text or "").split()
    words = [w for w in rest if w.upper() not in ("AND", "OR") and not w.startswith("-")]
    return words, phrases, [w[1:] for w in rest if w.startswith("-") and len(w) > 1]


def base_query(a, years):
    """pc.Query from the advanced flags (no name parts). None when no advanced flag was given."""
    near = [(a.near.split(), a.distance)] if a.near else []
    advanced = any([a.all, a.any, a.phrase, getattr(a, "not"), near, a.fuzzy, a.date_from, a.date_to, a.title,
                    a.pub_place, a.lang, a.region, a.sort != "relevance", a.raw])
    if not advanced:
        return None
    words, phrases, excl = split_query(a.query) if a.query else ([], [], [])
    date_from, date_to = a.date_from or "", a.date_to or ""
    if years and not (date_from or date_to):
        date_from, date_to = (str(years[0]) if years[0] else ""), (str(years[1]) if years[1] else "")
    return pc.Query(all=words + _csv(a.all), any=[_csv([g]) for g in a.any or [] if _csv([g])],
                    phrases=phrases + (a.phrase or []), exclude=excl + _csv(getattr(a, "not")), near=near,
                    fuzzy=a.fuzzy, date_from=date_from, date_to=date_to, titles=a.title or [],
                    pub_place=a.pub_place or "", language=a.lang or "", region=a.region or "", sort=a.sort,
                    place=a.place or "")


def name_query_list(name, maiden=None, base=None, max_queries=3):
    """Advanced queries for one person, most specific first: near(given, surname) in the nominative and
    the genitive (NEAR/3 beats a plain AND), the maiden name, then one any-group of surname forms."""
    base = base or pc.Query()
    parts = name.split()
    sur, given = parts[-1], parts[:-1]
    sf = name_forms.surname_forms(sur)
    out = []
    if given:
        g = given[0]
        out.append(replace(base, near=base.near + [([g, sur], 3)]))
        g_gen, s_gen = name_forms.decline_noun(g)[1:2], sf["male"][1:2]
        if g_gen and s_gen:
            out.append(replace(base, near=base.near + [([g_gen[0], s_gen[0]], 3)]))
    if maiden:
        m = maiden.split()
        out.append(replace(base, near=base.near + [(m, 3)]) if len(m) > 1 else replace(base, all=base.all + m))
    forms = list(dict.fromkeys(x for k, v in sf.items() if k != "wildcard" for x in v))[:8]
    out.append(replace(base, any=base.any + [forms]))
    return out[:max_queries]


def resolve_place_forms(a):
    """--place-forms: GOV historical names of --place (Lwów -> Lemberg, Львів ...). [] on failure, with a
    warning on stderr, so the search runs unchanged."""
    if not a.place:
        print("warning: --place-forms needs --place; ignored", file=sys.stderr)
        return []
    try:
        with pc.make_http(a) as http:
            forms = gov_places.place_forms(a.place, http=http)
    except Exception as e:  # noqa: BLE001 - GOV is optional: warn and carry on
        print(f"warning: --place-forms: GOV lookup for {a.place!r} failed ({e}); searching with {a.place!r} only",
              file=sys.stderr)
        return []
    if len(forms) < 2:
        print(f"note: GOV knows no other name for {a.place!r}", file=sys.stderr)
        return []
    print(f"place forms (GOV): {', '.join(forms)}", file=sys.stderr)
    return forms


def filter_countries(portals, spec):
    """Portals covering the wanted countries: 'it,pt' (ISO-2; uk = gb), 'us-mi' = that state plus all-US portals,
    'us' = every US portal, 'world' = worldwide ones. A code no portal covers stops the run: silence would look
    like "nothing found" there."""
    want = [{"uk": "gb"}.get(c.strip().lower(), c.strip().lower()) for c in spec.split(",") if c.strip()]
    out, known = {}, set()
    for pid, mod in portals.items():
        regs = {{"uk": "gb"}.get(r, r) for r in mod.PORTAL.get("regions", [])}
        known |= regs | {r.split("-")[0] for r in regs}
        if any(w in regs or w.split("-")[0] in regs or any(r.startswith(w + "-") for r in regs) for w in want):
            out[pid] = mod
    missing = [w for w in want if w not in known and w.split("-")[0] not in known]
    for w in want:
        if "-" in w and w not in known and w not in missing:
            print(f"note: --country {w}: no portal of its own, only those covering all of {w.split('-')[0]}; "
                  f"for sites to open by hand: newspaper_links.py --regions {w}",
                  file=sys.stderr)
    if missing or not out:
        raise SystemExit(f"--country: no portal covers {', '.join(missing) or spec}; known: {', '.join(sorted(known))}")
    return out


def parse_raw(values, portals):
    out = {}
    for v in values or []:
        pid, sep, q = v.partition("=")
        if not sep or not q.strip():
            raise SystemExit(f"bad --raw {v!r}; use --raw portal=QUERY")
        if pid.strip() not in portals:
            raise SystemExit(f"--raw: unknown portal {pid!r}; available: {', '.join(portals)}")
        out[pid.strip()] = q.strip()
    return out


def flag_recent(hits, this_year=None):
    """Mark hits printed in the last 100 years (extra["recent"]): they can name living people. Returns the count."""
    limit = (this_year or datetime.date.today().year) - 100
    n = 0
    for h in hits:
        m = re.search(r"\b(1[5-9]|20)\d\d\b", h.date or "")
        if m and int(m.group(0)) > limit:
            h.extra["recent"] = True
            n += 1
    return n


def merge_hits(lists):
    """Round-robin over the portals' hit lists, deduped by URL (the same order pc.run_portals gives)."""
    merged, seen = [], set()
    for i in range(max((len(x) for x in lists), default=0)):
        for lst in lists:
            if i < len(lst) and lst[i].url not in seen:
                seen.add(lst[i].url)
                merged.append(lst[i])
    return merged


def _is_stream(path):
    """A pipe, device or /dev/stdout: it cannot be replaced or rewritten."""
    return os.path.abspath(path).startswith(("/dev/", "/proc/")) or (
        os.path.exists(path) and not os.path.isfile(path))


def check_output(flag, path):
    """Why path cannot be written, or None. Asked before searching, so a typo does not cost the whole run."""
    if os.path.isdir(path):
        why = "it is a directory"
    elif _is_stream(path):
        why = None if os.path.exists(path) and os.access(path, os.W_OK) else "not writable"
    else:
        folder = os.path.dirname(os.path.realpath(path))
        why = (f"no such directory: {folder}" if not os.path.isdir(folder) else
               None if os.access(folder, os.W_OK | os.X_OK) else f"directory not writable: {folder}")
    return f"cannot write {flag} {path}: {why}" if why else None


def write_results(hits, json_path=None, md_path=None, pending="", end=True):
    """pc.write_outputs through temp files, so an interrupted run never leaves half a file. pending says what is
    not done yet: the markdown file starts with it and OUT.jsonl.incomplete holds it until a complete write.
    Streams are written only with end=True, once. Returns the table without that note."""
    paths = [p if p and (end or not _is_stream(p)) else None for p in (json_path, md_path)]
    final = [p if not p or _is_stream(p) else os.path.realpath(p) for p in paths]
    tmp = [p if not p or _is_stream(p) else f"{p}.tmp" for p in final]
    sys.stdout.flush()                 # so a table sent to /dev/stdout follows the lines already printed
    md = pc.write_outputs(hits, tmp[0])
    note = f"INCOMPLETE: {pending}. Rows and numbers can still change; missing results are not \"no hits\"."
    if tmp[1]:
        with open(tmp[1], "w", encoding="utf-8") as f:
            f.write(f"**{note}**\n\n{md}" if pending else md)
    marker = json_path + ".incomplete" if json_path and not _is_stream(json_path) else None
    if marker and pending:             # before the replace: never a partial file without its marker
        with open(marker, "w", encoding="utf-8") as f:
            f.write(note + "\n")
    for t, p in zip(tmp, final):
        if t != p:
            os.replace(t, p)
    if marker and not pending and os.path.exists(marker):
        os.remove(marker)
    return md


def search_portals(http, portals, queries_for, on_done, **kw):
    """pc.run_portals with one call per portal, all in parallel; on_done(pid, hits, status) runs in this thread
    as each portal finishes."""
    done = queue.Queue()

    def one(pid, mod):
        try:
            hits, statuses = pc.run_portals(http, {pid: mod}, queries_for, log=lambda line: None, **kw)
            done.put((pid, hits, statuses[pid], None))
        except BaseException as e:  # noqa: BLE001 - re-raised in the calling thread
            done.put((pid, [], None, e))

    for pid, mod in portals.items():
        threading.Thread(target=one, args=(pid, mod), daemon=True).start()
    left = len(portals)
    while left:
        try:
            pid, hits, st, error = done.get(timeout=0.5)      # a timeout keeps Ctrl-C / SIGTERM deliverable
        except queue.Empty:
            continue
        if error:
            raise error
        left -= 1
        on_done(pid, hits, st)


class Interrupt:
    """SIGTERM / Ctrl-C handler raising KeyboardInterrupt. Inside `with` the signal waits for the block to end,
    so results and their findings entry are saved together."""

    def __init__(self):
        self.held = self.got = False

    def __call__(self, signum, frame):
        if not self.held:
            raise KeyboardInterrupt
        self.got = True

    def __enter__(self):
        self.held = True

    def __exit__(self, exc_type, *exc):
        self.held = False
        if self.got and not exc_type:
            self.got = False
            raise KeyboardInterrupt


def privacy_note(recent):
    if recent:
        print(f"Privacy: {recent} hit(s) are from the last 100 years and may name living people. "
              "Use only what concerns people known to be dead.")


def explain(portals, queries_for):
    """Print the native request each portal would get (no network)."""
    for pid, mod in portals.items():
        why = pc.skip_reason(mod)
        print(f"== {pid}" + (f"  [{why}]" if why else "") + (
            "" if hasattr(mod, "compile_query") else "  (no compile_query: generic fallback)"))
        for item in queries_for(mod):
            if isinstance(item, pc.Query):
                c = pc.compile_for(mod, item, "newspaper")
                print(f"   query:  {c['query']}")
                for k in ("params", "body"):
                    if c.get(k):
                        print(f"   {k + ':':7} {json.dumps(c[k], ensure_ascii=False)}")
                if c["unsupported"]:
                    print(f"   post-filtered / not applied: {', '.join(c['unsupported'])}")
                print(f"   manual: {c['url']}")
            else:
                print(f"   query:  {item}\n   manual: {pc.manual_url(mod, item)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help='"Given Surname" (expanded with name_forms.py)')
    ap.add_argument("--maiden", help='maiden name as "Given Surname" (adds one query)')
    ap.add_argument("--query", help="raw query, sent as is to every portal (instead of --name); with advanced "
                                    'flags it is split into words, "phrases" and -exclusions')
    ap.add_argument("--place", help="place name; adapters that can will narrow to it")
    ap.add_argument("--place-forms", action="store_true",
                    help="also search the historical names of --place from GOV (Lwów -> Lemberg, Львів; "
                         "one OR group); on a GOV failure it warns and searches --place only")
    ap.add_argument("--max-queries", type=int, default=3, help="max queries per portal (default 3)")
    ap.add_argument("--fetch-text", type=int, default=0, metavar="N",
                    help="save OCR text of the top N hits to texts/<portal>_<n>.txt and print the context")
    ap.add_argument("--texts-dir", default="texts")
    adv = ap.add_argument_group("advanced query (compiled to each portal's native syntax; see "
                                "references/advanced-search.md)")
    adv.add_argument("--all", action="append", metavar="T1,T2", help="terms that must all occur (* ? wildcards)")
    adv.add_argument("--any", action="append", metavar="T1,T2",
                     help="group: at least one of these terms (repeatable: one group per flag)")
    adv.add_argument("--phrase", action="append", metavar="TEXT", help="exact phrase (repeatable)")
    adv.add_argument("--not", action="append", metavar="T1,T2", help="terms that must not occur")
    adv.add_argument("--near", metavar='"T1 T2"', help="terms within --distance words of each other")
    adv.add_argument("--distance", type=int, default=10, help="max word distance for --near (default 10)")
    adv.add_argument("--fuzzy", action="store_true", help="tolerant matching where the engine supports it")
    adv.add_argument("--date-from", metavar="YYYY[-MM[-DD]]")
    adv.add_argument("--date-to", metavar="YYYY[-MM[-DD]]")
    adv.add_argument("--title", action="append", metavar="TITLE|ID", help="newspaper title or portal-native ID")
    adv.add_argument("--pub-place", help="place of publication")
    adv.add_argument("--lang", help="language, ISO 639-1 (pl, de, en, ...)")
    adv.add_argument("--region", help="where the paper was published, country / state code (us-ny, pl, ...): "
                     "a filter on hits; --country chooses the portals")
    adv.add_argument("--sort", choices=pc.SORTS, default="relevance")
    adv.add_argument("--raw", action="append", metavar="PORTAL=QUERY",
                     help="native query for one portal (repeatable); replaces the compiled text there")
    adv.add_argument("--strict", action="store_true",
                     help="drop hits whose snippet fails a check the portal could not apply (default: keep them, "
                          "marked pass / unchecked / fail:<features> and sorted last; snippets are partial)")
    adv.add_argument("--explain", action="store_true",
                     help="print the native query and a manual URL per portal, without searching")
    ap.add_argument("--country", metavar="CODES",
                    help="only portals covering these countries: it,pt or us-mi (ISO-2; add world for worldwide ones)")
    pc.add_common_args(ap)
    a = ap.parse_args(argv)
    portals = pc.select_portals("newspaper", a.portals)
    if a.country:
        portals = filter_countries(portals, a.country)
    if a.list:
        pc.print_portal_list(portals)
        return 0
    raws = parse_raw(a.raw, portals)
    years = pc.parse_years(a.years)
    forms = resolve_place_forms(a) if a.place_forms else []
    base = base_query(a, years)
    if base and not (a.name or base.all or base.any or base.phrases or base.near):
        if not raws:
            ap.error("give --name, --query or search terms (--all, --any, --phrase, --near)")
        portals = {pid: portals[pid] for pid in raws}       # only --raw: run just those portals
    elif not (a.name or a.query or base):
        ap.error("give --name, --query or advanced terms (--all, --phrase, --near, ...)")
    plain = pc.Query(date_from=str(years[0]) if years and years[0] else "",
                     date_to=str(years[1]) if years and years[1] else "", place=a.place or "")
    if forms:                          # one OR group: any historical form of the place
        plain = replace(plain, any=plain.any + [forms])
        if base:
            base = replace(base, any=base.any + [forms])
    named = name_query_list(a.name, a.maiden, base or plain, a.max_queries) if a.name else None

    def queries_for(mod):
        """Queries for compiled adapters and advanced flags; --name alone keeps the tuned name strings
        for adapters without compile_query; --query alone is sent as is."""
        pid = mod.PORTAL["id"]
        if pid in raws:
            return [replace(base or plain, raw=raws[pid])]
        if base:
            return named or [base]
        if a.query:
            if forms:                   # --place-forms must survive --query: keep the OR group of place forms
                words, phrases, excl = split_query(a.query)
                return [replace(plain, all=words, phrases=phrases, exclude=excl)]
            return [a.query]
        if hasattr(mod, "compile_query"):
            return named
        return name_queries(a.name, a.maiden, mod.PORTAL.get("syntax"), a.max_queries)

    if a.explain:
        explain(portals, queries_for)
        return 0

    for flag, path in (("--md", a.md), ("--json", a.json), ("--findings", a.findings)):
        why = path and check_output(flag, path)
        if why:
            ap.error(why)
    matcher = make_matcher(a.name, a.maiden, a.place, forms) if a.name else None
    shown = []          # (hit, path, level, snippets) of the texts fetched
    found, statuses, unsaved = {}, {}, []      # per portal, as they finish; findings entries not yet written
    params = f"years {a.years or 'any'}; place {a.place or '-'}; limit {a.limit}" + (
        f"; advanced {pc.query_to_text(base)}" if base else "")
    question = f"newspaper mentions of {a.name or a.query}"

    def arranged():
        hits = merge_hits([found[pid] for pid in portals if pid in found])
        if matcher:
            hits = pc.sort_by_match(annotate(hits, matcher))     # name matches first; unmatched are kept
        flag_recent(hits)
        return pc.sort_by_post_filter(hits)                      # then pass > unchecked > fail (stable)

    stop = Interrupt()

    def on_done(pid, portal_hits, st):
        with stop:
            found[pid], statuses[pid] = portal_hits, st
            print(f"{pid}: {st['msg']}", flush=True)
            left = [p for p in portals if p not in found]
            if a.json or a.md:
                write_results(arranged(), a.json, a.md, end=False,
                              pending=f"not finished: {', '.join(left)}" if left else "the run has not ended")
            if a.findings:
                unsaved.extend(pc.findings_log_entries({pid: st}, params, "newspaper_search.py", question=question))
                try:
                    pc.append_findings(a.findings, unsaved)
                    unsaved.clear()
                except (OSError, ValueError) as e:      # keep searching; the last write below reports it
                    print(f"warning: {a.findings} not written yet ({e})", file=sys.stderr)

    old_handlers = {}
    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGINT):       # `timeout` and task stops send SIGTERM
            if signal.getsignal(sig) != signal.SIG_IGN:
                old_handlers[sig] = signal.signal(sig, stop)
    try:
        with pc.make_http(a) as http:
            search_portals(http, portals, queries_for, on_done, years=years, place=a.place,
                           limit=a.limit, mode="newspaper", strict=a.strict)
            hits = arranged()
            if a.fetch_text and hits:
                os.makedirs(a.texts_dir, exist_ok=True)
                done = 0
                for h in list(hits):                                  # already in match order
                    if done >= a.fetch_text:
                        break
                    mod = portals.get(h.portal)
                    if not hasattr(mod, "fetch_text"):
                        continue
                    http.set_portal(h.portal)
                    try:
                        text = mod.fetch_text(http, h)
                    except (pc.WallError, pc.FetchError) as e:
                        shown.append((h, None, None, [f"text not fetched ({e}) → {h.url}"]))
                        done += 1
                        continue
                    if not text:
                        continue
                    n_file = len(shown) + 1
                    path = os.path.join(a.texts_dir, f"{h.portal}_{n_file}.txt")
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(f"# {h.title} | {h.date} | {h.page} | {h.url}\n\n{text}")
                    done += 1
                    if pc.recheck(h, text) and a.strict and pc.pf_state(h) == "fail":
                        h.extra["dropped_by_strict"] = True      # full text fails a check: removed below
                    level, snips = None, None
                    if matcher:               # re-check the whole text; centre the excerpt on the name
                        level, spans = matcher(text)
                        if pc.MATCH_RANK[level] < pc.match_rank(h):
                            h.extra["match"] = level
                        h.extra["text_match"] = level
                        snips = centred_context(text, spans)
                    if not snips:
                        snips = context(text, h.query) or [text[:400]]
                    shown.append((h, path, level, snips))
                if matcher:
                    hits = pc.sort_by_match(hits)
                hits = pc.sort_by_post_filter(hits)                  # marks may have changed after the re-check
                if a.strict:
                    gone = [h for h in hits if h.extra.get("dropped_by_strict")]
                    hits = [h for h in hits if not h.extra.get("dropped_by_strict")]
                    shown = [s for s in shown if s[0] not in gone]
                    if gone:
                        print(f"--strict: {len(gone)} fetched hit(s) dropped, the full text fails the check")
            recent = flag_recent(hits)
            md = write_results(hits, a.json, a.md)
            print()
            print(md if hits else "No hits.")
            privacy_note(recent)
            for h, path, level, snips in shown:
                n = hits.index(h) + 1
                if path is None:
                    print(f"#{n} {h.portal}: {snips[0]}")
                    continue
                tag = f" [match: {h.extra.get('match')}; in full text: {level}]" if level else ""
                print(f"\n#{n} {h.portal} — {h.title} ({h.date}, {h.page}){tag} → {path}")
                if level in ("place only", "unknown"):
                    print("   (name not found in the fetched text; excerpt is not about the person)")
                for sn in snips:
                    print(f"   … {sn} …")
    except KeyboardInterrupt:
        stop.held = True               # a second signal must not cut the saving short
        left = [p for p in portals if p not in found]
        pending = f"not finished: {', '.join(left)}" if left else "the run has not ended"
        if a.findings:
            unsaved.extend(pc.log_entry(p, a.query or a.name or "", params, "not finished: run interrupted",
                                        "newspaper_search.py", question=question,
                                        next_step=f"rerun with --portals {p}") for p in left)
            pc.append_findings(a.findings, unsaved)
        hits = arranged()
        if hits:
            print(pc.write_outputs(hits), flush=True)
        privacy_note(flag_recent(hits))
        if found and (a.json or a.md):
            write_results(hits, a.json, a.md, pending=pending)
        kept = ", ".join(x for x in (a.md, a.json, a.findings) if x) or "the table above"
        print(f"INTERRUPTED: {pending} (not \"no hits\"). Kept: {kept}", file=sys.stderr)
        return 130
    finally:
        for sig, old in old_handlers.items():
            signal.signal(sig, old)
    ran = [s for s in statuses.values() if s["state"] in ("ok", "none")]
    if a.findings:
        pc.append_findings(a.findings, unsaved)
        print(f"Logged {sum(len(s['queries']) for s in statuses.values())} queries to {a.findings}")
    return 0 if ran else 1


if __name__ == "__main__":
    sys.exit(main())
