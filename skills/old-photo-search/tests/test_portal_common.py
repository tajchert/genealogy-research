import argparse
import http.server
import io
import json
import os
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.parse
from unittest import mock

import harness  # noqa: F401  (puts scripts/ on sys.path)
import portal_common as pc


class Handler(http.server.BaseHTTPRequestHandler):
    counts = {}

    def log_message(self, *a):
        pass

    def do_GET(self):
        n = Handler.counts[self.path] = Handler.counts.get(self.path, 0) + 1
        if self.path.startswith("/flaky") and n < 3:
            return self._send(503, "busy")
        if self.path.startswith("/ratelimit") and n < 2:
            return self._send(429, "slow down", {"Retry-After": "0"})
        if self.path.startswith("/wall"):
            return self._send(403, "<html><title>Just a moment...</title>cf_chl_opt</html>")
        if self.path.startswith("/challenge"):
            return self._send(int(self.path[10:13]), "<html><title>Just a moment...</title>cf_chl_opt</html>",
                              {"Content-Type": "text/html"})
        if self.path.startswith("/go?"):
            return self._send(302, "", {"Location": urllib.parse.unquote(self.path[4:])})
        if self.path.startswith("/missing"):
            return self._send(404, "nope")
        if self.path.startswith("/slow"):
            time.sleep(1.5)
        return self._send(200, json.dumps({"ok": True, "path": self.path, "n": n}),
                          {"Content-Type": "application/json; charset=utf-8"})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        return self._send(200, json.dumps({"echo": json.loads(body)}), {"Content-Type": "application/json"})

    def _send(self, code, body, headers=None):
        data = body.encode()
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class HttpTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def http(self, **kw):
        kw.setdefault("min_interval", 0)
        kw.setdefault("backoff", (0, 0, 0))
        kw.setdefault("timeout", 5)
        return pc.Http(**kw)

    def test_get_bytes_challenge_is_a_wall_after_one_request(self):
        for code in (403, 503):
            h = self.http()
            with self.assertRaises(pc.WallError):
                h.get_bytes(f"{self.base}/challenge{code}")
            self.assertEqual(h.stats["requests"], 1, code)

    def test_only_web_addresses(self):
        h = self.http()
        for url in ("file:///etc/hosts", "ftp://127.0.0.1/x", "data:text/plain,x"):
            for call in (h.get_text, h.get_bytes):
                with self.assertRaises(pc.FetchError, msg=url) as got:
                    call(url)
                self.assertIn("only http", str(got.exception))
            if not url.startswith("data"):
                with self.assertRaises(pc.FetchError, msg=url):
                    h.get_text(f"{self.base}/go?{urllib.parse.quote(url, safe='')}")

    def test_redirect_to_another_host_is_checked_and_paced(self):
        other = self.base.replace("127.0.0.1", "localhost") + "/target-a"
        go = f"{self.base}/go?{urllib.parse.quote(other, safe='')}"
        for call in ("get_text", "get_bytes"):
            h, checked, paced = self.http(), [], []

            def check(url, checked=checked):
                checked.append(url)
                if url.startswith("http://localhost"):
                    raise pc.WallError(url, "robots.txt blocks this path")
            h._robots_check, h._pace = check, paced.append
            before = Handler.counts.get("/target-a", 0)
            with self.assertRaises(pc.WallError):
                getattr(h, call)(go)
            self.assertEqual(Handler.counts.get("/target-a", 0), before, call)     # never fetched
            self.assertIn(other, checked)
        h, paced = self.http(), []
        h._pace = paced.append
        h.get_text(go)
        self.assertEqual(paced, [go, other])

    def test_get_json_and_params(self):
        d = self.http().get_json(self.base + "/a", params={"q": "Siedlce", "x": 1})
        self.assertTrue(d["ok"])
        self.assertIn("q=Siedlce", d["path"])

    def test_post_json(self):
        self.assertEqual(self.http().post_json(self.base + "/p", {"a": 1})["echo"], {"a": 1})

    def test_retry_on_5xx_and_429(self):
        h = self.http()
        self.assertEqual(h.get_json(self.base + "/flaky")["n"], 3)
        self.assertEqual(h.get_json(self.base + "/ratelimit")["n"], 2)
        self.assertEqual(h.stats["retries"], 3)

    def test_timeout_is_slow_error(self):
        with self.assertRaises(pc.FetchError) as cm:
            self.http(timeout=0.5, retries=1).get_text(self.base + "/slow")
        self.assertTrue(cm.exception.slow)
        self.assertEqual(cm.exception.tries, 2)
        self.assertIn("retried 1x", str(cm.exception))

    def test_404_not_retried(self):
        h = self.http()
        with self.assertRaises(pc.FetchError) as cm:
            h.get_text(self.base + "/missing")
        self.assertFalse(cm.exception.slow)
        self.assertEqual(cm.exception.status, 404)
        self.assertEqual(h.stats["retries"], 0)

    def test_wall(self):
        with self.assertRaises(pc.WallError) as cm:
            self.http().get_text(self.base + "/wall")
        self.assertTrue(cm.exception.url.endswith("/wall"))

    def test_pacing(self):
        h = self.http(min_interval=0.3)
        t = time.monotonic()
        h.get_text(self.base + "/p1")
        h.get_text(self.base + "/p2")
        self.assertGreaterEqual(time.monotonic() - t, 0.3)

    def test_offline_without_fixtures(self):
        ap = argparse.ArgumentParser()
        pc.add_common_args(ap)
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "none")
            with self.assertRaises(SystemExit) as e:
                pc.make_http(ap.parse_args(["--offline", missing]))
            self.assertIn(missing, str(e.exception))
            self.assertIn("run without --offline", str(e.exception))
            self.assertTrue(pc.make_http(ap.parse_args(["--offline", tmp])).offline)

    def test_cache_record_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache, rec = os.path.join(tmp, "c"), os.path.join(tmp, "fx")
            h = self.http(cache_dir=cache)
            a = h.get_json(self.base + "/cached")
            b = h.get_json(self.base + "/cached")
            self.assertEqual(a, b)
            self.assertEqual(h.stats["cache_hits"], 1)
            r = self.http(record_dir=rec)
            r.set_portal("demo")
            live = r.post_json(self.base + "/p", {"q": "x"})
            self.assertEqual(len(os.listdir(os.path.join(rec, "demo"))), 1)
            off = pc.Http(offline=True, fixtures_dir=rec)
            self.assertEqual(off.post_json(self.base + "/p", {"q": "x"}), live)
            with self.assertRaises(pc.OfflineMiss):
                off.get_text(self.base + "/never-recorded")


