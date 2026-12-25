import contextlib
import io
import os
import time
import unittest
from unittest import mock

from harness import FIXTURES, offline_http, portal
import dlibra_client
import portal_common as pc
import registry


def hits(lib, n):
    return [pc.Hit(portal="dlibra", query="q", title=f"{lib}{i}", url=f"https://{lib}/{i}", extra={"library": lib})
            for i in range(n)]


class PortalTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("dlibra")
        for p in (mock.patch.object(registry, "PATH", os.path.join(FIXTURES, "dlibra_registry.json")),
                  mock.patch.object(self.mod, "GRACE", 0.4), mock.patch.object(self.mod, "MAX_WAIT", 0.4)):
            p.start()
            self.addCleanup(p.stop)
        self.http = offline_http()
        self.http.set_portal("dlibra")

    def search(self, answers, *args, **kw):
        """answers: {id: number of hits, seconds of silence (float), or an exception}"""
        self.asked = []

        def fake(http, lib, query, **k):
            self.asked.append((lib["id"], query, k))
            a = answers.get(lib["id"], 0)
            if isinstance(a, Exception):
                raise a
            if isinstance(a, float):
                time.sleep(a)
                a = 1
            return hits(lib["id"], a)[:k["limit"]], a
        with mock.patch.object(dlibra_client, "search", fake), contextlib.redirect_stderr(io.StringIO()) as err:
            try:
                return self.mod.search(self.http, *args, **kw)
            finally:
                self.err = err.getvalue()

    def test_meta(self):
        self.assertIn("dlibra", pc.load_portals("newspaper"))
        self.assertLessEqual(self.mod.PORTAL["capabilities"], set(pc.FEATURES))

    def test_interleaved_with_totals(self):
        out = self.search({"jbc": 5, "pbc": 2, "sacz": 1}, "Kowalski", limit=5)
        self.assertEqual([h.title for h in out], ["jbc0", "pbc0", "sacz0", "jbc1", "pbc1"])
        self.assertEqual(out[0].extra["library_totals"], {"jbc": 5, "pbc": 2, "sacz": 1, "bmino": 0})
        self.assertIn("robots.txt closes the site", " ".join(self.http.take_notes()))
        self.assertIn("mbc.cyfrowemazowsze.pl", self.err)          # the link for the user
        self.assertNotIn("mbc", [a[0] for a in self.asked])
        self.assertNotIn("omk", [a[0] for a in self.asked])

    def test_cap_and_types(self):
        out = self.search({"jbc": 50}, "Kowalski", limit=40, types="book")
        self.assertEqual(len(out), self.mod.PER_LIBRARY)
        self.assertEqual(self.asked[0][2]["types"], "book")
        self.assertEqual(len(self.search({"jbc": 50}, "Kowalski", limit=40, libraries="jbc", mode="newspaper")), 40)
        self.assertEqual(self.asked[0][2]["types"], ["newspaper", "periodical"])

    def test_slow_library_does_not_block(self):
        t = time.monotonic()
        out = self.search({"jbc": 1, "pbc": 3.0}, "Kowalski")
        self.assertLess(time.monotonic() - t, 2)
        self.assertEqual([h.title for h in out], ["jbc0"])
        self.assertIn("pbc (slow)", " ".join(self.http.take_notes()))

    def test_stuck_libraries_free_their_places(self):
        with mock.patch.object(self.mod, "PARALLEL", 1), mock.patch.object(self.mod, "STUCK", 0.1):
            out = self.search({"jbc": 3.0, "pbc": 1}, "Kowalski")
        self.assertEqual([h.title for h in out], ["pbc0"])

    def test_errors(self):
        wall = pc.WallError("https://pbc.gda.pl")
        out = self.search({"jbc": 1, "pbc": wall}, "Kowalski")
        self.assertEqual(len(out), 1)
        self.assertIn("pbc (bot wall)", " ".join(self.http.take_notes()))
        with self.assertRaises(pc.WallError):
            self.search({"jbc": wall}, "Kowalski", libraries="jbc")
        with self.assertRaises(pc.WallError):
            self.search({}, "Kowalski", libraries="mbc")
        with self.assertRaises(ValueError):
            self.search({}, "Kowalski", libraries="omk")

    def test_robots_ignore(self):
        self.http.robots = "ignore"
        self.search({}, "Kowalski")
        self.assertIn("mbc", [a[0] for a in self.asked])

    def test_place_joins_plain_query(self):
        self.search({}, "Kowalski", place="Lublin", libraries="jbc")
        self.assertEqual(self.asked[0][1], "Kowalski Lublin")

    def test_compile_query(self):
        c = self.mod.compile_query(pc.Query(all=["Kowalski"], date_from="1920", date_to="1925-06", language="pl",
                                            pub_place="Lwów"))
        self.assertEqual(c["query"], "Kowalski")
        self.assertEqual(c["params"]["qf"], ["Date_range:19200101~19250630", "Language:pol"])
        self.assertEqual(c["unsupported"], ["pub_place"])
        self.assertIn("Date_range%3A19200101~19250630", c["url"])

    def test_title_id_needs_one_library(self):
        q = pc.Query(all=["Kowalski"], titles=["152129"])
        with self.assertRaises(ValueError):
            self.search({}, "Kowalski", q=q)
        self.assertEqual(len(self.search({"jbc": 1}, "Kowalski", q=q, libraries="jbc")), 1)

    def test_recorded_library(self):
        with contextlib.redirect_stderr(io.StringIO()):
            out = self.mod.search(self.http, "Kowalski", limit=3, libraries="sacz")
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0].extra["library_totals"], {"sacz": 478})

    def test_fetch_text(self):
        h = pc.Hit(portal="dlibra", query="Kowalski", title="t", url="u", snippet="short",
                   extra={"library": "jbc", "elementId": "1"})
        with mock.patch.object(dlibra_client, "text", return_value=[{"page": 2, "text": "Jan Kowalski", "url": "u"}]):
            self.assertEqual(self.mod.fetch_text(self.http, h), "[scan 2] Jan Kowalski")
        with mock.patch.object(dlibra_client, "text", side_effect=pc.FetchError("u", "x")):
            self.assertEqual(self.mod.fetch_text(self.http, h), "short")
        part = dlibra_client.Pages([{"page": 2, "text": "Jan Kowalski", "url": "u"}])
        part.searched, part.total, part.unread = [1, 2], 9, [3, 4, 5, 6, 7, 8, 9]
        with mock.patch.object(dlibra_client, "text", return_value=part):
            self.assertRegex(self.mod.fetch_text(self.http, h), r"(?s)^Searched pages 1-2 of 9 only.*\[scan 2\] Jan Kowalski$")


if __name__ == "__main__":
    unittest.main()
