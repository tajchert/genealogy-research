"""Advanced query: compile_query of the worked examples (polona, ddb_zeitungsportal) and the runner flags.

Pure-function tests, no fixtures. The live counts that prove each declared capability are in the adapters'
docstrings (checked Dec 2026).
"""
import contextlib
import io
import tempfile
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


class WestCompileTest(unittest.TestCase):
    """delpher, europeana_news, internet_archive, belgicapress, trove, chronam, gallica, paperspast (pure functions).

    Delpher / Europeana / Internet Archive / BelgicaPress are proved live (counts in their docstrings); trove,
    chronam, gallica and paperspast are walled or key-only: these tests pin the documented request format.
    """
    FULL = dict(all=["Wróbl*"], phrases=["Jana Kowalskiego"], any=[["Jan", "Jana"]], exclude=["Nowak"],
                date_from="1925-03-10", date_to="1925-03-12", sort="date_desc")

    def c(self, pid, **kw):
        return portal(pid).compile_query(Q(**{**self.FULL, **kw}))

    def test_delpher_cql(self):
        c = self.c("delpher", titles=["424436442"], pub_place="Semarang", language="nl", near=[(["a", "b"], 2)])
        self.assertEqual(c["params"]["query"],
                         '(Wróbl* AND "Jana Kowalskiego" AND (Jan OR Jana) AND a AND b NOT Nowak) AND '
                         'dc.date>=1925-03-10 AND dc.date<=1925-03-12 AND ppn=424436442 AND '
                         'dcx.spatialCreation="Semarang" sortby dc.date/sort.descending')
        self.assertEqual(c["unsupported"], ["language", "near"])
        self.assertEqual(self.c("delpher", titles=["Het Volk"])["unsupported"], ["title"])

    def test_europeana_lucene_and_qf(self):
        c = self.c("europeana_news", near=[(["Jan", "Wróbel"], 3)], language="de", region="de", titles=["Volkszeitung"])
        self.assertEqual(c["params"][0], ("query", 'Wróbl* AND "Jana Kowalskiego" AND (Jan OR Jana) AND '
                                                   '"Jan Wróbel"~3 NOT Nowak'))
        self.assertIn(("qf", "proxy_dcterms_issued:[1925-03-10 TO 1925-03-12]"), c["params"])
        self.assertIn(("qf", 'title:("Volkszeitung")'), c["params"])
        self.assertIn(("qf", "LANGUAGE:de"), c["params"])
        self.assertIn(("qf", "COUNTRY:Germany"), c["params"])
        self.assertEqual(c["params"][-1], ("sort", "proxy_dcterms_issued desc"))
        self.assertEqual(self.c("europeana_news", pub_place="Wien")["unsupported"], ["pub_place"])

    def test_internet_archive_user_query(self):
        c = self.c("internet_archive", language="nl", titles=["FinancialTimes1992UKEnglish"], fuzzy=True)
        self.assertEqual(c["params"]["user_query"],
                         '(Wróbl* "Jana Kowalskiego" (Jan OR Jana) -Nowak) year:[1925 TO 1925] '
                         'identifier:FinancialTimes1992UKEnglish language:Dutch')
        self.assertEqual(c["params"]["sort"], "date:desc")
        self.assertEqual(c["unsupported"], ["date_day"])             # year precision only: checked on hit.date

    def test_belgicapress_form(self):
        c = self.c("belgicapress", titles=["15438406"], language="nl")
        self.assertEqual(c["params"], {"all_q": "Wróbl", "any_q": "Jan Jana", "exact_q": "Jana Kowalskiego",
                                       "none_q": "Nowak", "from_d": "1925-03-10", "to_d": "1925-03-12",
                                       "per": "15438406", "per_lang": "nl"})
        self.assertEqual(c["unsupported"], ["sort", "wildcard"])
        self.assertIn("exact_q=Jana+Kowalskiego", c["url"])
        self.assertEqual(self.c("belgicapress", titles=["Le Soir"])["unsupported"], ["sort", "title", "wildcard"])

    def test_trove_v3_params(self):
        c = self.c("trove", titles=["35"], region="nsw", language="en", near=[(["Jan", "Wróbel"], 2)])
        self.assertEqual(c["params"][0][1], 'Wróbl* AND "Jana Kowalskiego" AND (Jan OR Jana) AND "Jan Wróbel"~2 '
                                            'NOT Nowak AND date:[1925-03-10T00:00:00Z TO 1925-03-12T23:59:59Z]')
        self.assertIn(("l-title", "35"), c["params"])
        self.assertIn(("l-state", "New South Wales"), c["params"])
        self.assertEqual(c["params"][-1], ("sortby", "dateDesc"))
        self.assertEqual(c["unsupported"], ["language"])
        self.assertIn("trove.nla.gov.au/search/category/newspapers?keyword=", c["url"])

    def test_chronam_loc_params(self):
        c = self.c("chronam", titles=["sn83045462"], language="pl", region="IL")
        self.assertEqual(c["params"], [
            ("q", 'Wróbl* "Jana Kowalskiego" (Jan OR Jana) -Nowak'), ("fo", "json"),
            ("dates", "1925-03-10/1925-03-12"), ("fa", "number_lccn:sn83045462"), ("fa", "language:polish"),
            ("fa", "location_state:il"), ("sb", "date_desc")])
        self.assertEqual(c["unsupported"], ["wildcard"])
        self.assertNotIn("fo=json", c["url"])

    def test_gallica_cql(self):
        c = self.c("gallica", titles=["Le Figaro"], language="fr")
        self.assertEqual(c["params"]["query"],
                         '(gallica all "Wróbl*" and gallica adj "Jana Kowalskiego" and (gallica all "Jan" or '
                         'gallica all "Jana") not gallica all "Nowak") and dc.type all "fascicule" and '
                         'gallicapublication_date>="1925/03/10" and gallicapublication_date<="1925/03/12" and '
                         'dc.title all "Le Figaro" and dc.language all "fre" sortby dc.date/sort.descending')
        self.assertEqual(c["unsupported"], ["wildcard"])

    def test_paperspast_manual_url(self):
        c = self.c("paperspast", titles=["NZH"], any=[["a", "b"]])
        self.assertEqual(c["params"], [("query", 'Wróbl* "Jana Kowalskiego" a'), ("start_date", "10-03-1925"),
                                       ("end_date", "12-03-1925"), ("title", "NZH")])
        self.assertEqual(c["unsupported"], ["group", "not", "sort", "wildcard"])
        self.assertTrue(c["url"].startswith("https://paperspast.natlib.govt.nz/newspapers?query="))

    def test_capabilities_declared_and_listed_in_unsupported_consistently(self):
        for pid in ("delpher", "europeana_news", "internet_archive", "belgicapress", "trove", "chronam", "gallica",
                    "paperspast"):
            caps = portal(pid).PORTAL["capabilities"]
            self.assertTrue(caps <= set(pc.FEATURES), pid)
            c = self.c(pid, fuzzy=True, near=[(["Jan", "Wróbel"], 2)], pub_place="Wien", region="de", language="de")
            for feat in ("near", "fuzzy", "pub_place", "region", "language"):
                if feat in caps:
                    self.assertNotIn(feat, c["unsupported"], (pid, feat))

    def test_search_sends_exactly_the_compiled_request(self):
        q = Q(all=["Wróbel"], date_from="1925", date_to="1926", sort="date_asc")
        seen = {}

        class Http:
            def get_text(self, url, params=None, headers=None):
                seen["get_text"] = (url, params)
                return "<x/>"

            def get_json(self, url, params=None, headers=None):
                seen["get_json"] = (url, params)
                return {}

            def post_form(self, url, form):
                seen["post_form"] = (url, form)
                return "[]"
        for pid, kind, key in (("delpher", "get_text", "query"), ("belgicapress", "post_form", None),
                               ("europeana_news", "get_json", None), ("internet_archive", "get_json", None),
                               ("trove", "get_json", None)):
            seen.clear()
            mod = portal(pid)
            try:
                mod.search(Http(), "ignored", years=(1800, 1801), limit=5, q=q)
            except Exception:
                pass
            sent = seen[kind][1]
            comp = mod.compile_query(q)["params"]
            if pid == "delpher":
                self.assertEqual(sent["query"], comp["query"])
            elif pid == "belgicapress":
                self.assertEqual({k: v for k, v in sent.items() if v}, {**{k: v for k, v in comp.items()},
                                 "lang": "en", "per_type": "0", "per_sel": "0"})
            elif pid == "internet_archive":
                self.assertEqual(sent["user_query"], comp["user_query"])
                self.assertEqual(sent["sort"], comp["sort"])
            else:
                items = sent if isinstance(sent, list) else list(sent.items())
                for kv in (comp if isinstance(comp, list) else list(comp.items())):
                    self.assertIn(tuple(kv), [tuple(x) for x in items], pid)
            self.assertNotIn("1800", str(sent), pid)                  # years ignored when q is given


