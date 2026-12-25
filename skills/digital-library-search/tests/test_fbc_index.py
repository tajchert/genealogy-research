import unittest

from harness import offline_http, pc, portal

Q = pc.Query


class WallTest(unittest.TestCase):
    def test_wall_page_is_not_kept_in_the_cache(self):
        dropped = []

        class Walled:
            def get_text(self, url, params=None, headers=None):
                return "<html><title>High Load - Verifying Browser</title></html>"

            def forget(self, url, params=None):
                dropped.append(params)

        with self.assertRaises(pc.WallError):
            portal("fbc_index")._solr(Walled(), [("q", "x")])
        self.assertEqual(dropped, [[("wt", "json"), ("q", "x")]])


class Stub:
    """Answers every request with one body and remembers the parameters."""

    def __init__(self, body):
        self.body, self.asked = body, []

    def get_text(self, url, params=None, headers=None):
        self.asked.append(params)
        return self.body

    def note(self, msg):
        pass

    def forget(self, url, params=None):
        pass


class FbcIndexTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("fbc_index")
        self.http = offline_http()

    def test_compile_writes_every_and(self):
        # an OR anywhere switches Solr's default AND off, so AND must be explicit
        c = self.mod.compile_query(Q(all=["parafia"], any=[["Siedlce", "Siedlcach"]], phrases=["Jan Kowalski"],
                                     exclude=["Lublin"], date_from="1900", date_to="1939-06-30", sort="date_asc"))
        self.assertEqual(c["query"], 'parafia AND "Jan Kowalski" AND (Siedlce OR Siedlcach) AND NOT Lublin')
        self.assertIn(("fq", "single_date:[1900-01-01T00:00:00Z TO 1939-06-30T23:59:59Z]"), c["params"])
        self.assertIn(("sort", "single_date asc"), c["params"])
        self.assertEqual(c["unsupported"], [])

    def test_compile_near_fuzzy_filters(self):
        c = self.mod.compile_query(Q(all=["Kowalsky", "Siedl*"], near=[(["księga", "adresowa"], 3)], fuzzy=True,
                                     titles=["Gazeta Siedlecka"], pub_place="Siedlce", language="pl", region="x"))
        self.assertEqual(c["query"], 'Kowalsky~1 AND Siedl* AND "księga adresowa"~3')
        fq = [v for k, v in c["params"] if k == "fq"]
        self.assertIn("plmet_placeOfPublishing:*Siedlce*", fq)
        self.assertIn("dc_language:pol", fq)
        self.assertTrue(any('dc_title:"Gazeta Siedlecka"' in f for f in fq))
        self.assertEqual(c["unsupported"], ["region"])

    def test_type_filter(self):
        self.assertEqual(self.mod._filters(["book"]), ['tech_type:("książka" OR "starodruk")'])
        self.assertTrue(self.mod._filters(["other"])[0].startswith("-tech_type:("))
        with self.assertRaises(ValueError):
            self.mod._filters(["film"])

    def test_series_title(self):
        st = self.mod.series_title
        self.assertEqual(st("Gazeta Siedlecka. R. 3, 1925, nr 12 (5 marca)"), st("Gazeta Siedlecka 1926 nr 1"))
        self.assertNotEqual(st("Gazeta Siedlecka 1925"), st("Gazeta Podlaska 1925"))

    def test_search_collapses_issues(self):
        hits = self.mod.search(self.http, "Siedlce", years=(1900, 1939), limit=3, types=["periodical"])
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual((h.kind, h.date, h.extra["issues"]), ("periodical", "1929", 3))
        self.assertEqual(h.extra["provider"], "Bialska Biblioteka Cyfrowa")
        self.assertEqual(h.extra["edition_id"], "2249")
        self.assertTrue(h.extra["library_url"].endswith("/dlibra/doccontent?id=2249"))
        self.assertTrue(any("undated" in n for n in self.http.take_notes(None)))

    def test_search_plain(self):
        hits = self.mod.search(self.http, "", limit=3, collapse=False,
                               q=Q(phrases=["księga adresowa"], any=[["Siedlce", "Lublin"]]))
        self.assertEqual(len(hits), 3)
        self.assertLess(hits[0].extra["total"], 100)          # 245 000 when the ANDs are left out
        self.assertIn("adresowa", hits[0].title.lower())

    def test_facet_providers(self):
        f = self.mod.facet_providers(self.http, "Siedlce", (1900, 1939))
        self.assertEqual(next(iter(f)), "Bialska Biblioteka Cyfrowa")
        self.assertEqual(list(f.values()), sorted(f.values(), reverse=True))

    def test_provider_filter_sent(self):
        stub = Stub('{"response": {"docs": [], "numFound": 0}}')
        self.mod.search(stub, "Siedlce", providers=["CBN Polona"], collapse=False, limit=2)
        self.assertIn(("fq", 'europeana_dataProvider:("CBN Polona")'), stub.asked[0])

    def test_wall_is_reported(self):
        with self.assertRaises(pc.WallError):
            self.mod.search(Stub("<html><title>High Load - Verifying Browser</title>"), "Siedlce", limit=1)


if __name__ == "__main__":
    unittest.main()
