import io
import contextlib
import importlib.util
import os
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
