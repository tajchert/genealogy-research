import unittest

from harness import offline_http, portal


class CommonsTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("commons")

    def test_wikidata_category(self):
        self.assertEqual(self.mod.commons_category(offline_http(), "Siedlce"), "Siedlce")

    def test_photo_search_by_decade_category(self):
        hits = self.mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.url.startswith("https://commons.wikimedia.org/wiki/File:") for h in hits))
        self.assertTrue(all(h.date for h in hits))
        self.assertTrue(any("category" in h.extra["via"] for h in hits))
        self.assertTrue(hits[0].image_url.startswith("https://"))
        self.assertTrue(hits[0].rights)

    def test_year_filter(self):
        self.assertTrue(self.mod._in_range("1915–1920", (1900, 1939)))
        self.assertFalse(self.mod._in_range("2013-07-26 16:50:20", (1900, 1939)))
        self.assertTrue(self.mod._in_range("", (1900, 1939)))   # undated files stay


if __name__ == "__main__":
    unittest.main()
