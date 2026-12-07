"""Advanced query: compile_query of the worked examples (polona, ddb_zeitungsportal) and the runner flags.

Pure-function tests, no fixtures. The live counts that prove each declared capability are in the adapters'
docstrings (checked Dec 2026).
"""
import contextlib
import io
import unittest

from harness import portal
import newspaper_search as ns
import portal_common as pc

Q = pc.Query


class PolonaCompileTest(unittest.TestCase):
    def setUp(self):
        self.c = portal("polona").compile_query

    def test_and_phrase_not_wildcard_filters(self):
        c = self.c(Q(all=["Wróbl*"], phrases=["Jana Kowalskiego"], exclude=["Nowak"], date_from="1925-03-10",
                     date_to="1925-03-12", titles=["Gazeta Świąteczna", "Nowa Reforma"], pub_place="Siedlce",
                     language="de", sort="date_desc", place="Siedlce"))
        self.assertEqual(c["query"], '"Jana Kowalskiego" Wróbl* Siedlce -Nowak')
        self.assertEqual(c["params"], {"query": c["query"], "sort": "NEWEST"})
        b = c["body"]
        self.assertEqual(b["searchOperator"], "AND")
        self.assertEqual(b["filters"]["keywordFilters"]["language"], ["niemiecki"])
        self.assertEqual(b["filters"]["temporalFilters"]["dates"], {"startRange": "1925-03-10", "endRange": "1925-03-12"})
        self.assertEqual(b["fieldQueries"]["title"], [{"mode": "AND", "query": "Gazeta Świąteczna"},
                                                       {"mode": "AND", "query": "Nowa Reforma"}])
        self.assertEqual(b["fieldQueries"]["publishPlace"], [{"mode": "AND", "query": "Siedlce"}])
        self.assertEqual(c["unsupported"], [])
        self.assertIn("fulltextMode=AND", c["url"])
        self.assertIn("dates.startRange=1925-03-10", c["url"])

    def test_single_group_uses_or_mode_otherwise_stem_and_post_filter(self):
        c = self.c(Q(any=[["Wróbel", "Wróblewski"]]))
        self.assertEqual((c["query"], c["body"]["searchOperator"], c["unsupported"]), ("Wróbel Wróblewski", "OR", []))
        c = self.c(Q(any=[["Wróbel", "Wróbla", "Wróblowa"]], all=["Siedlce"], near=[(["Jan", "Wróbel"], 3)],
                     fuzzy=True, region="pl"))
        self.assertEqual(c["query"], "Siedlce Jan Wróbel Wrób*")
        self.assertEqual(c["unsupported"], ["fuzzy", "group", "near", "region"])
        self.assertIsNone(c["body"]["filters"]["temporalFilters"])

    def test_raw_keeps_filters(self):
        c = self.c(Q(raw='"Jan Kowalski" -Nowak', date_from="1900", date_to="1939"))
        self.assertEqual(c["query"], '"Jan Kowalski" -Nowak')
        self.assertEqual(c["body"]["filters"]["temporalFilters"]["dates"]["endRange"], "1939-12-31")

    def test_search_sends_compiled_request(self):
        sent = []

        class FakeHttp:
            def post_json(self, url, body=None, params=None, headers=None):
                sent.append((url, body, params))
                return {"hits": [], "totalElements": 0}
        q = Q(all=["Wróbel"], titles=["Nowa Reforma"])
        portal("polona").search(FakeHttp(), "ignored", years=(1800, 1801), limit=5, mode="newspaper", q=q)
        c = self.c(q)
        self.assertEqual(sent, [("https://polona.pl/api/search-service/fulltext/polona/fulltext/0/5", c["body"],
                                 c["params"])])


