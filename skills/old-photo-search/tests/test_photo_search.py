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


if __name__ == "__main__":
    unittest.main()