class HelpersTest(unittest.TestCase):
    def test_detect_wall(self):
        self.assertTrue(pc.detect_wall("<script src=/_Incapsula_Resource?x></script>", {}))
        self.assertTrue(pc.detect_wall("<html><title>Just a moment...</title></html>", {}))
        self.assertTrue(pc.detect_wall("", {"cf-mitigated": "challenge"}))
        self.assertTrue(pc.detect_wall('<script src="/cdn-cgi/challenge-platform/h/b/orchestrate/chl_page/v1">', {}))
        self.assertFalse(pc.detect_wall('<script src="/cdn-cgi/challenge-platform/scripts/jsd/main.js">', {}))
        self.assertTrue(pc.detect_wall('<div class="g-recaptcha"></div>', {}))
        self.assertFalse(pc.detect_wall("<html><title>Polona</title><p>Siedlce</p></html>", {}))
        big = "<p>" + "Kronika " * 2000 + '</p><div class="g-recaptcha"></div>'
        self.assertFalse(pc.detect_wall(big, {}))  # a form CAPTCHA on a real content page

    def test_detect_wall_fbc_proof_of_work(self):
        page = ("<!DOCTYPE html><html><head>\n  <title>High Load - Verifying Browser</title></head><body>"
                "<h2>Site is under high load</h2><p>Please wait while we verify your browser.</p></body></html>")
        self.assertTrue(pc.detect_wall(page))
        for ordinary in ("<title>Browser requirements</title><p>Use a current browser.</p>",
                         "<title>FBC</title><p>Verifying browser support under high load.</p>"):
            self.assertFalse(pc.detect_wall(ordinary), ordinary)

    def test_parse_years(self):
        self.assertEqual(pc.parse_years("1900-1939"), (1900, 1939))
        self.assertEqual(pc.parse_years("1905"), (1905, 1905))
        self.assertEqual(pc.parse_years("-1939"), (None, 1939))
        self.assertIsNone(pc.parse_years(None))
        with self.assertRaises(ValueError):
            pc.parse_years("abc")

    def test_outputs_and_findings(self):
        hits = [pc.Hit("polona", "q", "Title | pipe", "https://x/1", date="1915", snippet="**Siedlce**"),
                pc.Hit("polona", "q", "Two", "https://x/2")]
        with tempfile.TemporaryDirectory() as tmp:
            js, md, fj = (os.path.join(tmp, n) for n in ("h.jsonl", "h.md", "findings.json"))
            table = pc.write_outputs(hits, js, md)
            self.assertIn("| 1 | polona | 1915 |", table)
            self.assertIn("Title \\| pipe", table)
            with open(js, encoding="utf-8") as f:
                self.assertEqual(len(f.readlines()), 2)
            with open(fj, "w", encoding="utf-8") as f:
                json.dump({"meta": {"root": "@I1@"}, "people": [{"id": "P1"}], "sources": [{"id": "S1"}]}, f)
            pc.append_findings(fj, [pc.log_entry("polona", "q", "p", "2 hits", "test")],
                               sources=[{"id": "S1", "title": "dup"}, {"id": "S9", "title": "new"}])
            with open(fj, encoding="utf-8") as f:
                d = json.load(f)
            self.assertEqual(d["meta"], {"root": "@I1@"})
            self.assertEqual(d["people"], [{"id": "P1"}])
            self.assertEqual([s["id"] for s in d["sources"]], ["S1", "S9"])
            self.assertEqual(d["log"][0]["result"], "2 hits")
            self.assertFalse(d["log"][0]["coverage_checked"])

    def test_load_portals_and_run(self):
        mods = pc.load_portals("photo") or pc.load_portals("newspaper")
        self.assertIn("polona", mods)
        for m in mods.values():
            for k in ("id", "name", "kinds", "needs", "status", "manual_url"):
                self.assertIn(k, m.PORTAL, f"{m.__name__} PORTAL lacks {k}")

    def test_run_portals_statuses(self):
        class Fake:
            def __init__(self, pid, exc=None, needs="api"):
                self.PORTAL = {"id": pid, "needs": needs, "manual_url": "https://m/?q={q}", "key_env": "NO_SUCH_KEY_X"}
                self.exc = exc

            def search(self, http, query, *, years=None, place=None, limit=20, mode=None):
                if self.exc:
                    raise self.exc
                return [pc.Hit(self.PORTAL["id"], query, f"t{i}", f"https://{self.PORTAL['id']}/{query}/{i}")
                        for i in range(2)]
        portals = {"ok": Fake("ok"), "wall": Fake("wall", pc.WallError("https://w")),
                   "slow": Fake("slow", pc.FetchError("https://s", "timeout", slow=True, tries=4)),
                   "key": Fake("key", needs="key"), "man": Fake("man", needs="manual")}
        lines = []
        hits, st = pc.run_portals(pc.Http(min_interval=0), portals, lambda m: ["a", "b"], log=lines.append)
        self.assertEqual(len(hits), 4)
        self.assertEqual(st["ok"]["state"], "ok")
        self.assertEqual(st["wall"]["state"], "wall")
        self.assertIn("WALL → open https://m/?q=a", st["wall"]["msg"])
        self.assertIn("error after 4 tries (slow)", st["slow"]["msg"])
        self.assertIn("skipped (needs key NO_SUCH_KEY_X)", st["key"]["msg"])
        self.assertIn("skipped (manual only)", st["man"]["msg"])
        logs = pc.findings_log_entries(st, "years any", "test")
        self.assertEqual([e["result"] for e in logs], ["2 hits", "2 hits", "wall", "error"])

    def test_match_spans_levels_and_ocr_tolerance(self):
        persons = [(["Wróbel", "Wróbla", "Wróbl*", "Wrobel"], ["Stanisław", "Stanisława", "S."])]
        places = ["Siedlce", "Siedlc*"]
        ms = lambda t: pc.match_spans(t, persons, places)  # noqa: E731
        self.assertEqual(ms("Stanisław Wróbel z Siedlec")[0], "name")
        self.assertEqual(ms("zmarł Stanisława Wróbla, lat 60")[0], "name")          # genitive forms
        self.assertEqual(ms("STANISLAW WROBEL")[0], "name")                          # accent-folded
        self.assertEqual(ms("S. Wrobei kupił dom")[0], "name")                       # OCR l -> i, initial
        self.assertEqual(ms("Wilhelm Wrobel mit Frau")[0], "surname only")
        self.assertEqual(ms("Pożar w Siedlcach")[0], "place only")
        self.assertEqual(ms("Der Plan der Heerstraße")[0], "unknown")
        self.assertEqual(ms("Wróbelek śpiewa")[0], "unknown")                        # not a word-prefix hit
        level, spans = ms("xx Stanisław Wróbel yy")
        self.assertEqual("xx Stanisław Wróbel yy"[spans[0][0]:spans[0][1]], "Wróbel")  # span in original text
        # surname far from the given name is only a surname match
        self.assertEqual(ms("Stanisław " + "x " * 60 + "Wróbel")[0], "surname only")

    def test_sort_by_match_is_stable_and_keeps_all(self):
        mk = lambda n, m: pc.Hit("p", "q", n, "u" + n, extra={"match": m} if m else {})  # noqa: E731
        hits = [mk("1", "unknown"), mk("2", "name"), mk("3", "place only"), mk("4", "name"), mk("5", "surname only"),
                mk("6", None)]
        self.assertEqual([h.title for h in pc.sort_by_match(hits)], ["2", "4", "5", "3", "1", "6"])

    def test_write_outputs_has_match_column_only_when_scored(self):
        h = pc.Hit("p", "q", "T", "https://u", extra={"match": "surname only"})
        self.assertIn("| match |", pc.write_outputs([h]))
        self.assertIn("| surname only |", pc.write_outputs([h]))
        self.assertNotIn("match", pc.write_outputs([pc.Hit("p", "q", "T", "https://u")]))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "o.jsonl")
            pc.write_outputs([h], json_path=path)
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.loads(f.read())["extra"]["match"], "surname only")

    def test_classify_kind_and_photos_first(self):
        self.assertEqual(pc.classify_kind("Mapa taktyczna Polski : Siedlce"), "other")
        self.assertEqual(pc.classify_kind("Plan miasta Siedlce."), "other")
        self.assertEqual(pc.classify_kind("Akta miasta Siedlce"), "other")
        self.assertEqual(pc.classify_kind("Pocztówka. Siedlce, Rynek"), "postcard")
        self.assertEqual(pc.classify_kind("Fotografia planu miasta"), "photo")        # photo words win
        self.assertEqual(pc.classify_kind("Rynek w Siedlcach"), "photo")
        mk = lambda n, k: pc.Hit("p", "q", n, "u" + n, kind=k)  # noqa: E731
        hits = [mk("1", "other"), mk("2", "photo"), mk("3", "other"), mk("4", "postcard")]
        self.assertEqual([h.title for h in pc.sort_photos_first(hits)], ["2", "4", "1", "3"])

    def test_partial_notes_reach_status_and_findings_log(self):
        class Slow:
            PORTAL = {"id": "slowlib", "needs": "api", "manual_url": "https://m/?q={q}"}

            def search(self, http, query, *, years=None, place=None, limit=20, mode=None):
                http.note("slow libraries wbc, kpbc not searched")
                return [pc.Hit("slowlib", query, "t", "https://x/1")]
        http = pc.Http(min_interval=0)
        lines = []
        hits, st = pc.run_portals(http, {"slowlib": Slow()}, lambda m: ["a"], log=lines.append)
        self.assertEqual(len(hits), 1)
        self.assertIn("partial: slow libraries wbc, kpbc not searched", st["slowlib"]["msg"])
        self.assertIn("--patient", st["slowlib"]["msg"])
        e = pc.findings_log_entries(st, "years any", "test")[0]
        self.assertTrue(e["result"].startswith("partial: slow libraries wbc, kpbc not searched"))
        self.assertIn("--patient", e["next"])
        self.assertEqual(http.take_notes("slowlib"), [])                              # drained

    def test_default_cache_is_outside_the_project(self):
        ap = argparse.ArgumentParser()
        pc.add_common_args(ap)
        self.assertTrue(os.path.isabs(ap.parse_args([]).cache))
        self.assertEqual(pc.make_http(ap.parse_args([])).cache_dir, pc.CACHE_DIR)

    def test_patient_flag(self):
        import argparse
        ap = argparse.ArgumentParser()
        pc.add_common_args(ap)
        a = ap.parse_args(["--patient"])
        http = pc.make_http(a)
        self.assertTrue(http.patient)
        self.assertEqual(http.timeout, pc.PATIENT_TIMEOUT)
        a = ap.parse_args([])
        self.assertFalse(pc.make_http(a).patient)
        self.assertEqual(pc.make_http(a).timeout, 90)


