import unittest

from harness import offline_http, pc, portal


class BibliotekaNaukiTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("bibliotekanauki")

    def test_compile(self):
        c = self.mod.compile_query(pc.Query(all=["parafia"], phrases=["Jan Kowalski"], exclude=["Lublin"],
                                            any=[["Siedlce", "Siedlcach"]], date_from="1990", date_to="2010"))
        # bare words are ORed by the site, so every word is quoted
        self.assertTrue(c["query"].startswith('"parafia" "Jan Kowalski"'))
        self.assertIn("-Lublin", c["query"])
        crit = c["body"]["searchCriteria"]
        self.assertEqual((crit["publishedDateFrom"], crit["publishedDateTo"]), ("1990", "2010"))
        self.assertIn("group", c["unsupported"])

    def test_search(self):
        hits = self.mod.search(offline_http(), "Siedlce Łuków", limit=2)
        self.assertEqual(len(hits), 2)
        h = hits[0]
        self.assertEqual((h.kind, h.date), ("article", "2014"))
        self.assertEqual(h.url, "https://bibliotekanauki.pl/articles/517511")
        self.assertEqual(h.extra["pdf"], h.url + ".pdf")
        self.assertTrue(h.extra["authors"])


if __name__ == "__main__":
    unittest.main()
