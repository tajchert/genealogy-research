import unittest

from harness import offline_http, portal


class FotopolskaTest(unittest.TestCase):
    def test_parse_fixture(self):
        mod = portal("fotopolska")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.title, "Siedlce")
        self.assertEqual(h.url, "https://fotopolska.eu/m30598,Siedlce.html")
        self.assertEqual(h.extra["type"], "miejscowość")
        self.assertTrue(h.image_url.startswith("https://fotopolska.eu/foto/"))
        self.assertTrue(any("zdjęć" in x.snippet for x in hits))


if __name__ == "__main__":
    unittest.main()
