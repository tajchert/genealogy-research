import unittest

from harness import offline_http, portal


class EuropeanaTest(unittest.TestCase):
    def test_photo_search(self):
        mod = portal("europeana")
        self.assertEqual(mod.PORTAL["id"], "europeana")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertTrue(h.url.startswith("https://www.europeana.eu/item/"))
        self.assertNotIn("utm_", h.url)
        self.assertTrue(h.title and h.holder and h.image_url.startswith("http"))
        self.assertEqual(h.kind, "photo")
        self.assertEqual(h.rights, "public domain")


if __name__ == "__main__":
    unittest.main()
