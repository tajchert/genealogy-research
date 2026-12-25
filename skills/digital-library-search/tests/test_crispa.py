import unittest

from harness import offline_http, pc, portal

PAGE = "## SOURCE METADATA START\n# PAGE_NUMBER: {}\n## SOURCE METADATA END\n## SOURCE TEXT START\n{}\n## SOURCE TEXT END\n"


class CrispaTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("crispa")

    def test_compile_one_phrase(self):
        c = self.mod.compile_query(pc.Query(phrases=["Jan Kowalski"], exclude=["Lublin"], date_from="1900",
                                            date_to="1939", sort="date_asc"))
        self.assertEqual(c["params"], {"phrase": '"Jan Kowalski"', "sort": "date", "desc": "false"})
        self.assertEqual(c["unsupported"], ["date_year", "not"])

    def test_search(self):
        hits = self.mod.search(offline_http(), '"Jan Kowalski"', limit=2)
        self.assertEqual(len(hits), 2)
        h = hits[0]
        self.assertEqual((h.kind, h.date, h.page), ("periodical", "1907", "scan 12"))
        self.assertIn("**Kowalskiego**", h.snippet)
        self.assertEqual(h.url, "https://crispa.uw.edu.pl/object/files/248070/display/Default")

    def test_fetch_text_returns_matching_page(self):
        class Stub:
            def get_text(self, url, **kw):
                assert url.endswith("/api/object/248070/text")
                return PAGE.format(11, "nic") + PAGE.format(12, "Jana Kowalskiego") + PAGE.format(13, "dalej")

        h = self.mod.search(offline_http(), '"Jan Kowalski"', limit=2)[0]
        text = self.mod.fetch_text(Stub(), h)
        self.assertEqual(text, "[scan 12]\nJana Kowalskiego")


if __name__ == "__main__":
    unittest.main()
