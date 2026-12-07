"""Offline tests for the Russian newspaper adapters (fixtures: tests/fixtures/<id>/; prlib, gwar, rusneb are manual)."""
import unittest

from harness import offline_http, portal
import portal_common as pc  # noqa: E402  (harness puts scripts/ on sys.path)


class RuPortalsTest(unittest.TestCase):
    def setUp(self):
        self.http = offline_http()
        self.nlr = portal("nlr")         # load_portals returns a fresh module object per call: patch the one we use
        self.nlr._bucket = lambda: 0     # the recorded guest-token URL carries t=0

    def test_meta(self):
        for pid, needs in [("nekrasovka", "api"), ("nlr", "api"), ("prlib", "manual"), ("gwar", "manual"),
                           ("rusneb", "manual")]:
            meta = portal(pid).PORTAL
            self.assertEqual(meta["id"], pid)
            self.assertEqual(meta["needs"], needs)
            self.assertIn("newspaper", meta["kinds"])
            self.assertIn("{q}", meta["manual_url"])
            self.assertIn("checked Dec 2026", meta["status"])
            self.assertTrue(hasattr(portal(pid), "compile_query"))

    # --- Elektronekrasovka -------------------------------------------------------------------------------------
    def test_nekrasovka_plain_search(self):
        hits = portal("nekrasovka").search(self.http, "Сѣдлецъ", years=(1900, 1917), limit=3)
        self.assertEqual(len(hits), 3)
        for h in hits:
            self.assertTrue(h.url.startswith("https://electro.nekrasovka.ru/books/"))
            self.assertTrue(h.extra["book_id"])
            self.assertEqual(h.holder, "Nekrasov Library, Moscow")
            self.assertIn(h.kind, {"newspaper-page", "issue", "photo", "other"})
        text = portal("nekrasovka").fetch_text(self.http, hits[0])    # fixture recorded for the first plain hit
        self.assertTrue(text)
        self.assertNotIn("<br", text)

    def test_nekrasovka_query_search(self):
        mod = portal("nekrasovka")
        q = pc.Query(all=["Седлец"], date_from="1900", date_to="1939", language="ru", sort="date_asc")
        hits = mod.search(self.http, "", limit=3, q=q)
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.date == "" or 1900 <= int(h.date[-4:]) <= 1939 for h in hits))

    def test_nekrasovka_compile(self):
        mod = portal("nekrasovka")
        q = pc.Query(all=["Седлец"], phrases=["губернские ведомости"], any=[["Седлецкая", "Седлецкий"]],
                     exclude=["Варшава"], date_from="1900", date_to="1939", language="pl", sort="date_desc")
        c = mod.compile_query(q)
        body = c["body"]
        self.assertEqual(body["order"], {"type": "book_year", "value": "desc"})
        self.assertIn({"type": "dates", "value": ["1900", "1939"]}, body["filter"])
        self.assertIn({"type": "languages", "value": ["pol"]}, body["filter"])
        self.assertIn("Седлец", c["query"].split())
        self.assertIn("ведомости", c["query"].split())
        self.assertNotIn("NOT", c["query"])
        self.assertIn("phrase", c["unsupported"])
        self.assertIn("not", c["unsupported"])
        self.assertNotIn("date_year", c["unsupported"])
        self.assertIn("dates=1900,1939", c["url"])

    def test_nekrasovka_no_filters_without_years(self):
        c = portal("nekrasovka").compile_query(pc.Query(all=["Седлец"]))
        self.assertEqual(c["body"]["filter"], [])
        self.assertEqual(c["body"]["order"]["type"], "book_create")

    # --- NLR Primo catalogue -----------------------------------------------------------------------------------
    def test_nlr_plain_search(self):
        hits = self.nlr.search(self.http, "Седлецкая губерния памятная книжка", years=(1900, 1914), limit=3)
        self.assertEqual(len(hits), 3)
        for h in hits:
            self.assertIn("primo.nlr.ru/primo-explore/fulldisplay?docid=", h.url)
            self.assertTrue(h.title)
            self.assertEqual(h.kind, "other")
            self.assertTrue(h.extra["record_id"])

    def test_nlr_query_search(self):
        q = pc.Query(any=[["Седлец", "Седлецкая"]], phrases=["памятная книжка"], titles=["губерния"],
                     date_from="1900", date_to="1914", language="ru", sort="date_asc")
        hits = self.nlr.search(self.http, "", limit=3, q=q)
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.signature for h in hits))

    def test_nlr_compile(self):
        mod = self.nlr
        q = pc.Query(all=["Седлец"], any=[["Люблин", "Люблинская"]], phrases=["памятная книжка"],
                     exclude=["Варшава"], titles=["календарь"], date_from="1900", date_to="1917", language="ru",
                     sort="date_desc")
        c = mod.compile_query(q)
        self.assertEqual(c["query"], 'Седлец AND "памятная книжка" AND (Люблин OR Люблинская) NOT Варшава')
        p = c["params"]
        self.assertEqual(p["q"], 'any,contains,' + c["query"] + ';title,contains,"календарь"')
        self.assertEqual(p["qInclude"], "facet_searchcreationdate,exact,[1900 TO 1917]|,|facet_lang,exact,rus")
        self.assertEqual(p["sort"], "date")
        self.assertEqual(c["unsupported"], [])
        self.assertEqual(mod.compile_query(pc.Query(all=["x"], sort="date_asc"))["params"]["sort"], "dateAsc")
        self.assertEqual(mod.compile_query(pc.Query(all=["x"]))["params"]["sort"], "rank")

    def test_nlr_compile_marks_post_filtered_features(self):
        c = self.nlr.compile_query(pc.Query(near=[(["Седлец", "губерния"], 5)]))
        self.assertIn("near", c["unsupported"])

    # --- manual portals: never scripted, always a hand-over link ------------------------------------------------
    def test_manual_portals_raise_wall_with_url(self):
        for pid, host, param in [("prlib", "www.prlib.ru", "key="), ("gwar", "gwar.mil.ru", "last_name="),
                                 ("rusneb", "rusneb.ru", "q=")]:
            mod = portal(pid)
            with self.assertRaises(pc.WallError) as cm:
                mod.search(self.http, "Седлец", years=(1900, 1917))
            self.assertIn(host, cm.exception.url)
            self.assertIn(param, cm.exception.url)
            self.assertIn("%D0%A1", cm.exception.url)        # query is percent-encoded
            with self.assertRaises(pc.WallError):
                mod.search(self.http, "", q=pc.Query(all=["Седлец"]))
            c = mod.compile_query(pc.Query(all=["Седлец"], phrases=["губернские ведомости"]))
            self.assertIn("Седлец", c["query"])
            self.assertEqual(list(c["params"].values())[0], c["query"])
            self.assertIn(host, c["url"])


if __name__ == "__main__":
    unittest.main()
