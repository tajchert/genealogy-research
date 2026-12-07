import unittest

from harness import offline_http, portal


class BundesarchivBildTest(unittest.TestCase):
    def test_parse_fixture(self):
        mod = portal("bundesarchiv_bild")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1945), place="Siedlce", limit=3)
        self.assertGreaterEqual(len(hits), 1)
        h = hits[0]
        self.assertEqual(h.kind, "photo")
        self.assertTrue(h.signature)
        self.assertTrue(h.url.startswith("https://bild.bundesarchiv.de/dba/de/search/?query="))
        self.assertTrue(h.image_url.startswith("https://bild.bundesarchiv.de/"))
        self.assertNotIn("<", h.title)
        self.assertTrue(h.date)


if __name__ == "__main__":
    unittest.main()
