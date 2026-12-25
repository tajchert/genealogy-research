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


class OrGroupTest(unittest.TestCase):
    """An OR group next to other words: one request per alternative, never a query without the names."""

    def setUp(self):
        self.mod = portal("polona")
        self.asked, self.notes, self.fail_on = [], [], ""

    def note(self, msg):
        self.notes.append(msg)

    def post_json(self, url, body=None, params=None, headers=None):
        self.asked.append((params["query"], body["searchOperator"]))
        if self.fail_on and self.fail_on in params["query"]:
            raise pc.FetchError(url, "timeout", slow=True)
        ids = ["both", params["query"].split()[0]]
        return {"totalElements": 2, "hits": [{"objectId": i, "contentId": "c", "pageNumber": 0} for i in ids]}

    def search(self, **q):
        return self.mod.search(self, "ignored", limit=10, mode="newspaper", q=pc.Query(**q))

    def test_one_request_per_alternative_merged_by_link(self):
        hits = self.search(any=[["Kowalski", "Zieliński"], ["Radom", "Kielce"]])
        self.assertEqual(self.asked, [(f"{n} {p}", "AND") for n in ("Kowalski", "Zieliński") for p in ("Radom", "Kielce")])
        self.assertEqual([h.extra["objectId"] for h in hits], ["both", "Kowalski", "Zieliński"])
        c = self.mod.compile_query(pc.Query(any=[["Kowalski", "Zieliński"]], all=["Radom"]))
        self.assertEqual((c["query"], c["unsupported"]), ("Kowalski Radom | Zieliński Radom", []))

    def test_phrases_in_a_group(self):
        self.search(any=[["Jan Kowalski", "Kowalski Jan"]], all=["Radom"])
        self.assertEqual([q for q, _ in self.asked], ['"Jan Kowalski" Radom', '"Kowalski Jan" Radom'])
        self.asked.clear()
        self.search(any=[["Jan Kowalski", "Jan Nowak"]])           # alone: the engine's OR takes single words only
        self.assertEqual(self.asked, [('"Jan Kowalski"', "AND"), ('"Jan Nowak"', "AND")])

    def test_forms_with_a_shared_stem_stay_one_request(self):
        c = self.mod.compile_query(pc.Query(phrases=["księga adresowa"], any=[["Radom", "Radomia"]], all=["Kowalski"]))
        self.assertEqual((c["query"], c["unsupported"]), ('"księga adresowa" Kowalski Radom*', ["group"]))
        self.assertNotIn("requests", c)

    def test_too_many_alternatives_are_refused_not_shortened(self):
        q = pc.Query(any=[["Kowalski", "Nowak", "Zieliński"], ["Radom", "Kielce", "Lublin"]])
        c = self.mod.compile_query(q)
        self.assertIn("one query per name form", c["refused"])
        self.assertIn("not sent", c["query"])
        with self.assertRaisesRegex(pc.FetchError, "one query per name form"):
            self.mod.search(self, "x", mode="newspaper", q=q)
        self.assertEqual(self.asked, [])

    def test_a_failed_alternative_keeps_the_others_and_is_named(self):
        self.fail_on = "Zieliński"
        self.assertEqual(len(self.search(any=[["Kowalski", "Zieliński"]], all=["Radom"])), 2)
        self.assertIn("Zieliński Radom", self.notes[0])
        self.fail_on = "Radom"
        with self.assertRaises(pc.FetchError):
            self.search(any=[["Kowalski", "Zieliński"]], all=["Radom"])


if __name__ == "__main__":
    unittest.main()
