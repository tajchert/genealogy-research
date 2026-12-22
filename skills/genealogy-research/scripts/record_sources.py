#!/usr/bin/env python3
"""Catalogue of record sources outside Poland: find the right one, build its query URL, fetch it, re-check it.

Data: ../assets/sources/<region>.json (one JSON list per region; fields: ../references/sources-catalogue.md).

  record_sources.py --list --country NL --type death            which sources, how they are reachable
  record_sources.py --show nl-openarchives                      full recipe (filters, wildcards, paging, limits)
  record_sources.py --urls --country NL,BE --surname Nowak --from 1920 --to 1940     ready query links
  record_sources.py --fetch nl-openarchives --surname Nowak     run one query (robots.txt policy applies)
  record_sources.py --check [id,id|all]                         live test: known name found, nonsense name not
  record_sources.py --validate                                  schema check, offline
"""
import argparse
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import zlib
from concurrent.futures import ThreadPoolExecutor

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sources")
UA = "Mozilla/5.0 (compatible; genealogy-research-skill/1.0; polite research tool)"
AGENTS = ("genealogy-research-skill", "claude-user", "claude-code", "claude-searchbot")
TYPES = {"birth", "marriage", "death", "burial", "cemetery", "census", "migration", "military", "persecution",
         "newspaper", "obituary", "directory", "gazetteer", "tree", "probate", "naturalisation", "court",
         "land", "finding-aid"}
CONTENT = {"index", "scans", "index+scans", "fulltext", "finding-aid", "reference"}
LOGIN = {"none", "partial", "free", "paid"}
AUTOMATION = {"api", "http", "browser", "manual"}
STATUS = {"verified", "partial", "blocked", "unverified"}
REQUIRED = ("id", "name", "url", "countries", "types", "content", "coverage", "login", "automation", "status",
            "checked", "recipe")