class QueryTest(unittest.TestCase):
    def hit(self, snippet, date="", title="Kurier"):
        return pc.Hit("p", "q", title, "u" + snippet + date + title, date=date, snippet=snippet)

    def test_text_dates_and_features(self):
        q = pc.Query(all=["Siedlce"], any=[["Wróbel", "Wróbla"]], phrases=["Jan Wróbel"], exclude=["Nowak"],
                     near=[(["Jan", "Wróbel"], 3)], date_from="1925-02", date_to="1925-02", sort="date_asc")
        self.assertEqual(pc.query_to_text(q), 'Siedlce AND "Jan Wróbel" AND (Wróbel OR Wróbla) AND '
                                              "NEAR/3(Jan Wróbel) NOT Nowak [1925-02..1925-02, sort=date_asc]")
        self.assertEqual(pc.date_bounds(q), ("1925-02-01", "1925-02-28"))
        self.assertEqual(pc.query_years(q), (1925, 1925))
        self.assertEqual(pc.query_features(q), {"phrase", "boolean", "group", "not", "near", "date_day", "sort"})
        self.assertEqual(pc.query_features(pc.Query(any=[["a", "b"]], date_from="1900")), {"boolean", "date_year"})
        self.assertEqual(pc.common_stem(["Wróbel", "Wróbla", "Wróblowa"]), "Wrób*")
        self.assertEqual(pc.common_stem(["Jan", "Jana"]), "")

    def test_post_filter_marks_text_features(self):
        hits = [self.hit("zmarł **Jan** **Wróbel** w Siedlcach"), self.hit("Jan Kowalski i Wróbel"),
                self.hit("Jan Wróblewski"), self.hit("Jan Wr0bel, Nowak"), self.hit("")]
        near = pc.Query(near=[(["Jan", "Wróbel"], 1)])
        out = pc.post_filter(near, hits, features=["near"])
        self.assertEqual(len(out), 5)                                       # nothing dropped by default
        marks = {h.snippet: h.extra["post_filter"] for h in out}
        self.assertEqual(marks["zmarł **Jan** **Wróbel** w Siedlcach"], "pass")
        self.assertEqual(marks["Jan Wr0bel, Nowak"], "pass")               # OCR 0/o
        self.assertEqual(marks["Jan Kowalski i Wróbel"], "fail:near")
        self.assertEqual(marks["Jan Wróblewski"], "fail:near")
        self.assertEqual(marks[""], "unchecked")                           # no text: cannot judge
        self.assertEqual([h.extra["post_filter"].split(":")[0] for h in out],
                         ["pass", "pass", "unchecked", "fail", "fail"])    # pass > unchecked > fail
        self.assertEqual([h.snippet for h in pc.post_filter(near, hits, features=["near"], strict=True)],
                         ["zmarł **Jan** **Wróbel** w Siedlcach", "Jan Wr0bel, Nowak", ""])
        grp = pc.Query(any=[["Wróbel", "Wróbla"]], exclude=["Nowak"])
        out = pc.post_filter(grp, hits, features=["group", "not"], strict=True)
        self.assertEqual(len(out), 3)
        self.assertEqual(len(pc.post_filter(pc.Query(phrases=["Jan Wróbel"]), hits, features=["phrase"], strict=True)), 3)
        wild = pc.post_filter(pc.Query(all=["Wróbl*"]), hits, features=["wildcard"], strict=True)
        self.assertEqual(len(wild), 2)                                      # Wróblewski + no text
        self.assertEqual(len(pc.post_filter(near, hits, features=["fuzzy"])), 5)   # not checkable: no marks
        self.assertEqual(pc.pf_counts(pc.post_filter(near, hits, features=["near"])),
                         {"pass": 2, "unchecked": 1, "fail": 2})

    def test_post_filter_dates_titles_sort(self):
        hits = [self.hit("a", "1925-03-11"), self.hit("b", "1925"), self.hit("c", "1926-01-02"),
                self.hit("d", "bez daty"), self.hit("e", "1925-03-09", title="Gazeta Świąteczna R. 9")]
        q = pc.Query(date_from="1925-03-10", date_to="1925-03-12", sort="date_desc")
        out = pc.post_filter(q, hits, features=["date_day", "sort"])
        self.assertEqual([(h.snippet, h.extra["post_filter"]) for h in out],
                         [("a", "pass"), ("b", "unchecked"), ("d", "unchecked"), ("c", "fail:date_day"),
                          ("e", "fail:date_day")])
        self.assertEqual([h.snippet for h in pc.post_filter(q, hits, features=["date_day"], strict=True)],
                         ["a", "b", "d"])                                    # year-only date kept, undated last
        t = pc.Query(titles=["gazeta swiateczna"])
        out = pc.post_filter(t, hits, features=["title"])
        self.assertEqual(out[0].snippet, "e")
        self.assertEqual([h.snippet for h in pc.post_filter(t, hits, features=["title"], strict=True)], ["e"])

    def test_recheck_updates_mark_from_full_text(self):
        near = pc.Query(near=[(["Jan", "Wróbel"], 0)])
        h = self.hit("Jan ... Kowalski")
        pc.post_filter(near, [h], features=["near"])
        self.assertEqual(h.extra["post_filter"], "fail:near")
        self.assertEqual(pc.recheck(h, "Dziś zmarł Jan Wróbel w Siedlcach"), "pass")
        self.assertEqual(h.extra["post_filter"], "pass")
        self.assertEqual(pc.recheck(h, "Jan poszedł, a Wróbel został daleko za nim w polu"), "fail:near")
        self.assertEqual(pc.recheck(self.hit("x"), "text"), "")            # never post-filtered: no mark

    def test_write_outputs_shows_mark(self):
        h = self.hit("Jan Kowalski")
        pc.post_filter(pc.Query(near=[(["Jan", "Wróbel"], 0)]), [h], features=["near"])
        md = pc.write_outputs([h])
        self.assertIn("| check |", md)
        self.assertIn("fail:near", md)

    def test_compile_fallback_and_run_portals_post_filter(self):
        class Mod:
            PORTAL = {"id": "m", "needs": "api", "manual_url": "https://m/?q={q}",
                      "syntax": {"or": "OR", "wildcard": "*", "phrase": True}}
            calls = []

            def search(self, http, query, *, years=None, place=None, limit=20):
                Mod.calls.append((query, years, place))
                return [pc.Hit("m", query, "t", "https://m/1", snippet="Jan Wróbel zmarł", date="1925-03-11"),
                        pc.Hit("m", query, "t", "https://m/2", snippet="Jan Kowalski, Wróbel", date="1925-03-11")]
        q = pc.Query(near=[(["Jan", "Wróbel"], 0)], exclude=["Nowak"], date_from="1925-03-10", date_to="1925-03-12",
                     place="Siedlce")
        c = pc.compile_for(Mod(), q)
        self.assertEqual(c["query"], "Jan Wróbel")
        self.assertEqual(c["unsupported"], ["not", "near", "date_day"])
        self.assertEqual(c["url"], "https://m/?q=Jan%20Wr%C3%B3bel")
        self.assertEqual(pc.compile_for(Mod(), pc.Query(any=[["Wróbel", "Wróbla"]]))["query"], "Wróbel OR Wróbla")
        hits, st = pc.run_portals(_NullHttp(),{"m": Mod()}, lambda m: [q], log=lambda s: None)
        self.assertEqual([h.url for h in hits], ["https://m/1", "https://m/2"])    # marked, not dropped
        self.assertEqual([h.extra["post_filter"] for h in hits], ["pass", "fail:near"])
        self.assertEqual(Mod.calls[0], ("Jan Wróbel", (1925, 1925), "Siedlce"))
        self.assertIn("2 hits · not, near, date_day post-checked: 1 pass, 1 fail", st["m"]["msg"])
        hits, st = pc.run_portals(_NullHttp(), {"m": Mod()}, lambda m: [q], log=lambda s: None, strict=True)
        self.assertEqual([h.url for h in hits], ["https://m/1"])
        self.assertIn("1 hits · not, near, date_day post-checked: 1 pass, 0 fail (1 dropped by --strict)",
                      st["m"]["msg"])
        self.assertIn("sent", pc.findings_log_entries(st, "x", "t")[0]["params"])


