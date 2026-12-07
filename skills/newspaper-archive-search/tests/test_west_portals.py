"""Offline tests for the Western / diaspora newspaper adapters.

delpher, ddb_zeitungsportal, europeana_news, internet_archive, belgicapress replay real recorded responses
(tests/fixtures/<id>/). chronam, gallica and trove were walled or key-gated when written, so they are tested
against hand-written responses in the documented format (FakeHttp) - they prove the parsing, not the live site.
"""
import json
import unittest

import portal_common as pc
from harness import offline_http, portal


class FakeHttp:
    def __init__(self, json_data=None, text=None):
        self.json_data, self.text, self.calls = json_data, text, []

    def get_json(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        return self.json_data

    def get_text(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        return self.text


class DelpherTest(unittest.TestCase):
    def test_manual_only_robots_closed(self):
        mod = portal("delpher")
        self.assertEqual(mod.PORTAL["needs"], "manual")
        self.assertEqual(pc.skip_reason(mod), "manual only")
        self.assertIn("robots.txt", mod.PORTAL["status"])
        for kw in ({}, {"q": pc.Query(phrases=["Jan Kowalski"], date_from="1925")}):
            with self.assertRaises(pc.WallError) as cm:         # no fixture needed: no network is attempted
                mod.search(offline_http(), '"Jan Kowalski"', **kw)
            self.assertTrue(cm.exception.url.startswith("https://www.delpher.nl/nl/kranten/results?query="))
            self.assertIn("Kowalski", cm.exception.url)

    def test_explain_still_compiles(self):
        c = portal("delpher").compile_query(pc.Query(phrases=["Jan Kowalski"], date_from="1925"))
        self.assertIn("dc.date>=1925", c["params"]["query"])
        self.assertTrue(c["url"].startswith("https://www.delpher.nl/"))

    def test_cql_year_syntax(self):
        cql = portal("delpher")._cql('"Jan Kowalski"', (1900, 1939), "Siedlce")
        self.assertIn("dc.date>=1900 AND dc.date<=1939", cql)
        self.assertIn("Siedlce", cql)


class DdbTest(unittest.TestCase):
    def test_search_and_text(self):
        mod, http = portal("ddb_zeitungsportal"), offline_http()
        hits = mod.search(http, '"Jan Kowalski"', years=(1900, 1939), limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual((h.kind, h.date, h.page), ("newspaper-page", "1928-09-26", "4"))
        self.assertIn("**Jan Kowalski**", h.snippet)
        self.assertIn("?issuepage=4", h.url)
        self.assertIn("Kowalski", mod.fetch_text(http, h))

    def test_letter_spaced_ocr_is_normalised(self):
        mod = portal("ddb_zeitungsportal")
        raw = "ist n < space > d e r < space > B r i e f < space > i n s < space > A u s l a n d < space > g e l a n g t ."
        self.assertEqual(mod.normalise_ocr(raw), "ist n der Brief ins Ausland gelangt.")
        plain = "Bergmann Wilhelm Wrobel mit Fran ka Wietho , a b"
        self.assertEqual(mod.normalise_ocr(plain), plain)                       # ordinary text untouched

    def test_key_is_optional(self):
        self.assertEqual(portal("ddb_zeitungsportal").PORTAL["needs"], "api")
        self.assertIsNone(pc.skip_reason(portal("ddb_zeitungsportal")))


class EuropeanaNewsTest(unittest.TestCase):
    def test_search_and_contexts(self):
        mod, http = portal("europeana_news"), offline_http()
        hits = mod.search(http, '"Jan Kowalski"', limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "issue")
        self.assertRegex(h.date, r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn("**", h.snippet)
        self.assertTrue(any("**Jan Kowalski**" in x.snippet for x in hits))
        self.assertIn("**", mod.fetch_text(http, h))


class InternetArchiveTest(unittest.TestCase):
    def test_search(self):
        mod = portal("internet_archive")
        hits = mod.search(offline_http(), '"Jan Kowalski"', limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "newspaper-page")
        self.assertIn("**", h.snippet)
        self.assertIn("archive.org/details/", h.url)
        self.assertTrue(h.extra["identifier"] and h.extra["basename"])

    def test_fetch_text_windows(self):
        mod = portal("internet_archive")
        big = "x " * 5000 + "Jan Kowalski wrócił do Windsor." + " y" * 5000
        h = pc.Hit(portal="internet_archive", query='"Jan Kowalski"', title="t", url="u",
                   snippet="a **Jan Kowalski** b", extra={"identifier": "Vol1", "basename": "Vol 1"})
        http = FakeHttp(text=big)
        out = mod.fetch_text(http, h)
        self.assertIn("Jan Kowalski wrócił", out)
        self.assertLess(len(out), 4000)
        self.assertTrue(http.calls[0][0].endswith("/Vol1/Vol%201_djvu.txt"))


class BelgicapressTest(unittest.TestCase):
    def test_per_title_counts(self):
        hits = portal("belgicapress").search(offline_http(), "Kowalski", years=(1900, 1939), limit=3)
        self.assertEqual(len(hits), 3)
        self.assertEqual(hits[0].extra["hits"], 92)
        self.assertGreaterEqual(hits[0].extra["hits"], hits[1].extra["hits"])
        self.assertIn("92 pages match", hits[0].snippet)
        self.assertTrue(hits[0].extra["search_url"].startswith("https://www.belgicapress.be/pressshow.php"))


class ChronamTest(unittest.TestCase):
    DATA = {"pagination": {"total": 17}, "results": [{
        "title": "The Chicago Tribune. [volume] (Chicago, Ill.) 1890-1963", "date": "1910-01-02",
        "url": "https://www.loc.gov/resource/sn84031492/1910-01-02/ed-1/?sp=3&q=Kowalski",
        "description": ["... <em>Jan Kowalski</em> was arrested ..."],
        "image_url": ["https://tile.loc.gov/x/0003.gif"]}]}

    def test_parse_and_fetch_text(self):
        mod = portal("chronam")
        http = FakeHttp(json_data=self.DATA, text="OCR Jan Kowalski")
        hits = mod.search(http, '"Jan Kowalski"', years=(1900, 1920), limit=5)
        self.assertEqual(http.calls[0][1]["dates"], "1900/1920")
        h = hits[0]
        self.assertEqual((h.signature, h.date, h.page), ("sn84031492", "1910-01-02", "3"))
        self.assertIn("**Jan Kowalski**", h.snippet)
        self.assertEqual(mod.fetch_text(http, h), "OCR Jan Kowalski")
        self.assertIn("/lccn/sn84031492/1910-01-02/ed-1/seq-3/ocr.txt", http.calls[-1][0])

    def test_wall_page_is_wallerror(self):
        wall = '<html><title>Just a moment...</title><script>window._cf_chl_opt={}</script></html>'
        with self.assertRaises(pc.WallError):
            portal("chronam").fetch_text(FakeHttp(text=wall), pc.Hit(
                portal="chronam", query="q", title="t", url="u",
                extra={"lccn": "sn1", "date": "1910-01-02", "seq": "1"}))


class GallicaTest(unittest.TestCase):
    XML = """<?xml version="1.0"?><srw:searchRetrieveResponse xmlns:srw="http://www.loc.gov/zing/srw/">
    <srw:numberOfRecords>1</srw:numberOfRecords><srw:records><srw:record><srw:recordData>
    <oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/" xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Le Petit Parisien (1910-01-02)</dc:title><dc:date>1910-01-02</dc:date>
    <dc:identifier>https://gallica.bnf.fr/ark:/12148/bpt6k5600000/date19100102</dc:identifier>
    <dc:publisher>Paris</dc:publisher></oai_dc:dc></srw:recordData></srw:record></srw:records></srw:searchRetrieveResponse>"""

    def test_parse(self):
        mod = portal("gallica")
        http = FakeHttp(text=self.XML)
        hits = mod.search(http, '"Jan Kowalski"', years=(1900, 1920), limit=5)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].url, "https://gallica.bnf.fr/ark:/12148/bpt6k5600000")
        self.assertEqual(hits[0].kind, "issue")
        self.assertIn('gallica all "Jan Kowalski"', http.calls[0][1]["query"])

    def test_wall(self):
        wall = '<html><title>Attention Required! | Cloudflare</title><div id="cf-error-details"></div></html>'
        with self.assertRaises(pc.WallError):
            portal("gallica").search(FakeHttp(text=wall), "Kowalski")


class TroveTest(unittest.TestCase):
    DATA = {"category": [{"code": "newspaper", "records": {"total": 5, "article": [{
        "id": "12345", "heading": "POLISH VISITOR", "title": {"id": "35", "title": "Sydney Morning Herald (NSW)"},
        "date": "1925-03-02", "page": "9", "snippet": "Mr <b>Jan Kowalski</b> arrived",
        "troveUrl": "https://nla.gov.au/nla.news-article12345"}]}}]}

    def test_parse_and_text(self):
        mod = portal("trove")
        http = FakeHttp(json_data=self.DATA)
        hits = mod.search(http, '"Jan Kowalski"', years=(1900, 1950), limit=5)
        self.assertIn("date:[1900 TO 1950]", http.calls[0][1]["q"])
        self.assertIn("X-API-KEY", http.calls[0][2])
        h = hits[0]
        self.assertEqual((h.date, h.page, h.extra["article_id"]), ("1925-03-02", "9", "12345"))
        self.assertIn("**Jan Kowalski**", h.snippet)
        http.json_data = {"articleText": "<p>Mr Jan Kowalski arrived</p>"}
        self.assertEqual(mod.fetch_text(http, h), "Mr Jan Kowalski arrived")

    def test_skipped_without_key(self):
        import os
        old = os.environ.pop("TROVE_API_KEY", None)
        try:
            self.assertIn("TROVE_API_KEY", pc.skip_reason(portal("trove")))
        finally:
            if old is not None:
                os.environ["TROVE_API_KEY"] = old


class PapersPastTest(unittest.TestCase):
    def test_manual_only(self):
        mod = portal("paperspast")
        self.assertEqual(pc.skip_reason(mod), "manual only")
        with self.assertRaises(pc.WallError) as cm:
            mod.search(None, "Kowalski")
        self.assertIn("paperspast.natlib.govt.nz", cm.exception.url)


class AllWestPortalsTest(unittest.TestCase):
    def test_metadata(self):
        for pid in ("chronam", "europeana_news", "ddb_zeitungsportal", "gallica", "delpher", "trove",
                    "paperspast", "belgicapress", "internet_archive"):
            mod = portal(pid)
            self.assertEqual(mod.PORTAL["id"], pid)
            self.assertIn("newspaper", mod.PORTAL["kinds"])
            self.assertIn("checked Dec 2026", mod.PORTAL["status"])
            self.assertTrue(mod.PORTAL["manual_url"])


if __name__ == "__main__":
    unittest.main()
