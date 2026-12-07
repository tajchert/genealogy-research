"""Offline tests for the PastVu, Herder-Institut, Bildarchiv Ostpreußen and Wien Museum adapters.

Fixtures were recorded with photo_search.py --place <P> [--years 1900-1939] --limit 3 --portals <id>
(pastvu Siedlce, herder Lublin without years, ostpreussen Tilsit, wienmuseum Lemberg); the tests pass the
same arguments. The Wien Museum search key is never stored: the tests set a dummy WIENMUSEUM_SEARCH_KEY.
"""
import os
import unittest

from harness import offline_http, portal
from portal_common import FetchError, WallError

YEARS = (1900, 1939)


class PastvuTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("pastvu")

    def test_parse_point(self):
        p = self.mod.parse_point
        self.assertEqual(p("52.1676,22.29"), (52.1676, 22.29, self.mod.DEFAULT_RADIUS))
        self.assertEqual(p(" 52.1676 ; 22.29 ; 3000 "), (52.1676, 22.29, 3000))
        self.assertEqual(p("-33.9,151.2,800"), (-33.9, 151.2, 800))
        self.assertIsNone(p("Siedlce"))
        self.assertIsNone(p("91,10"))          # latitude out of range
        self.assertIsNone(p(""))
        self.assertIsNone(p(None))

    def test_literal_point_needs_no_request(self):
        geo = self.mod.geocode(offline_http(), "52.17,22.28,2500")
        self.assertEqual(geo, (52.17, 22.28, 2500, "literal coordinates"))

    def test_geocode_via_wikidata_fixture(self):
        geo = self.mod.geocode(offline_http(), "Siedlce")
        self.assertIsNotNone(geo)
        self.assertAlmostEqual(geo[0], 52.18, delta=0.05)
        self.assertAlmostEqual(geo[1], 22.28, delta=0.05)
        self.assertTrue(geo[3].startswith("Wikidata Q"))

    def test_search_fixture(self):
        hits = self.mod.search(offline_http(), "Siedlce", years=YEARS, place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        for h in hits:
            self.assertEqual(h.portal, "pastvu")
            self.assertTrue(h.url.startswith("https://pastvu.com/p/"))
            self.assertEqual(h.signature, h.url.rsplit("/", 1)[-1])
            self.assertTrue(h.image_url.startswith("https://pastvu.com/_p/d/"))
            self.assertIn("CC BY-NC", h.rights)
            self.assertLess(h.extra["distance_m"], 5000)           # inside the default radius
            self.assertTrue(1900 <= int(h.date[:4]) <= 1939, h.date)
        self.assertTrue(any("Siedlce" in h.title or "Siedlc" in h.title for h in hits))
        # details were fetched for the top hits: holder points at the source archive
        self.assertTrue(any(h.holder.startswith("PastVu; source: http") for h in hits))

    def test_alt_name_forms_ask_once(self):
        http = offline_http()
        first = self.mod.search(http, "Siedlce", years=YEARS, place="Siedlce", limit=3)
        again = self.mod.search(http, "Siedlce", years=YEARS, place="Siedlce", limit=3)
        self.assertEqual(len(first), 3)
        self.assertEqual(again, [])

    def test_metres(self):
        self.assertAlmostEqual(self.mod._metres(52.0, 22.0, 52.0, 22.0), 0, delta=1)
        self.assertAlmostEqual(self.mod._metres(52.0, 22.0, 52.01, 22.0), 1112, delta=5)


class OstpreussenTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("ostpreussen")

    def test_search_fixture(self):
        hits = self.mod.search(offline_http(), "Tilsit", years=YEARS, place="Tilsit", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.title, "Tilsit, Stolbecker Straße 48")
        self.assertEqual(h.date, "1907-1909")
        self.assertEqual(h.url, "https://bildarchiv-ostpreussen.de/suche/index.html?ids=22")
        self.assertEqual(h.signature, "ID000022")
        self.assertTrue(h.image_url.startswith("https://files.bildarchiv-ostpreussen.de/files/scans/"))
        self.assertEqual(h.extra["area"], "Stadtkreis Tilsit")
        self.assertGreater(h.extra["total_matches"], 3)
        self.assertTrue(all("Tilsit" in x.title for x in hits))

    def test_parse_handles_missing_arrays(self):
        hits = self.mod.parse({"id": ["7"], "titel_de": [""], "aufnahmedatumvon": [0]}, "x")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].title, "Bild 7")
        self.assertEqual(hits[0].date, "")
        self.assertEqual(hits[0].signature, "ID000007")

    def test_fetch_text_from_hit_fields(self):
        hit = self.mod.search(offline_http(), "Tilsit", years=YEARS, place="Tilsit", limit=3)[0]
        text = self.mod.fetch_text(None, hit)
        self.assertIn("Tilsit, Stolbecker Straße 48", text)
        self.assertIn("Aufnahmedatum: 1907-1909", text)
        self.assertIn("Gebiet: Stadtkreis Tilsit", text)


class WienMuseumTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("wienmuseum")
        self._old = os.environ.get("WIENMUSEUM_SEARCH_KEY")
        os.environ["WIENMUSEUM_SEARCH_KEY"] = "0" * 40         # dummy: fixtures ignore headers

    def tearDown(self):
        if self._old is None:
            os.environ.pop("WIENMUSEUM_SEARCH_KEY", None)
        else:
            os.environ["WIENMUSEUM_SEARCH_KEY"] = self._old

    def test_search_fixture(self):
        hits = self.mod.search(offline_http(), "Lemberg", years=YEARS, place="Lemberg", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.url, "https://sammlung.wienmuseum.at/objekt/104469/")
        self.assertEqual(h.kind, "postcard")
        self.assertEqual(h.date, "1915")
        self.assertEqual(h.signature, "40092/3")
        self.assertIn("CC0", h.rights)
        self.assertTrue(h.image_url.startswith("https://sammlung.wienmuseum.at/images/objects/"))
        self.assertEqual(h.extra["total"], 31)
        self.assertTrue(all(x.extra["open_content"] for x in hits))

    def test_fetch_text_has_citation(self):
        hit = self.mod.search(offline_http(), "Lemberg", years=YEARS, place="Lemberg", limit=3)[0]
        text = self.mod.fetch_text(None, hit)
        self.assertIn("Lemberg", text)
        self.assertIn("Österreichische Photographische Gesellschaft", text)

    def test_filters(self):
        self.assertEqual(self.mod._filters((1900, 1939)), ["lowerBound <= 1939", "upperBound >= 1900"])
        self.assertEqual(self.mod._filters((None, 1939)), ["lowerBound <= 1939"])
        self.assertEqual(self.mod._filters(None), [])

    def test_key_extraction_and_chunk_map(self):
        self.assertEqual(self.mod.extract_key('x={host:"a",apiKey:"%s"}' % ("ab12" * 10)), "ab12" * 10)
        self.assertEqual(self.mod.extract_key("no key here"), "")
        main = 'a={187:"search",201:"other"};b={187:"%s",201:"ffff"}' % ("0123456789abcdef" * 2)
        self.assertEqual(self.mod._chunk_url(main), f"{self.mod.BASE}/dist/js/search.{'0123456789abcdef' * 2}.js")
        self.assertEqual(self.mod._chunk_url("nothing"), "")

    def test_changed_site_is_a_clear_error(self):
        os.environ.pop("WIENMUSEUM_SEARCH_KEY", None)
        self.mod._KEY.clear()

        class Stub:
            def get_text(self, url, **kw):
                return "<html>no scripts</html>"

        with self.assertRaises(FetchError):
            self.mod.search_key(Stub())


if __name__ == "__main__":
    unittest.main()
