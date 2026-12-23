"""Offline tests for the Latin America, Caribbean and South Africa newspaper adapters."""
import unittest

from harness import offline_http, pc, portal


class Eggsa(unittest.TestCase):
    def test_search_and_text(self):
        m, http = portal("eggsa_newspapers"), offline_http()
        hits = m.search(http, '"John Smith"', years=(1850, 1900), limit=3)
        self.assertTrue(hits and hits[0].title and hits[0].url.startswith("https://newspapers.eggsa.org/"))
        self.assertEqual(hits[0].date, "1856")
        self.assertTrue(hits[0].snippet)
        self.assertIn("Smith", m.fetch_text(http, hits[0]))

    def test_zero(self):
        self.assertEqual(portal("eggsa_newspapers").search(offline_http(), "qzxvbnk", limit=3), [])

    def test_compile(self):
        c = portal("eggsa_newspapers").compile_query(
            pc.Query(any=[["Kowalski", "Kowalska"]], exclude=["Nowak"], date_from="1900"))
        self.assertIn("Kowalski OR Kowalska", c["query"])
        self.assertIn("NOT Nowak", c["query"])
        self.assertIn("date_year", c["unsupported"])


class Hndm(unittest.TestCase):
    def test_search(self):
        hits = portal("hndm").search(offline_http(), "Kowalski", years=(1900, 1910), limit=3)
        self.assertEqual([h.date for h in hits], ["1901-01-05", "1906-08-29", "1906-10-15"])
        self.assertEqual(hits[2].page, "14")
        self.assertIn("/pagina/visualizar/", hits[0].url)
        self.assertEqual(hits[0].snippet, "")

    def test_zero(self):
        self.assertEqual(portal("hndm").search(offline_http(), "qzxvbnkw", limit=3), [])

    def test_compile(self):
        c = portal("hndm").compile_query(
            pc.Query(all=["Kowalski"], exclude=["Juan"], date_from="1900", date_to="1910", fuzzy=True))
        params = dict(c["params"])
        self.assertIn("Juan", params.values())
        self.assertIn("fuzzy", c["unsupported"])
        self.assertEqual(params.get("danio"), "1900")
        self.assertEqual(params.get("hanio"), "1910")

    def test_unexpected_page(self):
        with self.assertRaises(pc.FetchError):
            portal("hndm").parse("<html>error</html>", "u")


class Dloc(unittest.TestCase):
    def test_search(self):
        hits = portal("dloc").search(offline_http(), "Kowalski", years=(1900, 1939), limit=3)
        self.assertEqual(hits[0].date, "1931-03-26")
        self.assertEqual(hits[0].url, "https://dloc.com/AA00083639/05731")
        self.assertIn("Kowalski", hits[0].snippet)

    def test_zero(self):
        self.assertEqual(portal("dloc").search(offline_http(), "qzxvbnkw", limit=3), [])

    def test_compile(self):
        m = portal("dloc")
        c = m.compile_query(pc.Query(any=[["Jan Kowalski", "Kowalski Jan"]], exclude=["Nowak"],
                                     date_from="1913-04", date_to="1913"))
        self.assertEqual(c["phrases"], ["Jan Kowalski", "Kowalski Jan"])
        self.assertEqual(c["params"]["datelo"], "1913-04-01")
        self.assertEqual(c["params"]["datehi"], "1913-12-31")
        self.assertEqual(c["unsupported"], ["boolean", "not"])
        self.assertIn("group", m.compile_query(pc.Query(all=["Kowalski", "Havana"]))["unsupported"])

    def test_bad_answer_raises(self):
        class Bad:
            def get_json(self, url, params=None):
                return {"error": "unknown search field"}
        with self.assertRaises(pc.FetchError):
            portal("dloc").search(Bad(), "Kowalski")


class Brazil(unittest.TestCase):
    def test_wall_url_follows_decade(self):
        with self.assertRaises(pc.WallError) as cm:
            portal("br_hemeroteca").search(offline_http(), "Kowalski", years=(1925, 1930))
        self.assertIn("bib=089842_03&pesq=Kowalski", cm.exception.url)


class ReviewFixes(unittest.TestCase):
    def test_dloc_sends_one_term(self):
        c = portal("dloc").compile_query(pc.Query(all=["Kowalski", "Havana"], place="Cuba"))
        self.assertEqual(c["phrases"], ["Kowalski"])
        self.assertEqual(c["dropped"], ["Havana", "Cuba"])
        self.assertIn("group", c["unsupported"])
        self.assertNotIn("place", c["unsupported"])
        self.assertNotIn("boolean", portal("dloc").PORTAL["capabilities"])
        self.assertEqual(portal("dloc").compile_query(pc.Query(near=[(["Jan", "Kowalski"], 3)]))["phrases"],
                         ["Kowalski"])
        self.assertEqual(portal("dloc").compile_query(pc.Query(all=["Kowal*", "Havana"]))["phrases"], ["Havana"])

    def test_hndm_phrase_group_and_row_limit(self):
        m = portal("hndm")
        c = m.compile_query(pc.Query(any=[["New York", "Chicago"]]))
        self.assertIn("New York", [v for _, v in c["params"]])
        self.assertNotIn("York", [v for _, v in c["params"]])
        self.assertIn("boolean", c["unsupported"])
        c = m.compile_query(pc.Query(all=["a1"], phrases=["b c", "d e"], exclude=["x"], any=[["g1", "g2"]]))
        self.assertNotIn("d e", c["query"])
        self.assertNotIn("g1", c["query"])
        self.assertTrue({"phrase", "group"} <= set(c["unsupported"]))

    def test_eggsa_raw_and_recent(self):
        m = portal("eggsa_newspapers")
        must = m.compile_query(pc.Query(raw="Smith OR Jones"))["body"]["query"]["bool"]["must"]
        self.assertEqual(must[-1]["query_string"]["query"], "Smith OR Jones")

        class Fake:
            notes = []

            def post_json(self, url, body):
                def row(i, title, text):
                    return {"_id": i, "_source": {"title": title, "path": i},
                            "highlight": {"description": [text]}}
                return {"hits": {"total": {"value": 4}, "hits": [
                    row("a", "Paper 1990", "John Smith married"), row("b", "Paper 1990", "John Smith died"),
                    row("c", "Paper 1860", "John Smith married"), row("d", "Extracts", "John Smith")]}}

            def note(self, msg):
                self.notes.append(msg)
        http = Fake()
        hits = m.search(http, "Smith")
        self.assertEqual([h.extra["id"] for h in hits], ["b", "c", "d"])
        self.assertTrue(hits[2].extra["recent_unknown"])
        self.assertIn("1 extract", http.notes[0])

    def test_brazil_letters_and_long_range(self):
        m = portal("br_hemeroteca")
        c = m.compile_query(pc.Query(all=["Kościuszko"], date_from="1900", date_to="1939"))
        self.assertIn("pesq=Kosciuszko&", c["url"])
        self.assertIn("date_year", c["unsupported"])
        self.assertEqual(m.compile_query(pc.Query(all=["X"], date_from="1921", date_to="1925"))["unsupported"], [])


if __name__ == "__main__":
    unittest.main()