class _NullHttp:
    def set_portal(self, pid):
        pass

    def take_notes(self, pid):
        return []


class CacheAndCrawlDelayTest(unittest.TestCase):
    def test_broken_json_reply_is_not_cached(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            h = pc.Http(cache_dir=d)
            url = "https://example.org/a"
            key = pc.request_key("GET", url + "?q=x")
            h._cache_write(key, {"status": 200, "headers": {}, "body": "<html>busy</html>"})
            with self.assertRaises(pc.FetchError):
                h.get_json(url, {"q": "x"})
            self.assertIsNone(h._cache_read(key))
            h._cache_write(key, {"status": 200, "headers": {}, "body": "{}"})
            self.assertEqual(h.get_json(url, {"q": "x"}), {})
            h.forget(url, {"q": "x"})
            self.assertIsNone(h._cache_read(key))

    def test_refused_robots_txt_stops_strict_only(self):
        import io
        import urllib.error

        class Resp(io.BytesIO):
            headers = {}
        wall = b"<html><head><title>High Load - Verifying Browser</title></head></html>"
        answers = [urllib.error.HTTPError("u", c, "no", {}, io.BytesIO(b"")) for c in (401, 403)]
        for answer in answers + [wall]:
            for mode, want in (("strict", False), ("explicit", True)):
                h = pc.Http(robots=mode)
                if isinstance(answer, bytes):
                    fake = mock.patch("urllib.request.urlopen", return_value=Resp(answer))
                else:
                    fake = mock.patch("urllib.request.urlopen", side_effect=answer)
                with fake:
                    self.assertEqual(h._robots_ok("https://example.org/a"), want, (mode, answer))
        h = pc.Http(robots="strict")
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.HTTPError("u", 404, "no", {}, None)):
            self.assertTrue(h._robots_ok("https://example.org/a"))

    def test_crawl_delay_read_and_capped(self):
        import io
        from unittest import mock

        class Resp(io.BytesIO):
            headers = {}
        for txt, want in (("Crawl-delay: 5", 5), ("Crawl-delay: 600", 10), ("Disallow: /x", 0)):
            h = pc.Http()
            with mock.patch("urllib.request.urlopen", return_value=Resp(f"User-agent: *\n{txt}\n".encode())):
                self.assertTrue(h._robots_ok("https://example.org/a"))
            self.assertEqual(h._crawl_delay["example.org"], want)


