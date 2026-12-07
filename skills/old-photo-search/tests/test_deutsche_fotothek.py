import unittest

from harness import offline_http, portal


class DeutscheFotothekTest(unittest.TestCase):
    def test_parse_fixture(self):
        mod = portal("deutsche_fotothek")
        hits = mod.search(offline_http(), "Dresden", place="Dresden", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "photo")
        self.assertTrue(h.url.startswith("https://www.deutschefotothek.de/documents/obj/"))
        self.assertNotIn("<", h.title)
        self.assertTrue(h.image_url.startswith("https://"))

    def test_year_filter(self):
        mod = portal("deutsche_fotothek")
        self.assertEqual(mod.search(offline_http(), "Dresden", years=(1950, 1960), limit=3), [])


if __name__ == "__main__":
    unittest.main()
