import unittest

from harness import offline_http, portal


class NacTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("nac")

    def test_meta(self):
        self.assertEqual(self.mod.PORTAL["needs"], "browser")

    def test_parse_fixture(self):
        hits = self.mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "photo")
        self.assertTrue(h.url.startswith("https://www.szukajwarchiwach.gov.pl/jednostka/"))
        self.assertIn("Siedlce", h.title)
        self.assertTrue(h.signature and h.holder and h.date)
        self.assertTrue(h.image_url.startswith("https://photos.szukajwarchiwach.gov.pl/"))
        self.assertNotIn("Rozwiń", h.snippet)
        self.assertGreater(h.extra["total"], 100)

    def test_years_filter(self):
        self.assertTrue(self.mod._in_years("1781-1950", (1900, 1939)))
        self.assertFalse(self.mod._in_years("1850-1860", (1900, 1939)))
        self.assertTrue(self.mod._in_years("", (1900, 1939)))

    def test_wall_page_is_detected(self):
        import portal_common as pc
        self.assertTrue(pc.detect_wall('<script src="/_Incapsula_Resource?SWJIYLWA=1"></script>', {}))


if __name__ == "__main__":
    unittest.main()