VARS = ("surname", "given", "place", "from", "to", "page")
NONSENSE = "Zzyxqwvk"
WALL = re.compile(r"just a moment\.\.\.|cf-challenge|challenge-platform/h/|_Incapsula_Resource|Request unsuccessful\. "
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
    def sub(text):
        def one(m):
            v = str(vals[m.group(1)])
            return urllib.parse.quote(v, safe="", encoding=enc, errors="replace") if quote else v
        return re.sub(r"\{(%s)\}" % "|".join(VARS), one, text)

    def optional(m):
        need = re.findall(r"\{(%s)\}" % "|".join(VARS), m.group(1))
        return m.group(1) if all(vals.get(n) not in (None, "") for n in need) else ""
    t = re.sub(r"\[\[(.*?)\]\]", optional, template)
    missing = [n for n in re.findall(r"\{(%s)\}" % "|".join(VARS), t) if vals.get(n) in (None, "")]
    if missing:
        raise KeyError(", ".join(sorted(set(missing))))
    return sub(t)


def request_for(s, vals):
    """-> (method, url, body bytes or None, headers)"""
    q = s.get("query") or {}
    vals = {**(q.get("defaults") or {}), **{k: v for k, v in vals.items() if v not in (None, "")}}
    enc = q.get("encoding", "utf-8")
    url, headers, body = fill(q["url"], vals, enc), dict(q.get("headers") or {}), None
    if q.get("body") is not None:
        b = q["body"]
        if isinstance(b, str):
            body = fill(b, vals, enc).encode(enc)
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        else:                                       # JSON body: fill string leaves
            def walk(x):
                if isinstance(x, dict):
                    return {k: walk(v) for k, v in x.items()}
                if isinstance(x, list):
                    return [walk(v) for v in x]
                return fill(x, vals, quote=False) if isinstance(x, str) else x
            body = json.dumps(walk(b), ensure_ascii=False).encode()
            headers.setdefault("Content-Type", "application/json")
    return q.get("method", "POST" if body is not None else "GET"), url, body, headers


_robots = {}


def robots_ok(url, mode):
    if mode == "ignore":
        return True
    p = urllib.parse.urlsplit(url)
    origin = f"{p.scheme}://{p.netloc}"
    if origin not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": "genealogy-research-skill/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                rp.parse(_decode(r.read(500_000), r.headers).splitlines())
        except Exception:
            rp = None                               # none or unreachable: no rules, the request itself will tell
        _robots[origin] = rp
    rp = _robots[origin]
    if rp is None:
        return True
    if mode == "strict":
        return all(rp.can_fetch(a, url) for a in AGENTS)
    path = urllib.parse.quote(p.path or "/") + ("?" + p.query if p.query else "")
    for e in list(rp.entries) + ([rp.default_entry] if rp.default_entry else []):
        names = {u.lower().split("/")[0].strip() for u in e.useragents}
        if names & set(AGENTS) and not e.allowance(path):
            return False
        if "*" in names and not e.allowance("/") and not e.allowance(path):
            return False
    return True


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


def fetch(s, vals, mode, timeout=60):
    """-> (state, text); state: ok | robots | wall | HTTP <code> | error"""
    method, url, body, headers = request_for(s, vals)
    if not robots_ok(url, mode):
        return "robots", url
    h = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate", "Accept": "*/*", **headers}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=h, method=method),
                                    timeout=timeout) as r:
            text = _decode(r.read(20_000_000), r.headers)
    except urllib.error.HTTPError as e:
        text = ""
        try:
            text = _decode(e.read(200_000), e.headers)
        except Exception:
            pass
        return ("wall" if WALL.search(text) else f"HTTP {e.code}"), url
    except Exception as e:
        return "error", f"{type(e).__name__}: {e} {url}"
    if len(text) < 60_000 and WALL.search(text):
        return "wall", url
    return "ok", text


def check(s, mode):
    t = s.get("test")
    if not t or s["automation"] not in ("api", "http"):
        return "skip", f"{s['automation']}: check by hand"
    vals = t.get("vars") or {}
    state, text = fetch(s, vals, mode)
    if state != "ok":
        return state, text
    if not re.search(t["expect"], text, re.I | re.S):
        return "FAIL", f"expected /{t['expect']}/ not in {len(text)} chars"
    if t.get("control", True) and vals.get("surname"):
        time.sleep(1.5)
        cstate, ctext = fetch(s, {**vals, "surname": NONSENSE}, mode)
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
        q = s.get("query")
        if s.get("automation") in ("api", "http") and s.get("status") == "verified":
            if not q or not s.get("test"):
                bad("verified api/http source needs query and test")
        if q:
            try:
                request_for(s, (s.get("test") or {}).get("vars") or {v: "1900" for v in VARS})
            except KeyError as e:
                bad(f"query needs {e} which test.vars lacks")
            except Exception as e:
                bad(f"query: {type(e).__name__} {e}")
        if s.get("test"):
            try:
                re.compile(s["test"]["expect"])
            except (KeyError, re.error) as e:
                bad(f"test.expect: {e!r}")
    return errs


def select(sources, a):
    def ok(s):
        cs = {c.strip().upper() for c in (a.country or "").split(",") if c.strip()}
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
    return sorted((s for s in sources if ok(s)), key=lambda s: ("*" in s["countries"], st[s["status"]],
                                                              rank[s["automation"]], s["id"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    act = ap.add_mutually_exclusive_group(required=True)
    act.add_argument("--list", action="store_true", help="matching sources, best reachable first")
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
        if s["automation"] not in ("api", "http"):
            ap.error(f"{s['id']} is {s['automation']}-only; open {s['url']}")
        try:
            state, text = fetch(s, vals, a.robots)
        except KeyError as e:
            ap.error(f"{s['id']} needs --{e.args[0]}")
        print(text if state == "ok" else f"{state}: {text}", file=sys.stdout if state == "ok" else sys.stderr)
        return 0 if state == "ok" else 1
    if a.check:
        ids = None if a.check == "all" else a.check.split(",")
        for i in ids or []:
            if i not in by_id:
                ap.error(f"no source {i!r}")
        todo = [by_id[i] for i in ids] if ids else select(sources, a)
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(lambda s: check(s, a.robots), todo))
        if a.json:
            print(json.dumps([{"id": s["id"], "state": r[0], "note": r[1]} for s, r in zip(todo, res)], indent=1))
        else:
            for s, (state, note) in zip(todo, res):
                print(f"{state:9} {s['id']:34} {note[:200]}")
        return 1 if any(r[0] not in ("ok", "skip") for r in res) else 0

    rows = []
    for s in select(sources, a):
        row = {k: s[k] for k in ("id", "name", "countries", "types", "content", "login", "automation", "status")}
        row["url"], row["coverage"] = s["url"], s["coverage"]
        if a.urls:
            row["query"], row["note"] = s["url"], "open and search by hand"
            q = s.get("query")
            if q:
                try:
                    method, url, body, _ = request_for(s, vals)
                    row["query"] = url
                    row["note"] = "" if body is None else f"{method} — use --fetch {s['id']}"
                except KeyError as e:
                    row["note"] = f"needs --{e.args[0]}"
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
