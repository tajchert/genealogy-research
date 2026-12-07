import io
import contextlib
import unittest

from harness import FIXTURES
import newspaper_search as ns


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

    def test_offline_run(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = ns.main(["--query", '"Jana Kowalskiego"', "--place", "Siedlce", "--years", "1900-1939",
                          "--limit", "3", "--portals", "polona", "--offline", FIXTURES, "--no-cache"])
        self.assertEqual(rc, 0)
        self.assertIn("polona", out.getvalue())


if __name__ == "__main__":
    unittest.main()
