import http.server
import json
import os
import tempfile
import threading
import time
import unittest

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
        self.assertTrue(pc.detect_wall('<div class="g-recaptcha"></div>', {}))
        self.assertFalse(pc.detect_wall("<html><title>Polona</title><p>Siedlce</p></html>", {}))
        big = "<p>" + "Kronika " * 2000 + '</p><div class="g-recaptcha"></div>'
        self.assertFalse(pc.detect_wall(big, {}))  # a form CAPTCHA on a real content page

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


if __name__ == "__main__":
    unittest.main()
