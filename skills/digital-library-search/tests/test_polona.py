import unittest

from harness import offline_http, portal


class PolonaTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("polona")
        self.http = offline_http()

    def test_meta(self):
        self.assertEqual(self.mod.PORTAL["id"], "polona")
        self.assertIn("photo", self.mod.PORTAL["kinds"])
        self.assertIn("newspaper", self.mod.PORTAL["kinds"])

    def test_photo_mode(self):
        hits = self.mod.search(self.http, "Siedlce", years=(1900, 1939), place="Siedlce", limit=3, mode="photo")
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "postcard")
        self.assertTrue(h.url.startswith("https://polona.pl/item-view/"))
        self.assertIn("Siedl", h.title)
        self.assertTrue(h.iiif_manifest.endswith("/manifest.json"))
        self.assertTrue(h.image_url.startswith("https://polona.pl/api/download/"))
        self.assertTrue(h.holder and h.signature and h.date)

    def test_newspaper_mode_and_fetch_text(self):
        hits = self.mod.search(self.http, '"Jana Kowalskiego"', years=(1900, 1939), place="Siedlce", limit=3,
                               mode="newspaper")
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "newspaper-page")
        self.assertIn("**", h.snippet)          # OCR highlight kept as **bold**
        self.assertTrue(h.page.startswith("scan "))
        self.assertIn("?page=", h.url)
        text = self.mod.fetch_text(self.http, h)
        self.assertIn("Kowalskiego", text)


if __name__ == "__main__":
    unittest.main()
