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
  newspaper_search.py --name "Jan Kowalski" --place Siedlce --years 1900-1939
  newspaper_search.py --name "Anna Kowalska" --maiden "Anna Nowak" --fetch-text 3 --md hits.md
  newspaper_search.py --query '"Jana Kowalskiego"' --portals polona --findings findings.json
  newspaper_search.py --list
  newspaper_search.py --name "Jan Kowalski" --offline   # replay test fixtures, no network

Exit code 0 if any portal ran, 1 if none could. Standard library only.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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


def make_matcher(name, maiden=None, place=None):
    persons = [person_forms(n) for n in (name, maiden) if n and n.strip()]
    places = place_forms(place)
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", help='"Given Surname" (expanded with name_forms.py)')
    ap.add_argument("--maiden", help='maiden name as "Given Surname" (adds one query)')
    ap.add_argument("--query", help="raw query, sent as is to every portal (instead of --name)")
    ap.add_argument("--place", help="place name; adapters that can will narrow to it")
    ap.add_argument("--max-queries", type=int, default=3, help="max queries per portal (default 3)")
    ap.add_argument("--fetch-text", type=int, default=0, metavar="N",
                    help="save OCR text of the top N hits to texts/<portal>_<n>.txt and print the context")
    ap.add_argument("--texts-dir", default="texts")
    pc.add_common_args(ap)
    a = ap.parse_args(argv)
    portals = pc.select_portals("newspaper", a.portals)
    if a.list:
        pc.print_portal_list(portals)
        return 0
    if not (a.name or a.query):
        ap.error("give --name or --query")
    years = pc.parse_years(a.years)

    def queries_for(mod):
        if a.query:
            return [a.query]
        return name_queries(a.name, a.maiden, mod.PORTAL.get("syntax"), a.max_queries)

    matcher = make_matcher(a.name, a.maiden, a.place) if a.name else None
    shown = []          # (hit, path, level, snippets) of the texts fetched
    with pc.make_http(a) as http:
        hits, statuses = pc.run_portals(http, portals, queries_for, years=years, place=a.place,
                                        limit=a.limit, mode="newspaper")
        if matcher:
            hits = pc.sort_by_match(annotate(hits, matcher))     # name matches first; unmatched are kept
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
        print()
        print(pc.write_outputs(hits, a.json, a.md) if hits else "No hits.")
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
    ran = [s for s in statuses.values() if s["state"] in ("ok", "none")]
    if a.findings:
        params = f"years {a.years or 'any'}; place {a.place or '-'}; limit {a.limit}"
        pc.append_findings(a.findings, pc.findings_log_entries(
            statuses, params, "newspaper_search.py", question=f"newspaper mentions of {a.name or a.query}"))
        print(f"Logged {sum(len(s['queries']) for s in statuses.values())} queries to {a.findings}")
    return 0 if ran else 1


if __name__ == "__main__":
    sys.exit(main())
