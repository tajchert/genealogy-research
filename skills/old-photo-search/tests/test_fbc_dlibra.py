import unittest

from harness import offline_http, portal


class FbcDlibraTest(unittest.TestCase):
    def test_photo_search(self):
        mod = portal("fbc_dlibra")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "postcard")
        self.assertTrue(h.url.startswith("http"))
        self.assertIn("Siedlce", h.title)
        self.assertTrue(h.holder and h.date)
        self.assertEqual(h.rights, "public domain")
        self.assertNotIn("Polona", h.holder)

    def test_wall_page_raises(self):
        import portal_common as pc

        class Walled:
            def get_text(self, url, params=None, headers=None):
                return "<title>High Load - Verifying Browser</title>"

        with self.assertRaises(pc.WallError):
            portal("fbc_dlibra").search(Walled(), "Siedlce")


if __name__ == "__main__":
    unittest.main()