RUN = """import sys, time
sys.path.insert(0, sys.argv[1])
import portal_common as pc
h = pc.Http(lock_dir=sys.argv[2], min_interval=float(sys.argv[3]), robots="ignore", retries=0)
for url in sys.argv[4:]:
    h.get_text(url)
    print(time.time(), flush=True)
"""


class SlotHandler(http.server.BaseHTTPRequestHandler):
    """/x answers, /slow after 1.2 s, /to?URL redirects; server.starts = when each request arrived."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.server.starts.append(time.monotonic())
        if self.path.startswith("/slow"):
            time.sleep(1.2)
        to = self.path.startswith("/to?")
        self.send_response(302 if to else 200)
        if to:
            self.send_header("Location", urllib.parse.unquote(self.path[4:]))
        self.send_header("Content-Length", "0")
        self.end_headers()


@unittest.skipUnless(pc.fcntl, "needs fcntl")
class SharedPauseTest(unittest.TestCase):
    """Runs on one computer share the pause at a site: real processes, a local server."""
    GAP = 0.15

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def server(self):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SlotHandler)
        srv.starts = []
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv, f"http://127.0.0.1:{srv.server_address[1]}"

    def run_(self, *urls, gap=GAP):
        p = subprocess.Popen([sys.executable, "-c", RUN, pc.HERE, self.dir, str(gap), *urls], stdout=subprocess.PIPE, text=True)
        self.addCleanup(p.stdout.close)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        return p

    def http(self, **kw):
        return pc.Http(**{"lock_dir": self.dir, "min_interval": self.GAP, "robots": "ignore", "retries": 0, **kw})

    def assert_gap(self, srv, gap=GAP):
        t = sorted(srv.starts)
        # arrival, not start, is seen here: a few ms of connection time come on top
        self.assertGreater(min(b - a for a, b in zip(t, t[1:])), gap - 0.05)

    def test_a_second_run_gets_its_turn(self):
        srv, base = self.server()
        long = self.run_(*[base + "/x"] * 15)
        long.stdout.readline()
        t0 = time.monotonic()
        self.http().get_text(base + "/x")
        self.assertLess(time.monotonic() - t0, 4 * self.GAP)
        self.assertIsNone(long.poll())
        long.stdout.readline()              # and the first run goes on
        self.assert_gap(srv)

    def test_pause_kept_by_many_runs_and_threads(self):
        srv, base = self.server()
        runs = [self.run_(*[base + "/x"] * 3) for _ in range(3)]
        h = self.http()
        threads = [threading.Thread(target=h.get_text, args=(base + "/x",)) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual([p.wait(timeout=20) for p in runs], [0, 0, 0])
        self.assertEqual(len(srv.starts), 13)
        self.assert_gap(srv)

    def test_nothing_is_held_during_a_slow_request(self):
        srv, base = self.server()
        slow = self.run_(base + "/slow")
        while not srv.starts:
            time.sleep(0.01)
        t0 = time.monotonic()
        self.http().get_text(base + "/x")
        self.assertLess(time.monotonic() - t0, 0.9)
        self.assertEqual(slow.wait(timeout=20), 0)

    def test_redirects_in_both_directions(self):
        (a, one), (b, two) = self.server(), self.server()
        t0 = time.monotonic()
        runs = [self.run_(*[f"{x}/to?{urllib.parse.quote(y + '/x', safe='')}"] * 3) for x, y in ((one, two), (two, one))]
        self.assertEqual([p.wait(timeout=20) for p in runs], [0, 0])
        self.assertLess(time.monotonic() - t0, 10)
        self.assertEqual((len(a.starts), len(b.starts)), (6, 6))
        self.assert_gap(a)
        self.assert_gap(b)

    def test_a_killed_run_leaves_nothing_behind(self):
        srv, base = self.server()
        p = self.run_(*[base + "/x"] * 50)
        p.stdout.readline()
        p.kill()                # kill -9
        p.wait()
        t0 = time.monotonic()
        self.http().get_text(base + "/x")
        self.assertLess(time.monotonic() - t0, 4 * self.GAP)

    def test_a_slot_far_ahead_or_a_damaged_file_is_not_believed(self):
        srv, base = self.server()
        path, h = os.path.join(self.dir, base[7:].replace(":", "_")), self.http()
        far = time.time() + 9999            # the clock was set back
        for text in (f"{far:020.6f} {far:020.6f}\n", "nan nan", "x", "", f"{far}"):
            with open(path, "w") as f:
                f.write(text)
            t0 = time.monotonic()
            h.get_text(base + "/x")
            self.assertLess(time.monotonic() - t0, 3 * self.GAP, text)
        self.assert_gap(srv)

    def test_without_the_folder_the_process_keeps_its_own_pause(self):
        srv, base = self.server()
        for _ in range(3):                  # one Http per query, as in batch
            self.http(lock_dir=None).get_text(base + "/x")
        self.assert_gap(srv)

    def test_a_folder_that_cannot_be_used_does_not_stop_the_search(self):
        bad = os.path.join(self.dir, "file")
        open(bad, "w").close()
        with pc.Http(lock_dir=bad, min_interval=0)._turn("https://biblioteka.example/x"):
            pass

    def test_command_line_runs_use_the_lock(self):
        ap = argparse.ArgumentParser()
        pc.add_common_args(ap)
        self.assertEqual(pc.make_http(ap.parse_args([])).lock_dir, os.path.join(pc.CACHE_ROOT, "locks"))


class CertificateTest(unittest.TestCase):
    def test_not_retried_not_slow_and_hinted_once(self):
        h = pc.Http(min_interval=0, retries=3, backoff=(0,), robots="ignore")
        bad = urllib.error.URLError(ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] unable to get issuer"))
        for ask in (h.get_text, h.get_bytes):
            with mock.patch.object(h._opener, "open", side_effect=bad) as o:
                with self.assertRaisesRegex(pc.FetchError, "certificate error") as cm:
                    ask("https://biblioteka.example/")
            self.assertEqual((o.call_count, cm.exception.slow), (1, False))
        mods = {i: types.SimpleNamespace(PORTAL={"id": i, "kinds": ["photo"], "needs": "api", "manual_url": "https://x/{q}"},
                                         search=lambda http, q, **kw: http.get_text("https://biblioteka.example/"))
                for i in ("a", "b")}
        said = []
        with mock.patch.object(h._opener, "open", side_effect=bad):
            pc.run_portals(h, mods, lambda m: ["Kowalski"], log=said.append)
        self.assertIn("certificate error", said[0])
        self.assertEqual(said.count(pc.CERT_HINT), 1)


if __name__ == "__main__":
    unittest.main()
