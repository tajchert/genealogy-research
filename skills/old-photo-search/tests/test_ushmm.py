import unittest

from harness import offline_http, portal


class UshmmTest(unittest.TestCase):
    def test_parse_fixture(self):
        mod = portal("ushmm")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1945), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "photo")
        self.assertTrue(h.url.startswith("https://collections.ushmm.org/search/catalog/"))
        self.assertIn("1939", h.date)
        self.assertNotIn("Date:", h.date)

    def test_418_is_a_wall(self):
        import portal_common as pc

        class Refusing:
            def get_text(self, url, params=None, headers=None):
                raise pc.FetchError(url, "HTTP 418", status=418)

        with self.assertRaises(pc.WallError):
            portal("ushmm").search(Refusing(), "Siedlce")


if __name__ == "__main__":
    unittest.main()
