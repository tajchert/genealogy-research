#!/usr/bin/env python3
"""Catalogue of record sources in Poland and abroad: find the right one, build its query URL, fetch it, re-check it.

Data: ../assets/sources/<region>.json (one JSON list per region; fields: ../references/sources-catalogue.md).

  record_sources.py --list --country NL --type death            which sources, how they are reachable
  record_sources.py --find "katyn cemetery"                      search id, name and coverage (accents and case ignored)
  record_sources.py --show nl-openarchives                      full recipe (filters, wildcards, paging, limits)
  record_sources.py --urls --country NL,BE --surname Nowak --from 1920 --to 1940     ready query links
      --from/--to is a range, --year one exact year; what a source cannot use is reported as "ignored"
  record_sources.py --fetch nl-openarchives --surname Nowak     run one query (robots.txt policy applies);
                                                                --out FILE saves long answers
  record_sources.py --check [id,id|all]                         live test: known name found, nonsense name not
  record_sources.py --validate                                  schema check, offline

Geneteka is never requested by this tool, in any mode: not by --fetch, --check, a query step or a redirect.
"""
import argparse
import gzip
import html
import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import unicodedata
import urllib.robotparser
import uuid
import zlib
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sources")
UA = "Mozilla/5.0 (compatible; genealogy-research-skill/1.0; polite research tool)"
AGENTS = ("genealogy-research-skill", "claude-user", "claude-code", "claude-searchbot", "claude")
TYPES = {"birth", "marriage", "death", "burial", "cemetery", "census", "migration", "military", "persecution",
         "newspaper", "obituary", "directory", "gazetteer", "tree", "probate", "naturalisation", "court",
         "land", "finding-aid"}
CONTENT = {"index", "scans", "index+scans", "fulltext", "finding-aid", "reference"}
LOGIN = {"none", "partial", "free", "paid", "unknown"}
AUTOMATION = {"api", "http", "browser", "manual"}
STATUS = {"verified", "partial", "blocked", "unverified"}
REQUIRED = ("id", "name", "url", "countries", "types", "content", "coverage", "login", "automation", "status",
            "checked", "recipe")
VARS = ("surname", "given", "place", "year", "from", "to", "page")
SLOT = re.compile(r"\{(\w+)\}")                 # VARS, {uuid}, and names captured by query.steps
OPTIONAL = re.compile(r"\[\[(.*?)\]\]")
NONSENSE = "Zzyxqwvk"
NEVER = ("geneteka.genealodzy.pl",)             # site rules: the user opens it by hand, no script request at all
WALL = re.compile(r"just a moment\.\.\.|cf-challenge|challenge-platform/h/|Request unsuccessful\. "
                  r"Incapsula|anubis_challenge|Making sure you're not a bot|/_sec/verify|px-captcha|"
                  r"Attention Required! \| Cloudflare|awsWafCookieDomainList|captcha-delivery\.com", re.I)


def load(region=None):
    out = []
    for fn in sorted(os.listdir(DATA)):
        if fn.endswith(".json") and region in (None, fn[:-5]):
            with open(os.path.join(DATA, fn), encoding="utf-8") as f:
                for s in json.load(f):
                    s["_region"] = fn[:-5]
                    out.append(s)
    return out


def fill(template, vals, enc="utf-8", quote=True):
    """{var} placeholders; an [[optional part]] is dropped when any variable inside it is missing."""
    def have(n):
        return vals.get(n) not in (None, "")

    def optional(m):
        return m.group(1) if all(have(n) for n in SLOT.findall(m.group(1))) else ""

    def one(m):
        v = str(vals[m.group(1)])
        return urllib.parse.quote(v, safe="", encoding=enc, errors="strict") if quote else v
    t = OPTIONAL.sub(optional, template)
    missing = sorted({n for n in SLOT.findall(t) if not have(n)})
    if missing:
        raise KeyError(", ".join(missing))
    return SLOT.sub(one, t)


def merged(q, vals):
    out = {**(q.get("defaults") or {}), **{k: v for k, v in vals.items() if v not in (None, "")}}
    slots = set(SLOT.findall(json.dumps([q["url"], q.get("body"), q.get("steps")])))
    if out.get("year") and "year" not in slots and not out.get("from") and not out.get("to"):
        out["from"] = out["to"] = out["year"]       # the source only knows ranges
    elif out.get("from") and out.get("from") == out.get("to") and "from" not in slots:
        out.setdefault("year", out["from"])         # the source only knows single years
    if q.get("page_size"):
        out["offset"] = str((max(int(out.get("page") or 1), 1) - 1) * q["page_size"])
    return out


