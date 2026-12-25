import io
import contextlib
import importlib.util
import json
import os
import signal
import tempfile
import threading
import time
import unittest

from harness import FIXTURES
import newspaper_search as ns
import portal_common as pc


class NewspaperSearchTest(unittest.TestCase):
    def test_name_queries_phrase_and_genitive(self):
        q = ns.name_queries("Jan Kowalski", syntax={"phrase": True, "wildcard": "*"})
        self.assertEqual(q[0], '"Jan Kowalski"')
        self.assertIn('"Jana Kowalskiego"', q)
        self.assertLessEqual(len(q), 3)

    def test_name_queries_or_syntax(self):
        q = ns.name_queries("Jan Kowalski", syntax={"phrase": True, "or": "OR"}, max_queries=5)
        self.assertTrue(any(" OR " in x for x in q))

    def test_context(self):
        text = "x " * 300 + "Mianowania Jana Kowalskiego na stanowisko" + " y" * 300
        snips = ns.context(text, '"Jana Kowalskiego"', width=40)
        self.assertEqual(len(snips), 1)
        self.assertIn("Kowalskiego", snips[0])

    def test_person_forms_cover_declension_and_ocr(self):
        surs, givens = ns.person_forms("Stanisław Wróbel")
        self.assertIn("Wróbla", surs)
        self.assertIn("Stanisława", givens)
        self.assertIn("S.", givens)
        self.assertFalse([x for x in surs if x.endswith("*")])         # Wróbl* would accept Wróblewski
        m = ns.make_matcher("Stanisław Wróbel", place="Siedlce")
        self.assertEqual(m("Zygmunt Wróblewski i S-ka, Siedlce")[0], "place only")
        self.assertEqual(m("Karszo-Siedlewski")[0], "unknown")
        self.assertEqual(m("w Siedlcach")[0], "place only")

    def test_annotate_marks_and_sorts_without_dropping(self):
        m = ns.make_matcher("Stanisław Wróbel", place="Siedlce")
        mk = lambda t, s: pc.Hit("p", "q", t, "u" + t, snippet=s)  # noqa: E731
        hits = [mk("a", "Pożar w Siedlcach"), mk("b", "Anna Nowak"), mk("c", "kupił Stanisław Wr0bel dom"),
                mk("d", "Jan Wróbel")]
        out = pc.sort_by_match(ns.annotate(hits, m))
        self.assertEqual([(h.title, h.extra["match"]) for h in out],
                         [("c", "name"), ("d", "surname only"), ("a", "place only"), ("b", "unknown")])

    def test_centred_context_is_on_the_name_not_the_place(self):
        text = "Siedlce " + "x " * 200 + "tu mieszkał Stanisław Wróbel i jego żona " + "y " * 200 + "Siedlce"
        level, spans = ns.make_matcher("Stanisław Wróbel", place="Siedlce")(text)
        self.assertEqual(level, "name")
        snip = ns.centred_context(text, spans, width=40)[0]
        self.assertIn("Stanisław Wróbel", snip)
        self.assertNotIn("Siedlce", snip)

    def test_fetch_text_prefers_matched_hits_and_rechecks_text(self):
        import tempfile
        import types
        import sys
        calls = []

        class Fake:
            PORTAL = {"id": "fake", "needs": "api", "manual_url": "https://m/?q={q}"}

            def search(self, http, query, *, years=None, place=None, limit=20, mode=None):
                return [pc.Hit("fake", query, "no person here", "https://f/1", snippet="coś o Siedlcach"),
                        pc.Hit("fake", query, "match", "https://f/2", snippet="Stanisław Wróbel zmarł"),
                        pc.Hit("fake", query, "other", "https://f/3", snippet="nic")]

            def fetch_text(self, http, hit):
                calls.append(hit.url)
                return "Dzisiaj " + "z " * 100 + "pogrzeb Stanisława Wróbla odbył się" if hit.url.endswith("1") else "Siedlce"
        orig = ns.pc.select_portals
        ns.pc.select_portals = lambda kind, spec: {"fake": Fake()}
        try:
            with tempfile.TemporaryDirectory() as d:
                out = io.StringIO()
                md = d + "/o.md"
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    rc = ns.main(["--name", "Stanisław Wróbel", "--place", "Siedlce", "--fetch-text", "2",
                                  "--texts-dir", d, "--md", md, "--no-cache", "--offline", FIXTURES])
                self.assertEqual(rc, 0)
                self.assertEqual(calls[0], "https://f/2")                       # matched hit first
                text = out.getvalue()
                self.assertIn("in full text: name", text)                       # hit 1 upgraded after re-check
                self.assertIn("[match: name; in full text: name]", text)
                self.assertIn("pogrzeb Stanisława Wróbla", text)
                self.assertIn("| match |", open(md, encoding="utf-8").read())
                self.assertEqual(len(calls), 2)
                rows = [x for x in text.splitlines() if x.startswith("| ") and "| fake |" in x]
                self.assertEqual(len(rows), 3)                                  # nothing dropped
        finally:
            ns.pc.select_portals = orig

    def test_offline_run(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = ns.main(["--query", '"Jana Kowalskiego"', "--place", "Siedlce", "--years", "1900-1939",
                          "--limit", "3", "--portals", "polona", "--offline", FIXTURES, "--no-cache"])
        self.assertEqual(rc, 0)
        self.assertIn("polona", out.getvalue())


class InterruptedRunTest(unittest.TestCase):
    """A run stopped by a time limit must keep the finished portals and say that it is incomplete."""

    def fake(self, pid, search):
        import types
        return types.SimpleNamespace(PORTAL={"id": pid, "needs": "api", "manual_url": "https://m/?q={q}"},
                                     search=search)

    def run_main(self, d, slow_search, md=None):
        def quick(http, query, *, years=None, place=None, limit=20, mode=None):
            return [pc.Hit("quick", query, "Jan Kowalski", "https://f/1", snippet="Jan Kowalski", date="1950")]
        portals = {"quick": self.fake("quick", quick), "slow": self.fake("slow", slow_search)}
        orig = ns.pc.select_portals
        ns.pc.select_portals = lambda kind, spec: portals
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = ns.main(["--query", "Kowalski", "--md", md or d + "/o.md", "--json", d + "/o.jsonl",
                              "--findings", d + "/f.json", "--no-cache"])
        finally:
            ns.pc.select_portals = orig
        return rc, out.getvalue(), err.getvalue()

    def read(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def wait_for(self, path):
        for _ in range(500):
            if os.path.exists(path):
                return
            time.sleep(0.01)

    def test_results_are_on_disk_while_a_portal_is_still_running(self):
        seen = {}
        with tempfile.TemporaryDirectory() as d:
            def slow(http, query, **kw):
                self.wait_for(d + "/f.json")
                for name in ("o.md", "o.jsonl", "o.jsonl.incomplete", "f.json"):
                    seen[name] = self.read(f"{d}/{name}")
                return []
            rc, _, _ = self.run_main(d, slow)
            self.assertEqual(rc, 0)
            self.assertTrue(seen["o.md"].startswith("**INCOMPLETE: not finished: slow"))
            self.assertIn("https://f/1", seen["o.md"])
            self.assertIn("https://f/1", seen["o.jsonl"])
            self.assertIn("not finished: slow", seen["o.jsonl.incomplete"])
            self.assertEqual([e["source"] for e in json.loads(seen["f.json"])["log"]], ["quick"])
            # the finished run drops every mark
            self.assertNotIn("INCOMPLETE", self.read(d + "/o.md"))
            self.assertEqual(sorted(os.listdir(d)), ["f.json", "o.jsonl", "o.md"])
            self.assertEqual(len(json.loads(self.read(d + "/f.json"))["log"]), 2)

    @unittest.skipUnless(hasattr(signal, "SIGKILL"), "POSIX signals")
    def test_sigterm_keeps_what_finished_and_names_the_rest(self):
        release = threading.Event()
        before = signal.getsignal(signal.SIGTERM)
        with tempfile.TemporaryDirectory() as d:
            def slow(http, query, **kw):
                self.wait_for(d + "/f.json")
                os.kill(os.getpid(), signal.SIGTERM)
                release.wait(10)
                return []
            try:
                rc, out, err = self.run_main(d, slow)
            finally:
                release.set()
            self.assertEqual(rc, 130)
            self.assertIn("INTERRUPTED: not finished: slow", err)
            self.assertIn("https://f/1", out)
            self.assertIn("INCOMPLETE", self.read(d + "/o.md"))
            self.assertTrue(os.path.exists(d + "/o.jsonl.incomplete"))
            log = json.loads(self.read(d + "/f.json"))["log"]
            self.assertEqual([(e["source"], e["result"]) for e in log],
                             [("quick", "1 hits"), ("slow", "not finished: run interrupted")])
        self.assertEqual(signal.getsignal(signal.SIGTERM), before)


    def signal_inside(self, owner, name, when):
        """Run main while SIGTERM arrives once, just before or after owner.name() does its work."""
        real, sent = getattr(owner, name), []

        def wrapped(*args, **kw):
            if when == "after":
                real(*args, **kw)
            if not sent:
                sent.append(True)
                os.kill(os.getpid(), signal.SIGTERM)
            if when == "before":
                return real(*args, **kw)

        setattr(owner, name, wrapped)
        try:
            with tempfile.TemporaryDirectory() as d:
                release = threading.Event()

                def slow(http, query, **kw):
                    release.wait(10)
                    return []
                try:
                    rc, out, _ = self.run_main(d, slow)
                finally:
                    release.set()
                log = json.loads(self.read(d + "/f.json"))["log"]
        finally:
            setattr(owner, name, real)
        self.assertEqual(rc, 130)
        self.assertEqual([e["source"] for e in log], ["quick", "slow"])
        return out

    @unittest.skipUnless(hasattr(signal, "SIGKILL"), "POSIX signals")
    def test_sigterm_while_saving_loses_no_log_entry(self):
        out = self.signal_inside(ns, "write_results", "before")
        self.assertIn("Privacy: 1 hit(s)", out)

    @unittest.skipUnless(hasattr(signal, "SIGKILL"), "POSIX signals")
    def test_sigterm_after_saving_duplicates_no_log_entry(self):
        self.signal_inside(pc, "append_findings", "after")

    @unittest.skipUnless(os.path.exists("/dev/null"), "needs a device file")
    def test_a_stream_is_written_once_at_the_end(self):
        real, calls = ns.write_results, []

        def spy(hits, json_path=None, md_path=None, pending="", end=True):
            calls.append((end, pending))
            return real(hits, json_path, md_path, pending, end)
        with tempfile.TemporaryDirectory() as d:
            fifo, got = d + "/pipe", []
            os.mkfifo(fifo)

            def read():
                while True:
                    with open(fifo, encoding="utf-8") as f:
                        got.append(f.read())
                    if "https://f/1" in got[-1]:
                        return
            reader = threading.Thread(target=read, daemon=True)
            reader.start()
            ns.write_results = spy
            try:
                rc, _, _ = self.run_main(d, lambda http, query, **kw: [], md=fifo)
            finally:
                ns.write_results = real
            reader.join(10)
            self.assertEqual(rc, 0)
            self.assertEqual(len(got), 1)
            self.assertNotIn("INCOMPLETE", got[0])

    def test_a_bad_output_path_stops_before_the_search(self):
        searched = []
        with tempfile.TemporaryDirectory() as d:
            for bad in (d + "/nowhere/o.md", d):
                with self.assertRaises(SystemExit) as e:
                    self.run_main(d, lambda http, query, **kw: searched.append(1) or [], md=bad)
                self.assertEqual(e.exception.code, 2)
        self.assertEqual(searched, [])
        self.assertIn("cannot write --md", ns.check_output("--md", "/no/such/o.md"))


class AdaptersListTest(unittest.TestCase):
    def test_a_file_with_adapters_gives_one_portal_per_entry(self):
        """links.py holds many portals in ADAPTERS; each is loaded under its own id and answers with its own link."""
        portals = pc.load_portals("newspaper")
        spec = importlib.util.spec_from_file_location("links", os.path.join(pc.HERE, "portals", "links.py"))
        links = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(links)
        for a in links.ADAPTERS:
            self.assertEqual(portals[a.PORTAL["id"]].PORTAL, a.PORTAL)
        with self.assertRaises(pc.WallError) as e:
            portals["lehmann"].search(None, "Kowalski")
        self.assertEqual(e.exception.url, "https://digital.wienbibliothek.at/search/quick?query=Kowalski")


class RecentHitsTest(unittest.TestCase):
    def test_marks_only_papers_of_the_last_100_years(self):
        hits = [pc.Hit(portal="x", query="q", title="t", date=d, url="u") for d in ("1981-03-02", "1901", "", "12.5.1930")]
        self.assertEqual(ns.flag_recent(hits, 2026), 2)
        self.assertEqual([bool(h.extra.get("recent")) for h in hits], [True, False, False, True])


class NonLatinNameTest(unittest.TestCase):
    def test_greek_and_cyrillic_surnames_get_no_polish_endings(self):
        import name_forms
        for s in ("Ελευθέριος", "Иванов"):
            self.assertEqual(name_forms.surname_forms(s), {"male": [s]})


class CountryFilterTest(unittest.TestCase):
    def mods(self):
        import types
        regs = {"a": ["it", "world"], "b": ["us"], "c": ["us-mi", "us-oh"], "d": ["uk"], "e": ["us-oh"]}
        return {k: types.SimpleNamespace(PORTAL={"id": k, "regions": v}) for k, v in regs.items()}

    def test_codes(self):
        f = lambda spec: "".join(ns.filter_countries(self.mods(), spec))
        self.assertEqual(f("it"), "a")
        self.assertEqual(f("us"), "bce")
        self.assertEqual(f("us-mi"), "bc")          # the state plus all-US portals, not other states
        self.assertEqual(f("uk"), f("GB"))
        self.assertEqual(f("gb,world"), "ad")

    def test_uncovered_country_stops(self):
        with self.assertRaises(SystemExit):
            ns.filter_countries(self.mods(), "it,xx")


if __name__ == "__main__":
    unittest.main()
