import io
import contextlib
import unittest

from harness import FIXTURES
import photo_search as ps


class PhotoSearchTest(unittest.TestCase):
    def test_offline_run(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = ps.main(["--place", "Siedlce", "--years", "1900-1939", "--limit", "3", "--portals", "polona",
                          "--offline", FIXTURES, "--no-cache"])
        self.assertEqual(rc, 0)
        self.assertIn("polona.pl/item-view/", out.getvalue())

    def test_photos_sorted_before_maps_and_documents(self):
        import tempfile
        import portal_common as pc

        class Fake:
            PORTAL = {"id": "fake", "needs": "api", "manual_url": "https://m/?q={q}"}

            def search(self, http, query, *, years=None, place=None, limit=20, mode=None):
                return [pc.Hit("fake", query, "map", "https://f/1", kind="other"),
                        pc.Hit("fake", query, "card", "https://f/2", kind="postcard"),
                        pc.Hit("fake", query, "doc", "https://f/3", kind="other"),
                        pc.Hit("fake", query, "photo", "https://f/4", kind="photo")]
        orig = ps.pc.select_portals
        ps.pc.select_portals = lambda kind, spec: {"fake": Fake()}
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                ps.main(["--place", "Siedlce", "--no-cache", "--offline", FIXTURES])
            rows = [x.split("|")[5].strip() for x in out.getvalue().splitlines() if "| fake |" in x]
            self.assertEqual(rows, ["card", "photo", "map", "doc"])
        finally:
            ps.pc.select_portals = orig


if __name__ == "__main__":
    unittest.main()