def unused(q, vals):
    """Variables the user gave that no template sends: the answer is wider than asked."""
    given = {k for k in VARS if vals.get(k) not in (None, "")}
    have, sent = set(merged(q, vals)), set()

    def walk(x):
        if isinstance(x, dict):
            x = list(x.values())
        if isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str):
            sent.update(SLOT.findall(OPTIONAL.sub(
                lambda m: m.group(1) if set(SLOT.findall(m.group(1))) & set(VARS) <= have else "", x)))
    for part in [*(q.get("steps") or []), q]:
        walk([part["url"], part.get("body"), part.get("headers")])
    if "year" in sent and vals.get("from") == vals.get("to"):
        sent |= {"from", "to"}
    if {"from", "to"} <= sent:
        sent.add("year")
    if "offset" in sent:
        sent.add("page")
    return sorted(given - sent)


def request_for(q, vals):
    """q: a query or one of its steps -> (method, url, body bytes or None, headers)"""
    vals = merged(q, vals)
    enc = q.get("encoding", "utf-8")
    url, body = fill(q["url"], vals, enc), None
    headers = {k: fill(v, vals, quote=False) for k, v in (q.get("headers") or {}).items()}
    if q.get("body") is not None:
        b = q["body"]
        if isinstance(b, str):
            body = fill(b, vals, enc).encode(enc)
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:                                       # JSON body: fill string leaves
            def walk(x):
                if isinstance(x, dict):
                    return {k: walk(v) for k, v in x.items()}
                if isinstance(x, list):             # {"$if": "given", ...}: item dropped without --given
                    return [walk({k: w for k, w in v.items() if k != "$if"} if isinstance(v, dict) else v)
                            for v in x if not isinstance(v, dict) or "$if" not in v or vals.get(v["$if"])]
                if not isinstance(x, str):
                    return x
                v = fill(x, vals, quote=False)
                return int(v) if x in ("{page}", "{offset}") and v.isdigit() else v
            body = json.dumps(walk(b), ensure_ascii=False).encode()
            headers.setdefault("Content-Type", "application/json")
    return q.get("method", "POST" if body is not None else "GET"), url, body, headers


def never(url):
    """True for a host no request may reach, whatever the source entry or --robots says."""
    try:
        host = urllib.parse.unquote(urllib.parse.urlsplit(url.strip()).hostname or "")
        # full-width letters and ideographic full stops reach the same server: compare what DNS would get
        host = unicodedata.normalize("NFKC", host).rstrip(".。")
        host = host.encode("idna").decode("ascii").lower().rstrip(".")
    except (ValueError, UnicodeError):
        return True                                 # a host that cannot be read is refused
    return any(host == n or host.endswith("." + n) for n in NEVER)


class NoForbiddenRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if never(newurl):
            raise urllib.error.URLError(f"redirect to a never-scripted site refused: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_robots = {}


def robots_ok(url, mode):
    if never(url):
        return False
    if mode == "ignore":
        return True
    p = urllib.parse.urlsplit(url)
    origin = f"{p.scheme}://{p.netloc}"
    if origin not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": "genealogy-research-skill/1.0"})
            with urllib.request.build_opener(NoForbiddenRedirect).open(req, timeout=20) as r:
                rp.parse(_decode(r.read(500_000), r.headers).splitlines())
        except urllib.error.HTTPError as e:
            rp = "down" if e.code >= 500 else None
        except Exception:
            rp = None                               # none or unreachable: no rules, the request itself will tell
        _robots[origin] = rp
    rp = _robots[origin]
    if rp == "down":                                # rules unknown: strict stays out, explicit needs a named ban
        return mode != "strict"
    if rp is None:
        return True
    if mode == "strict":
        return all(rp.can_fetch(a, url) for a in AGENTS)
    path = urllib.parse.quote(urllib.parse.unquote(p.path or "/")) + ("?" + p.query if p.query else "")
    named, star = [], []
    for e in list(rp.entries) + ([rp.default_entry] if rp.default_entry else []):
        names = {u.lower().split("/")[0].strip() for u in e.useragents}
        if names & set(AGENTS):
            named.append(e)
        elif "*" in names:
            star.append(e)
    if named:                                       # a group for us overrides the * group
        return all(e.allowance(path) for e in named)
    return not any(not e.allowance("/") and not e.allowance(path) for e in star)


def _decode(raw, headers):
    enc = (headers.get("Content-Encoding") or "").lower()
    if enc == "gzip":
        raw = gzip.decompress(raw)
    elif enc == "deflate":
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            raw = zlib.decompress(raw, -15)
    m = re.search(r"charset=[\"']?([\w-]+)", headers.get("Content-Type") or "") or \
        re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", raw[:4000], re.I)
    cs = m.group(1) if m else "utf-8"
    cs = cs.decode() if isinstance(cs, bytes) else cs
    try:
        return raw.decode(cs, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def _send(opener, q, vals, mode, timeout):
    method, url, body, headers = request_for(q, vals)
    if never(url):
        return "manual", f"never scripted, open it by hand: {url}"
    if not robots_ok(url, mode):
        return "robots", url
    h = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Accept": "*/*", **headers}
    try:
        with opener.open(urllib.request.Request(url, data=body, headers=h, method=method), timeout=timeout) as r:
            text = _decode(r.read(20_000_000), r.headers)
    except urllib.error.HTTPError as e:
        text = ""
        try:
            text = _decode(e.read(200_000), e.headers)
        except Exception:
            pass
        if q.get("error") and re.search(q["error"], text, re.I):
            return "refused", text[:300]
        return ("wall" if WALL.search(text) else f"HTTP {e.code}"), url
    except Exception as e:
        return "error", f"{type(e).__name__}: {e} {url}"
    if len(text) < 60_000 and WALL.search(text) or len(text) < 5_000 and "_Incapsula_Resource" in text:
        return "wall", url
    if q.get("error") and re.search(q["error"], text[:5_000], re.I):
        return "refused", text[:300]                # HTTP 200, but the site declined the query
    return "ok", text


def fetch(s, vals, mode, timeout=60):
    """-> (state, text); state: ok | robots | wall | HTTP <code> | error

    query.steps: requests sent first in the same cookie session, each {url, method?, body?, headers?, grab?};
    grab {name: regex with one group} captures a form token or public key for later {name} slots."""
    q = s["query"]
    vals = merged(q, vals)
    if q.get("steps"):
        vals["uuid"] = str(uuid.uuid4())
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
                                         NoForbiddenRedirect)
    for step in q.get("steps") or []:
        state, text = _send(opener, step, vals, mode, timeout)
        if state != "ok":
            return state, text
        for name, rx in (step.get("grab") or {}).items():
            m = re.search(rx, text, re.S)
            if not m:
                return "error", f"step {step['url']}: {name} not found"
            vals[name] = html.unescape(m.group(1))
    return _send(opener, q, vals, mode, timeout)


def forbidden(s):
    q = s.get("query") or {}
    return any(never(u) for u in [s.get("url"), *[p.get("url") for p in [q, *(q.get("steps") or [])]]] if u)


def check(s, mode, timeout=30):
    if forbidden(s):
        return "skip", "never scripted: check by hand"
    t = s.get("test")
    if not t or s["automation"] not in ("api", "http"):
        return "skip", f"{s['automation']}: check by hand"
    vals = t.get("vars") or {}
    for wait in (0, 4):                             # one retry: slow or flaky answers are not failures yet
        time.sleep(wait)
        state, text = fetch(s, vals, mode, timeout)
        if state == "ok" or state in ("robots", "wall"):
            break
    if state != "ok":
        return state, text
    if not re.search(t["expect"], text, re.I | re.S):
        return "FAIL", f"expected /{t['expect']}/ not in {len(text)} chars"
    if t.get("control", True) and vals.get("surname"):
        time.sleep(1.5)
        cstate, ctext = fetch(s, {**vals, "surname": NONSENSE}, mode, timeout)
        if cstate == "ok" and re.search(t["expect"], ctext, re.I | re.S):
            return "FAIL", "the nonsense surname matches too: the filter is ignored or the pattern is too loose"
        if cstate != "ok" and not cstate.startswith("HTTP 4"):
            return "FAIL", f"control query: {cstate}"
    return "ok", ""


def validate(sources):
    errs, seen = [], {}
    for s in sources:
        sid = s.get("id", "?")
        def bad(msg):
            errs.append(f"{s['_region']}/{sid}: {msg}")
        for k in REQUIRED:
            if s.get(k) in (None, "", []):
                bad(f"missing {k}")
        if sid in seen:
            bad(f"duplicate id (also in {seen[sid]})")
        seen[sid] = s["_region"]
        for k, allowed in (("content", CONTENT), ("login", LOGIN), ("automation", AUTOMATION), ("status", STATUS)):
            if s.get(k) not in allowed:
                bad(f"{k}={s.get(k)!r}, use one of {sorted(allowed)}")
        for x in set(s.get("types") or []) - TYPES:
            bad(f"unknown type {x!r}")
        for c in s.get("countries") or []:
            if not re.fullmatch(r"[A-Z]{2}|\*", c):
                bad(f"country {c!r} is not ISO alpha-2 or *")
        if not re.fullmatch(r"\d{4}-\d\d", str(s.get("checked"))):
            bad("checked must be YYYY-MM")
        if not isinstance(s.get("recipe"), str):
            bad("recipe must be one string")
        if not isinstance(s.get("tricks") or [], list):
            bad("tricks must be a list")
        q = s.get("query")
        if forbidden(s) and (s.get("automation") != "manual" or s.get("test") or (q or {}).get("steps")):
            bad("never-scripted site: automation must be manual, without test or query.steps")
        if s.get("automation") in ("api", "http") and s.get("status") == "verified":
            if not q or not s.get("test"):
                bad("verified api/http source needs query and test")
        if q:
            try:
                grabbed = {n: "x" for st in q.get("steps") or [] for n in ["uuid", *(st.get("grab") or {})]}
                for part in [*(q.get("steps") or []), q]:
                    request_for(part, {**merged(q, (s.get("test") or {}).get("vars") or dict.fromkeys(VARS, "1900")),
                                       **grabbed})
            except KeyError as e:
                bad(f"query needs {e} which test.vars lacks")
            except Exception as e:
                bad(f"query: {type(e).__name__} {e}")
        if s.get("test"):
            try:
                re.compile(s["test"]["expect"])
            except (KeyError, re.error) as e:
                bad(f"test.expect: {e!r}")
        if q and set(q.get("defaults") or {}) - {"page"}:
            bad("query.defaults may only set page: other defaults narrow a search unseen")
    return errs


def fold(text):
    """Lower case without accents: "Łódź" -> "lodz"."""
    text = unicodedata.normalize("NFKD", text.casefold().translate(str.maketrans("łđø", "ldo")))
    return "".join(c for c in text if not unicodedata.combining(c))


def find(sources, text):
    """Sources whose id, name or coverage holds every word of text."""
    words = fold(text).split()
    return [s for s in sources
            if words and all(w in fold(" ".join((s["id"], s["name"], s["coverage"]))) for w in words)]


def select(sources, a):
    cs = {c.strip().upper() for c in (a.country or "").split(",") if c.strip()}

    def ok(s):
        ts = {t.strip() for t in (a.type or "").split(",") if t.strip()}
        if cs and not cs & set(s["countries"]) and "*" not in s["countries"]:
            return False
        if ts and not ts & set(s["types"]):
            return False
        if a.auto and (s["automation"] not in ("api", "http") or s["login"] not in ("none", "partial")
                       or s["status"] != "verified"):
            return False
        if a.no_login and s["login"] not in ("none", "partial"):
            return False
        return True
    rank = {"api": 0, "http": 1, "browser": 2, "manual": 3}
    st = {"verified": 0, "partial": 1, "unverified": 2, "blocked": 3}
    # a source's first country is its home: with --country those sources come before the ones that only also cover it
    return sorted((s for s in sources if ok(s)),
                  key=lambda s: ("*" in s["countries"], bool(cs) and s["countries"][0] not in cs, st[s["status"]],
                                 rank[s["automation"]], s["id"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    act = ap.add_mutually_exclusive_group(required=True)
    act.add_argument("--list", action="store_true", help="matching sources, best reachable first")
    act.add_argument("--find", metavar="TEXT", help="search id, name and coverage; accents and case ignored")
    act.add_argument("--show", metavar="ID", help="everything known about one source")
    act.add_argument("--urls", action="store_true", help="filled query links for every matching source")
    act.add_argument("--fetch", metavar="ID", help="run one query and print the response")
    act.add_argument("--check", nargs="?", const="all", metavar="IDS", help="live test of api/http sources")
    act.add_argument("--validate", action="store_true", help="offline schema check")
    ap.add_argument("--country", help="ISO codes, comma separated (worldwide sources are always included)")
    ap.add_argument("--type", help="comma separated: " + ", ".join(sorted(TYPES)))
    ap.add_argument("--region", help="only this data file (e.g. nordics)")
    ap.add_argument("--auto", action="store_true", help="only verified sources a script can query without login")
    ap.add_argument("--no-login", action="store_true", help="only sources searchable without an account")
    for v in VARS:
        ap.add_argument("--" + v, dest="v_" + v)
    ap.add_argument("--out", metavar="FILE", help="write the --fetch answer to a file")
    ap.add_argument("--max-chars", type=int, metavar="N", help="print only the first N characters of a --fetch answer")
    ap.add_argument("--robots", choices=("strict", "explicit", "ignore"), default="explicit",
                    help="the user's meta.automation choice (default explicit)")
    ap.add_argument("--json", action="store_true", help="JSON output for --list, --urls and --check")
    a = ap.parse_args()
    sources = load(a.region)
    vals = {v: getattr(a, "v_" + v) for v in VARS}
    by_id = {s["id"]: s for s in sources}

    if a.validate:
        errs = validate(sources)
        print("\n".join(errs) or f"OK: {len(sources)} sources")
        return 1 if errs else 0
    if a.show or a.fetch:
        s = by_id.get(a.show or a.fetch)
        if not s:
            ap.error(f"no source {a.show or a.fetch!r}; see --list")
        if a.show:
            print(json.dumps({k: v for k, v in s.items() if k != "_region"}, ensure_ascii=False, indent=2))
            return 0
        if not s.get("query"):
            ap.error(f"{s['id']} has no query template: {s['recipe']}")
        if s["automation"] not in ("api", "http") or forbidden(s):
            ap.error(f"{s['id']} is manual-only; open {s['url']}" if forbidden(s)
                     else f"{s['id']} is {s['automation']}-only; open {s['url']}")
        try:
            state, text = fetch(s, vals, a.robots)
        except KeyError as e:
            ap.error(f"{s['id']} needs --{e.args[0]}")
        except UnicodeEncodeError as e:
            ap.error(f"{s['id']} cannot take {e.object[e.start:e.end]!r}: spell the name without it")
        extra = unused(s["query"], vals)
        if extra:
            print("ignored by this source: " + ", ".join("--" + v for v in extra), file=sys.stderr)
        if state != "ok":
            print(f"{state}: {text}", file=sys.stderr)
            return 1
        print(f"ok: {len(text)} characters" + (f"; limits: {s['limits']}" if s.get("limits") else ""), file=sys.stderr)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            print(text[:a.max_chars] if a.max_chars else text)
        return 0
    if a.check:
        ids = None if a.check == "all" else a.check.split(",")
        for i in ids or []:
            if i not in by_id:
                ap.error(f"no source {i!r}")
        todo = [by_id[i] for i in ids] if ids else select(sources, a)
        # sites run in parallel, sources on one site one after another
        sites, res = {}, {}
        for s in todo:
            u = (s.get("query") or {}).get("url") or s["url"]
            sites.setdefault(urllib.parse.urlsplit(u).netloc.split(":")[0], []).append(s)

        def run_site(group):
            for i, s in enumerate(group):
                res[s["id"]] = check(s, a.robots)
                if i + 1 < len(group) and res[s["id"]][0] != "skip":
                    time.sleep(1.5)
        with ThreadPoolExecutor(24) as ex:
            list(ex.map(run_site, sites.values()))
        res = [res[s["id"]] for s in todo]
        if a.json:
            print(json.dumps([{"id": s["id"], "state": r[0], "note": r[1]} for s, r in zip(todo, res)], indent=1))
        else:
            for s, (state, note) in zip(todo, res):
                print(f"{state:9} {s['id']:34} {note[:200]}")
        return 1 if any(r[0] not in ("ok", "skip") for r in res) else 0

    rows = []
    if a.find is not None:
        sources = find(sources, a.find)
    for s in select(sources, a):
        row = {k: s[k] for k in ("id", "name", "countries", "types", "content", "login", "automation", "status")}
        row["url"], row["coverage"] = s["url"], s["coverage"]
        if a.urls:
            row["query"], row["note"] = s["url"], "open and search by hand"
            q = s.get("query")
            if q:
                try:
                    if q.get("steps"):
                        row["note"] = f"needs a session — use --fetch {s['id']}"
                    else:
                        method, url, body, _ = request_for(q, vals)
                        row["query"] = url if body is None else s["url"]
                        row["note"] = "" if body is None else f"{method} — use --fetch {s['id']}"
                    extra = unused(q, vals)
                    if extra:
                        row["note"] += ("; " if row["note"] else "") + "ignores " + ", ".join("--" + v for v in extra)
                except KeyError as e:
                    row["note"] = f"needs --{e.args[0]}"
                except UnicodeEncodeError as e:
                    row["note"] = f"cannot take {e.object[e.start:e.end]!r}"
        rows.append(row)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    elif a.urls:
        for r in rows:
            print(f"- **{r['name']}** ({r['automation']}, login {r['login']}): {r['query']}"
                  + (f" — {r['note']}" if r["note"] else ""))
    else:
        for r in rows:
            print(f"{r['id']:34} {r['automation']:8} login:{r['login']:8} {r['status']:10} "
                  f"{','.join(r['countries'])[:20]:20} {r['name']} — {r['coverage'][:110]}")
        print(f"{len(rows)} sources")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