class DdbCompileTest(unittest.TestCase):
    def setUp(self):
        self.c = portal("ddb_zeitungsportal").compile_query

    def test_lucene_and_fq(self):
        c = self.c(Q(all=["Wrob*"], any=[["Wrobel", "Wroblewski"]], phrases=["Wilhelm Wrobel"], exclude=["Kattowitz"],
                     near=[(["Wilhelm", "Wrobel"], 5)], date_from="1925-03-06", date_to="1925-03",
                     titles=["2941861-6", "Dortmunder Zeitung"], pub_place="Dortmund", language="pl"))
        self.assertEqual(c["query"], 'Wrob* AND "Wilhelm Wrobel" AND (Wrobel OR Wroblewski) AND '
                                     '"Wilhelm Wrobel"~5 AND NOT Kattowitz')
        self.assertEqual(c["params"], [
            ("q", f"plainpagefulltext:({c['query']})"),
            ("fq", "publication_date:[1925-03-06T00:00:00Z TO 1925-03-31T23:59:59Z]"),
            ("fq", 'zdb_id:"2941861-6" OR paper_title:("Dortmunder Zeitung")'),
            ("fq", 'place_of_distribution:"Dortmund"'), ("fq", "language:pol")])
        self.assertEqual(c["unsupported"], [])

    def test_fuzzy_escape_open_dates_and_unsupported(self):
        c = self.c(Q(all=["Wrobel", "Jan", "a:b"], fuzzy=True, near=[(["Wrob*", "Jan"], 3)], date_from="1900",
                     sort="date_asc", region="de-by", place="Kattowitz"))
        self.assertEqual(c["query"], r"Wrobel~1 AND Jan AND a\:b AND (Wrob* AND Jan) AND Kattowitz")
        self.assertEqual(c["params"][1], ("fq", "publication_date:[1900-01-01T00:00:00Z TO *]"))
        self.assertEqual(c["unsupported"], ["near", "region", "sort"])

    def test_search_merges_compiled_params(self):
        sent = []

        class FakeHttp:
            def get_json(self, url, params=None, headers=None):
                sent.append(params)
                return {"response": {"docs": [], "numFound": 0}}
        portal("ddb_zeitungsportal").search(FakeHttp(), "x", years=(1800, 1801), limit=3,
                                            q=Q(all=["Wrobel"], language="de"))
        p = sent[0]
        self.assertEqual(p[0], ("q", "plainpagefulltext:(Wrobel)"))
        self.assertIn(("rows", 3), p)
        self.assertEqual(p[-1], ("fq", "language:ger"))
        self.assertFalse([x for x in p if "1800" in str(x[1])])          # years ignored when q is given


class RunnerTest(unittest.TestCase):
    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = ns.main(list(argv))
        return rc, out.getvalue()

    def test_name_query_list(self):
        qs = ns.name_query_list("Stanisław Wróbel", base=Q(place="Siedlce"))
        self.assertEqual([q.near for q in qs[:2]], [[(["Stanisław", "Wróbel"], 3)], [(["Stanisława", "Wróbla"], 3)]])
        self.assertIn("Wróblowa", qs[2].any[0])
        self.assertTrue(all(q.place == "Siedlce" for q in qs))

    def test_explain_every_portal_without_network(self):
        rc, out = self.run_main("--name", "Jan Kowalski", "--years", "1900-1939", "--explain", "--offline", "/nonexistent")
        self.assertEqual(rc, 0)
        for pid in pc.load_portals("newspaper"):
            self.assertIn(f"== {pid}", out)
        self.assertIn('plainpagefulltext:(\\"Jan Kowalski\\"~3)', out)
        self.assertIn("manual: https://polona.pl/objects?searchTab=fulltext", out)

    def test_flags_build_query_and_raw(self):
        rc, out = self.run_main("--near", "Jan Wróbel", "--distance", "5", "--not", "Nowak,Kowal", "--any", "a,b",
                                "--date-from", "1925-03-01", "--lang", "pl", "--sort", "date_asc",
                                "--raw", "ddb_zeitungsportal=Wrobel~2", "--portals", "polona,ddb_zeitungsportal",
                                "--explain")
        self.assertEqual(rc, 0)
        self.assertIn("query:  Jan Wróbel -Nowak -Kowal", out)          # a/b: no shared stem -> post-filter
        self.assertIn("post-filtered / not applied: group, near", out)
        self.assertIn("plainpagefulltext:(Wrobel~2)", out)
        self.assertIn("language:pol", out)
        self.assertIn('"sort": "OLDEST"', out)

    def test_split_query(self):
        self.assertEqual(ns.split_query('"Jana Kowalskiego" Siedlce OR -Nowak'),
                         (["Siedlce"], ["Jana Kowalskiego"], ["Nowak"]))


if __name__ == "__main__":
    unittest.main()
