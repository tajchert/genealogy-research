import unittest

from harness import offline_http, portal
import portal_common as pc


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

    def test_library_mode(self):
        hits = self.mod.search(self.http, "Kowalski", years=(1900, 1939), limit=3, mode="library")
        self.assertIn("library", self.mod.PORTAL["kinds"])
        self.assertEqual([h.extra["type"] for h in hits], ["periodical", "book", "periodical"])
        self.assertEqual(hits[1].kind, "other")
        self.assertIn("Lista strat", hits[1].title)

    def test_library_types_fetch_text_and_compile_query(self):
        hits = self.mod.search(self.http, "Kowalski", years=(1900, 1939), limit=2, mode="library", types=["book"])
        self.assertEqual({h.extra["category"] for h in hits}, {"Książki"})
        self.assertIn("Kowalski", self.mod.fetch_text(self.http, hits[0]))
        q = pc.Query(all=["Kowalski"])

        def cats(**kw):
            return self.mod.compile_query(q, **kw)["body"]["filters"]["keywordFilters"]["category"]
        self.assertIn("Książki", cats(mode="library"))
        self.assertEqual(cats(mode="library", types="book"), ["Książki"])
        self.assertEqual(cats(), ["Czasopisma", "Prasa"])          # newspaper default unchanged
        with self.assertRaises(ValueError):
            cats(mode="library", types=["books"])


if __name__ == "__main__":
    unittest.main()