class PostFilterRunnerTest(unittest.TestCase):
    """newspaper_search marks hits (pass / unchecked / fail:<features>) and --strict drops the fails."""

    def run_fake(self, *extra):
        class Fake:
            PORTAL = {"id": "fake", "name": "Fake", "kinds": ["newspaper"], "regions": [], "needs": "api",
                      "key_env": None, "status": "", "manual_url": "https://f/?q={q}",
                      "syntax": {"or": None, "wildcard": None, "phrase": True}}

            def search(self, http, query, *, years=None, place=None, limit=20):
                return [pc.Hit("fake", query, "A", "https://f/1", snippet="Jan Kowalski i Wróbel"),
                        pc.Hit("fake", query, "B", "https://f/2", snippet="zmarł Jan Wróbel"),
                        pc.Hit("fake", query, "C", "https://f/3", snippet=""),
                        pc.Hit("fake", query, "D", "https://f/4", snippet="Wróbel i Jan")]

            def fetch_text(self, http, hit):
                return "Dzisiaj zmarł Jan Wróbel w Siedlcach" if hit.url.endswith("1") else "Jan z daleka i Wróbel"
        orig = ns.pc.select_portals
        ns.pc.select_portals = lambda kind, spec: {"fake": Fake()}
        try:
            out = io.StringIO()
            with tempfile.TemporaryDirectory() as texts, contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = ns.main(["--near", "Jan Wróbel", "--distance", "0", "--offline", texts, "--no-cache",
                              "--texts-dir", texts, *extra])
            return rc, out.getvalue()
        finally:
            ns.pc.select_portals = orig

    def test_marks_sorted_and_counted_by_default(self):
        rc, out = self.run_fake()
        self.assertEqual(rc, 0)
        rows = [x for x in out.splitlines() if x.startswith("| ") and "| fake |" in x]
        self.assertEqual(len(rows), 4)                                    # nothing dropped
        self.assertIn("| check |", out)
        self.assertEqual([("pass" in r, "unchecked" in r, "fail:near" in r) for r in rows],
                         [(True, False, False), (False, True, False), (False, False, True), (False, False, True)])
        self.assertIn("near post-checked: 1 pass, 2 fail, 1 unchecked", out)

    def test_strict_drops_fails_and_fetch_text_rechecks(self):
        rc, out = self.run_fake("--strict")
        rows = [x for x in out.splitlines() if x.startswith("| ") and "| fake |" in x]
        self.assertEqual(len(rows), 2)
        self.assertIn("2 dropped by --strict", out)
        rc, out = self.run_fake("--fetch-text", "4")                      # full text of A passes, D still fails
        rows = [x for x in out.splitlines() if x.startswith("| ") and "| fake |" in x]
        self.assertEqual(len(rows), 4)
        # A: snippet failed, full text passes -> pass (now first); B: snippet passed, full text fails
        self.assertEqual([r.count("fail:near") for r in rows], [0, 1, 1, 1])
        self.assertEqual(rows[0].split("|")[5].strip(), "pass")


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
        self.assertIn("query:  a Jan Wróbel -Nowak -Kowal | b Jan Wróbel -Nowak -Kowal", out)   # no shared stem: two requests
        self.assertIn("post-filtered / not applied: near", out)
        self.assertIn("plainpagefulltext:(Wrobel~2)", out)
        self.assertIn("language:pol", out)
        self.assertIn('"sort": "OLDEST"', out)

    def test_split_query(self):
        self.assertEqual(ns.split_query('"Jana Kowalskiego" Siedlce OR -Nowak'),
                         (["Siedlce"], ["Jana Kowalskiego"], ["Nowak"]))


if __name__ == "__main__":
    unittest.main()
