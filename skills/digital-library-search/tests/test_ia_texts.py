import unittest

from harness import offline_http, pc, portal


class IaTextsTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("ia_texts")

    def test_compile(self):
        c = self.mod.compile_query(pc.Query(all=["parafi*"], any=[["Siedlce", "Siedlcach"]], phrases=["Jan Kowalski"],
                                            exclude=["Lublin"], date_from="1900", date_to="1939", sort="date_asc"))
        self.assertEqual(c["query"], 'parafi* AND "Jan Kowalski" AND ("Siedlce" OR "Siedlcach") -"Lublin"')
        self.assertTrue(c["params"]["user_query"].endswith("AND language:(Polish OR pol) AND year:[1900 TO 1939]"))
        self.assertEqual(c["params"]["sort"], "date:asc")
        self.assertEqual(c["unsupported"], [])

    def test_search(self):
        hits = self.mod.search(offline_http(), "Kowalski Siedlce", years=(1900, 1939), limit=3)
        self.assertEqual(len(hits), 3)
        for h in hits:
            self.assertTrue(h.url.startswith("https://archive.org/details/" + h.extra["identifier"]))
            self.assertTrue(1900 <= int(h.date[:4]) <= 1939)
        self.assertIn("**", hits[0].snippet)

    def test_retry_changes_the_request(self):
        sizes = []

        class Stub:
            offline = True

            def get_json(self, url, params=None):
                sizes.append(params["hits_per_page"])
                if len(sizes) == 1:
                    e = pc.FetchError(url, "HTTP 400", status=400)
                    e.body = '{"error": "HTTP 502"}'
                    raise e
                if len(sizes) == 2:
                    return {"response": {"error": {"message": "HTTP 502"}}}
                return {"response": {"body": {"hits": {"total": 0, "hits": []}}}}

            def forget(self, *a, **kw):
                pass

        self.assertEqual(self.mod.search(Stub(), "Radom", limit=2), [])
        self.assertEqual(sizes, [2, 3, 4])

    def test_plain_400_is_not_retried(self):
        asked = []

        class Stub:
            offline = True

            def get_json(self, url, params=None):
                asked.append(1)
                raise pc.FetchError(url, "HTTP 400", status=400)

        with self.assertRaises(pc.FetchError) as got:
            self.mod.search(Stub(), "Radom", limit=2)
        self.assertEqual((len(asked), got.exception.status), (1, 400))

    def test_find_copy(self):
        c = self.mod.find_copy(offline_http(), "https://jbc.bj.uj.edu.pl/dlibra/doccontent?id=533121")
        self.assertEqual(c["identifier"], "jbc.bj.uj.edu.pl.NDIGCZAS027002_81063687")
        self.assertEqual(c["date"], "1935-11-30")
        self.assertTrue(c["text_url"].endswith("_djvu.txt"))
        self.assertIsNone(self.mod.find_copy(offline_http(), "https://polona.pl/item/123"))

    def test_fetch_text_window(self):
        class Stub:
            def get_text(self, url, **kw):
                assert url == "https://archive.org/download/abc/abc_x_djvu.txt"
                return "a" * 9000 + " Jan Kowalski z Siedlec " + "b" * 9000

        h = pc.Hit(portal="ia_texts", query='"Jan Kowalski"', title="t", url="u",
                   extra={"identifier": "abc", "basename": "abc_x"})
        text = self.mod.fetch_text(Stub(), h)
        self.assertIn("Jan Kowalski z Siedlec", text)
        self.assertLess(len(text), 3200)


if __name__ == "__main__":
    unittest.main()
