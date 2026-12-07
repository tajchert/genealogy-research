"""Advanced query, east/central adapters: anno, kramerius, dlibra_fulltext, epaveldas, libraria, periodika,
digar, jpress. Pure-function tests, no network; the live counts behind each declared capability are in the
adapters' docstrings (checked Dec 2026).
"""
import unittest

from harness import portal
import portal_common as pc

Q = pc.Query


class AnnoTest(unittest.TestCase):
    def test_lucene_text_filters_and_unsupported(self):
        c = portal("anno").compile_query(Q(all=["Jan"], any=[["Wróbel", "Wróblewski"]], phrases=["Chata Rodzinna"],
                                           exclude=["Nowak"], near=[(["Jan", "Wróbel"], 3)], date_from="1936",
                                           date_to="1936", titles=["Słowo"], language="pl", sort="date_desc",
                                           fuzzy=True))
        self.assertEqual(c["query"], 'Jan AND "Chata Rodzinna" AND (Wróbel OR Wróblewski) AND "Jan Wróbel"~3 NOT Nowak')
        p = c["params"]
        self.assertEqual((p["dateFrom"], p["dateTo"], p["title"], p["language"], p["sort"]),
                         ("1936-01-01", "1936-12-31", "Słowo", "pol", "date desc"))
        self.assertEqual(c["unsupported"], ["fuzzy"])
        self.assertIn("dateFrom=01.01.1936", c["url"])

    def test_several_titles_post_filtered(self):
        c = portal("anno").compile_query(Q(all=["Wróbel"], titles=["A", "B"]))
        self.assertNotIn("title", c["params"])
        self.assertIn("title", c["unsupported"])

    def test_search_sends_compiled_params(self):
        sent = []

        class FakeHttp:
            def get_json(self, url, params=None, headers=None):
                sent.append((url, params))
                return {"documents": [], "totalHits": 0}
        portal("anno").search(FakeHttp(), "x", years=(1800, 1801), limit=3, q=Q(all=["Wróbel"], date_from="1936"))
        url, p = sent[0]
        self.assertTrue(url.endswith("/complex"))
        self.assertEqual((p["text"], p["dateFrom"]), ("Wróbel", "1936-01-01"))


class KrameriusTest(unittest.TestCase):
    def test_solr_pairs(self):
        c = portal("kramerius").compile_query(Q(all=["Wróbel~"], exclude=["Nowak"], date_from="1936-03",
                                                titles=["Slovo"], sort="date_asc", language="pl"))
        p = c["params"]
        self.assertTrue(p[0][1].startswith("text_ocr:(") and "AND NOT Nowak" in p[0][1])
        self.assertTrue(any(k == "fq" and v.startswith("datum:[1936-03-01T00:00:00Z TO ") for k, v in p))
        self.assertIn(("fq", 'root_title:"Slovo"'), p)
        self.assertIn(("sort", "datum asc"), p)
        self.assertEqual(c["unsupported"], ["language"])

    def test_search_sends_compiled_params(self):
        sent = []

        class FakeHttp:
            def get_json(self, url, params=None, headers=None):
                sent.append(params)
                return {"response": {"docs": [], "numFound": 0}}
        portal("kramerius").search(FakeHttp(), "x", limit=3, q=Q(near=[(["Jan", "Wróbel"], 2)]))
        self.assertEqual(sent[0][0], ("q", 'text_ocr:("Jan Wróbel"~2)'))
        self.assertIn(("rows", 3), sent[0])


class DlibraTest(unittest.TestCase):
    def test_text_and_language_filter(self):
        c = portal("dlibra_fulltext").compile_query(Q(all=["Wróbel"], any=[["Jan", "Jana"]], exclude=["Nowak"],
                                                       language="pl", date_from="1936", titles=["Słowo"]))
        self.assertEqual(c["query"], "Wróbel AND (Jan OR Jana) NOT Nowak")
        self.assertEqual(c["params"]["qf"], ["Language:pol"])
        self.assertEqual(c["unsupported"], ["date_year", "title"])


class EpaveldasTest(unittest.TestCase):
    def test_body_years_and_title(self):
        c = portal("epaveldas").compile_query(Q(all=["Jan"], any=[["Wróbel", "Wróblewski"]], exclude=["Chata"],
                                                date_from="1936-03-01", date_to="1936-05-31", titles=["Słowo"],
                                                near=[(["a", "b"], 2)], sort="date_asc"))
        b = c["body"]
        self.assertEqual(b["text"], "Jan AND (Wróbel OR Wróblewski) AND a AND b AND NOT Chata")
        self.assertEqual((b["fromDate"], b["toDate"], b["title"]), ("1936-01-01", "1936-12-31", "Słowo"))
        self.assertEqual(c["unsupported"], ["date_day", "near", "sort"])

    def test_wildcard_stripped_and_flagged(self):
        c = portal("epaveldas").compile_query(Q(all=["Wróbl*"]))
        self.assertEqual((c["body"]["text"], c["unsupported"]), ("Wróbl", ["wildcard"]))

    def test_search_posts_advanced_body(self):
        sent = []

        class FakeHttp:
            def post_json(self, url, body):
                sent.append((url, body))
                return {"items": [], "count": 0}
        portal("epaveldas").search(FakeHttp(), "x", limit=5, q=Q(all=["Wróbel"]))
        url, b = sent[0]
        self.assertTrue(url.endswith("/advancedSearch"))
        self.assertEqual((b["text"], b["pageSize"]), ("Wróbel", 5))


class SimpleAdaptersTest(unittest.TestCase):
    def test_libraria_phrase_and_near(self):
        m = portal("libraria")
        self.assertEqual(m.PORTAL["capabilities"], {"phrase", "near"})
        c = m.compile_query(Q(all=["Jan"], phrases=["Chata Rodzinna"], near=[(["Jan", "Wróbel"], 3)], exclude=["x"]))
        self.assertEqual(c["query"], 'Jan "Chata Rodzinna" "Jan Wróbel"~3')
        self.assertEqual(c["unsupported"], ["not"])
        self.assertIn("Search=", c["url"])

    def test_libraria_wildcard_near_is_post_filtered(self):
        c = portal("libraria").compile_query(Q(near=[(["Wrob*", "Jan"], 3)]))
        self.assertEqual((c["query"], c["unsupported"]), ("Wrob* Jan", ["wildcard", "near"]))

    def test_manual_and_browser_portals_declare_nothing(self):
        for pid in ("periodika", "digar", "jpress"):
            m = portal(pid)
            self.assertFalse(m.PORTAL.get("capabilities"))
            c = m.compile_query(Q(all=["Jan"], phrases=["Jan Wróbel"], date_from="1930"))
            self.assertEqual(c["query"], 'Jan "Jan Wróbel"')
            self.assertEqual(c["unsupported"], ["date_year"])
            self.assertIn("%22Jan%20Wr", c["url"])

    def test_walled_search_raises_with_compiled_url(self):
        for pid in ("digar", "jpress"):
            with self.assertRaises(pc.WallError) as cx:
                portal(pid).search(None, "x", q=Q(all=["Wróbel"]))
            self.assertIn("Wr%C3%B3bel", str(cx.exception) + str(getattr(cx.exception, "url", "")))


if __name__ == "__main__":
    unittest.main()
