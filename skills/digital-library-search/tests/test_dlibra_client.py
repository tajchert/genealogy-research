"""Recorded answers (tests/fixtures/dlibra) for each generation, and made-up ones for the filter logic."""
import io
import json
import os
import struct
import unittest
from email.message import Message
from unittest import mock

from harness import FIXTURES, offline_http
import dlibra_client as d
import portal_common as pc

with open(os.path.join(FIXTURES, "dlibra_registry.json"), encoding="utf-8") as _f:
    LIB = {r["id"]: r for r in json.load(_f)["libraries"]}


def query(**kw):
    return pc.Query(**{"all": [], **kw})


class Fake(pc.Http):
    """An Http whose answers come from a function (kind, url, params or body)."""

    def __init__(self, answer):
        super().__init__(min_interval=0)
        self.answer, self.calls, self.forgotten = answer, [], []

    def _call(self, kind, url, arg):
        self.calls.append((kind, url, arg))
        return self.answer(kind, url, arg)

    def forget(self, url, params=None, body=None, method="GET"):
        self.forgotten.append((method, url, body if method == "POST" else dict(params or {})))

    def post_json(self, url, json_body=None, params=None, headers=None):
        return self._call("post", url, json_body)

    def get_text(self, url, params=None, headers=None):
        return self._call("text", url, dict(params or {}))

    def get_bytes(self, url, params=None, headers=None, max_bytes=0):
        return self._call("bytes", url, params), "application/octet-stream"


class QueryTest(unittest.TestCase):
    def test_compile_text(self):
        q = query(all=["Kowalski", "Jan Nowak"], any=[["Siedlce", "Lublin"]], exclude=["Radom"])
        self.assertEqual(d.compile_text(q), 'Kowalski AND "Jan Nowak" AND (Siedlce OR Lublin) NOT Radom')
        self.assertEqual(d.compile_text(query(near=[(["Jan", "Kowalski"], 5)])), '"Jan Kowalski"~5')
        self.assertEqual(d.compile_text(query(near=[(["Jan", "Kowal*"], 5)])), "(Jan AND Kowal*)")
        self.assertEqual(d.compile_text(query(all=["Kowalski", "Jan"], fuzzy=True)), "Kowalski~1 AND Jan")

    def test_types(self):
        for name, want in (("czasopismo", "periodical"), ("Książka", "book"), ("gazeta", "newspaper"),
                           ("mapa", "map"), ("pocztówka", "photo"), ("rękopis", "manuscript"), ("", "other"),
                           ("dokument życia społecznego", "archive"), ("artykuł", "article")):
            self.assertEqual(d.doc_type(name), want, name)
        self.assertEqual(d._want_types("newspaper"), {"newspaper", "periodical"})
        with self.assertRaises(ValueError):
            d._want_types("film")

    def test_dates(self):
        self.assertEqual(d._norm_date("1916.01.16"), "1916-01-16")
        ok = d._date_ok
        self.assertTrue(ok("1916", "", "1916-05-01", "1916-05-31"))         # only the year is known
        self.assertFalse(ok("1916-04-30", "", "1916-05-01", ""))
        self.assertTrue(ok("[1900-1910]", "", "1905-01-01", "1905-12-31"))
        self.assertTrue(ok("", "Głos, 1950.02.20 nr 51", "1950-01-01", "1950-12-31"))
        self.assertIsNone(ok("", "Bez daty", "1950-01-01", ""))
        self.assertFalse(ok("1916, 2012", "", "1950-01-01", "1960-12-31"))  # two years, not a range
        self.assertTrue(ok("1916; 2012", "", "1916-01-01", "1916-12-31"))

    def test_open_range(self):
        self.assertEqual(d._Spec("x", (None, 1914), None, True, 5, None).range(), "~19141231")
        self.assertEqual(d._Spec("x", (1900, None), None, True, 5, None).range(), "19000101~")

    def test_base_url(self):
        self.assertEqual(d.base_url({"url": "http://dlibra.bmino.pl/dlibra"}), "http://dlibra.bmino.pl")
        self.assertEqual(d.base_url({"url": "https://x.pl/dlibra/"}), "https://x.pl")
        self.assertEqual(d.base_url({"url": "https://dlibra.x.pl"}), "https://dlibra.x.pl")

    def test_edition_id(self):
        for s in (171316, "171316", "https://jbc.bj.uj.edu.pl/dlibra/publication/180418/edition/171316",
                  "http://x.pl/dlibra/docmetadata?id=171316", "oai:jbc.bj.uj.edu.pl:171316"):
            self.assertEqual(d._eid(s), "171316")
        self.assertEqual(d._eid("http://bc.mbpstalowawola.pl:81/dlibra/docmetadata?id=12345"), "12345")
        for s in ("abc", "http://bc.mbpstalowawola.pl:81/dlibra/"):
            with self.assertRaises(ValueError):
                d._eid(s)


class RecordedTest(unittest.TestCase):
    def setUp(self):
        self.http = offline_http()

    def test_v7_search_with_type(self):
        hits, total = d.search(self.http, LIB["pbc"], "Kowalski", types="newspaper", limit=3)
        self.assertEqual((len(hits), total), (3, 18821))
        self.assertTrue(all(h.extra["doc_type"] in ("newspaper", "periodical") for h in hits))
        self.assertTrue(all(h.url.startswith("https://pbc.gda.pl/dlibra/publication/") for h in hits))
        self.assertTrue(any("owalsk" in h.snippet for h in hits))

    def test_v6_search(self):
        hits, total = d.search(self.http, LIB["sacz"], "Kowalski", limit=3)
        self.assertEqual((len(hits), total), (3, 478))
        self.assertTrue(all(h.title and "/edition/" in h.url for h in hits))

    def test_v5_search(self):
        hits, total = d.search(self.http, LIB["bmino"], '"Jan Kowalski"', limit=3)
        self.assertEqual((len(hits), total), (3, 7))
        self.assertIn("Dziennik Kujawski", hits[0].title)
        self.assertRegex(hits[0].url, r"^http://dlibra\.bmino\.pl/dlibra/docmetadata\?id=\d+$")

    def test_items(self):
        x = d.item(self.http, LIB["jbc"], 171316)
        self.assertEqual((x["date"], x["publication_id"], x["type"]), ("1916-01-16", "180418", "czasopismo"))
        self.assertIn("Amtsblatt des Kreises Olkusz", x["group_title"])
        self.assertTrue(any(f["mime"] == "application/pdf" for f in x["files"]))
        x = d.item(self.http, LIB["sacz"], 1488)
        self.assertEqual((x["type"], x["publication_id"]), ("Książka", "1495"))
        self.assertTrue(x["files"][0]["url"].endswith(".pdf"))
        x = d.item(self.http, LIB["bmino"], 372211849)
        self.assertEqual(x["date"], "17.9.1902")

    def test_oai(self):
        rows = list(d.oai(self.http, LIB_PRZEMYSL, "ListRecords", max_records=20, from_="2012-01-01"))
        self.assertEqual(len(rows), 20)
        self.assertTrue(all(r["edition_id"].isdigit() and isinstance(r["identifier"], str) for r in rows))
        self.assertTrue(any(r.get("title") for r in rows))


LIB_PRZEMYSL = {"id": "przemysl", "name": "przemysl", "url": "http://pbc.przemysl.pl/dlibra", "platform": "dlibra5"}


def row7(n, title, date="", typ="czasopismo"):
    return {"Title": [title], "Date": [date] if date else None, "Type": [typ], "elementId": n, "publicationId": n}


def comp7(rows, total, ranges=("Date",), types=("czasopismo", "książka")):
    return {"searchResults": {"totalResultsCount": total, "failureMessage": None, "searchResults": rows},
            "searchFilter": {"facetItems": [{"fieldName": "Type", "values": [{"value": t} for t in types]}],
                             "rangeFacets": [{"fieldName": r} for r in ranges]}}


def sent(call):
    return [{p["name"]: p["value"] for p in v["params"]} for v in call[2]["variables"].values()]


class FilterTest(unittest.TestCase):
    def test_v7_undated_issue_is_kept(self):
        """The date filter of the library loses issues without a date field; the title's year brings them back."""
        base = comp7([row7(1, "Głos, 1950.02.20 nr 51"), row7(2, "Głos, 1960.02.20 nr 51"), row7(3, "B", "1950")], 9)
        http = Fake(lambda k, u, body: {"data": {"a0": base if "searchFilter" in body["query"]
                                                 else comp7([row7(3, "B", "1950")], 1)}})
        hits, total = d.search(http, LIB["pbc"], "Kowalski", years=(1950, 1950), limit=5)
        self.assertEqual([h.extra["elementId"] for h in hits], ["3", "1"])
        self.assertTrue(hits[1].extra["date_from_title"])
        self.assertEqual((total, hits[0].extra["total_all_years"]), (1, 9))
        self.assertEqual(sent(http.calls[1])[0]["qf1"], "Date_range:19500101~19501231")

    def test_v7_without_date_filter(self):
        rows = [row7(1, "A", "1950"), row7(2, "B", "1960"), row7(3, "C")]
        http = Fake(lambda k, u, body: {"data": {"a0": comp7(rows, 3, ranges=())}})
        hits, _ = d.search(http, LIB["pbc"], "Kowalski", years=(1950, 1950), limit=5)
        self.assertEqual([h.title for h in hits], ["A", "C"])
        self.assertEqual(hits[1].extra["not_checked"], ["date"])

    def test_v7_type_nobody_has(self):
        http = Fake(lambda k, u, body: {"data": {"a0": comp7([], 9)}})
        self.assertEqual(d.search(http, LIB["pbc"], "Kowalski", types="map"), ([], 0))
        self.assertEqual(len(http.calls), 1)

    def test_type_label_only_when_the_filter_was_sent(self):
        hits = [pc.Hit(portal="dlibra", query="", title="A", url="u", extra={"doc_type": "other", "type": ""})]
        spec = d._Spec("x", None, "book", True, 5, None)
        self.assertEqual(d._typed(hits, spec, ["Language:pol"])[0].extra["doc_type"], "other")
        self.assertEqual(d._typed(hits, spec, ["Type:książka"])[0].extra["doc_type"], "book")

    def test_error_answers_do_not_stay_in_the_cache(self):
        for answer in ({"errors": ["x"]}, {"data": {"a0": None}},
                       {"data": {"a0": {"searchResults": {"totalResultsCount": 0, "failureMessage": "down"}}}}):
            http = Fake(lambda k, u, body, answer=answer: answer)
            with self.assertRaises(pc.FetchError):
                d.search(http, LIB["pbc"], "Kowalski")
            self.assertEqual(http.forgotten[0], ("POST", http.calls[0][1], http.calls[0][2]))
        for call in (lambda h: d.search(h, LIB["sacz"], "Kowalski"), lambda h: d.item(h, LIB["sacz"], 5),
                     lambda h: d.search(h, LIB["bmino"], "Kowalski")):
            http = Fake(lambda k, u, p: "<html>Internal error</html>")
            with mock.patch.object(d, "_open", return_value=("", "JSESSIONID=1")), self.assertRaises(pc.FetchError):
                call(http)
            self.assertEqual(http.forgotten[0], ("GET", *http.calls[0][1:]))
        http = Fake(lambda k, u, body: {"data": {"a0": comp7([], 0)}})
        d.search(http, LIB["pbc"], "Kowalski")
        self.assertEqual(http.forgotten, [])

    def test_v5_title_id_is_not_a_negative(self):
        http = Fake(lambda k, u, p: "")
        with self.assertRaisesRegex(pc.FetchError, "title id"):
            d.search(http, LIB["bmino"], "", q=query(all=["Kowalski"], titles=["152129"]))
        self.assertEqual(http.calls, [])

    def test_v7_batch_and_refused_query(self):
        http = Fake(lambda k, u, body: {"data": {"a0": comp7([row7(1, "A")], 1), "a1": comp7([], 0)}})
        self.assertEqual([t for _h, t in d.search_many(http, LIB["pbc"], ["Kowalski", "Nowak"])], [1, 0])
        self.assertEqual(len(http.calls), 1)
        http = Fake(lambda k, u, body: {"data": {"a0": None}})
        with self.assertRaises(pc.FetchError):
            d.search(http, LIB["pbc"], "(((")

    def test_title_filter(self):
        q = query(all=["Kowalski"], titles=["Gazeta Lwowska", "Czas"])
        spec = d._Spec(None, None, None, True, 5, q)
        self.assertEqual(dict(d._params(spec, [], 5))["val2"], 'AND:Title:("Gazeta Lwowska" OR Czas)')
        self.assertEqual(d._params6(spec, [], 5)["cont"], "Kowalski")
        spec = d._Spec(None, None, None, True, 5, query(all=["Kowalski"], titles=["152129"]))
        self.assertEqual(dict(d._params(spec, ["Type:x"], 5))["qf1"], "root_id:152129")

    def test_verifying_browser_page_is_a_wall(self):
        http = Fake(lambda k, u, p: "<html><title>High Load - Verifying Browser</title></html>")
        with self.assertRaises(pc.WallError):
            d.search(http, LIB["sacz"], "Kowalski")

    def test_v5_session(self):
        http = Fake(lambda k, u, p: "<script>var total = 0;</script>SearchResult")
        with mock.patch.object(d, "_open", return_value=("", "JSESSIONID=1")) as o:
            self.assertEqual(d.search(http, LIB["bmino"], "Kowalski"), ([], 0))
        self.assertEqual(o.call_count, 2)               # a new session for the text and for the descriptions
        self.assertIn("skipSearch=true", o.call_args[0][1])
        self.assertEqual([c[2]["queryType"] for c in http.calls], ["-1", "-2"])
        with mock.patch.object(d, "_open", return_value=("", "")), self.assertRaises(pc.FetchError):
            d.search(http, LIB["bmino"], "Kowalski")


class TextTest(unittest.TestCase):
    def text(self, content, **kw):
        http = Fake(lambda k, u, p: b"%PDF-1.4")
        with mock.patch.object(d, "_open", return_value=("https://x/Content/5/a.pdf", "")), \
                mock.patch.object(d, "pdf_pages", return_value=content):
            return d.text(http, LIB["sacz"], 5, **kw)

    def test_pages(self):
        self.assertEqual([p["page"] for p in self.text(["a", "b", "", "d"])], [1, 2, 4])
        self.assertEqual([p["text"] for p in self.text(["a", "b", "c", "d"], pages="2-3")], ["b", "c"])
        self.assertEqual(self.text(["a"])[0]["url"], "https://x/Content/5/a.pdf")
        with self.assertRaises(ValueError):
            self.text(["a"], pages="x")

    def test_find(self):
        pages = ["Pan Jan Nowak", "x " * 300 + "Jana Kowalskiego z Radomia", "Kowalski", "J a n  K o w a l s k i"]
        self.assertEqual([p["page"] for p in self.text(pages, find="Kowalski")], [2, 3])
        self.assertEqual([p["page"] for p in self.text(pages, find="Kowalski AND Radom")], [2])
        self.assertEqual([p["page"] for p in self.text(pages, find='"Jan Nowak" OR Radom')], [1, 2])
        self.assertEqual([p["page"] for p in self.text(pages[3:], find="Kowalski")], [1])        # spaced-out OCR
        self.assertEqual(self.text(pages, find="Wiśniewski"), [])
        self.assertLess(len(self.text(pages, find="Radom")[0]["text"]), 460)

    def test_pictures_only(self):
        http = Fake(lambda k, u, p: b"\xff\xd8\xff")
        with mock.patch.object(d, "_open", return_value=("https://x/a.jpg", "")), self.assertRaises(d.ToolMissing):
            d.text(http, LIB["sacz"], 5)

    def test_web_page_instead_of_file(self):
        http = Fake(lambda k, u, p: b"<html>error")
        with self.assertRaises(pc.FetchError):
            d._download(http, "https://x/a.pdf")

    def test_page_files_in_number_order(self):
        files = [{"url": f"https://x/p_{n}.djvu"} for n in (1, 10, 2)]
        with mock.patch.object(d, "_item7", return_value={"files": files}):
            got = d._text_files(None, LIB["pbc"], "5", None)
        self.assertEqual([u[10:-5] for u in got[0]], ["p_1", "p_2", "p_10"])

    def test_djvutxt_failure_is_an_error(self):
        http = Fake(lambda k, u, p: b"AT&T" + u.encode())
        with mock.patch.object(d.shutil, "which", return_value="/x"), \
                mock.patch.object(d, "_djvu_text_only", return_value=None):
            with mock.patch.object(d, "_run", return_value=(1, "")):
                with self.assertRaisesRegex(pc.FetchError, "djvutxt could not read"):
                    d.djvu_pages(b"AT&T", "u")
                with self.assertRaises(pc.FetchError):
                    d._djvu_set(http, ["u1", "u2"], None)
            with mock.patch.object(d, "_run", side_effect=[(0, "a\f"), (1, "")]):
                self.assertEqual(d._djvu_set(http, ["u1", "u2"], None), {1: "a"})
        self.assertIn("could not be read: 2", http.take_notes(None)[0])

    def test_links_to_unknown_places_are_not_opened(self):
        own = "https://pbc.gda.pl"
        for u in ("https://pbc.gda.pl/a.pdf", "http://www.pbc.gda.pl:81/a", "https://jbc.bj.uj.edu.pl/a"):
            self.assertTrue(d._trusted(u, own), u)
        for u in ("file:///etc/passwd", "ftp://pbc.gda.pl/a", "https://evil.example/a", "http://127.0.0.1/", "//x", "",
                  "https://pbc.gda.pl@evil.example/"):
            self.assertFalse(d._trusted(u, own), u)

        def item(link):
            page = {"edition": {"id": "5"}, "externalContent": {"mainLink": link, "mimetype": "application/pdf"}}
            return d.item(Fake(lambda k, u, b: {"data": {"i": {"publicationPage": page}, "f": None}}), LIB["pbc"], 5)
        self.assertEqual(item("/x/a.pdf")["files"][0]["url"], "https://pbc.gda.pl/x/a.pdf")
        x = item("https://evil.example/a.pdf")
        self.assertEqual((x["files"], x["external_link"]), ([], "https://evil.example/a.pdf"))
        x = item("file:///etc/passwd")
        self.assertEqual((x["files"], "external_link" in x), ([], False))

    def test_open_uses_the_shared_opener(self):
        class Answer(io.BytesIO):
            headers = Message()
        http = Fake(None)
        http._robots_check = lambda url: None
        for final, ok in (("https://pbc.gda.pl/Content/5/a.pdf", True), ("https://evil.example/a.pdf", False)):
            answer = Answer(b"")
            answer.url = final
            with mock.patch.object(http._opener, "open", return_value=answer) as o:
                if ok:
                    self.assertEqual(d._open(http, "https://pbc.gda.pl/Content/5/", "HEAD")[0], final)
                else:
                    with self.assertRaisesRegex(pc.FetchError, "another site"):
                        d._open(http, "https://pbc.gda.pl/Content/5/", "HEAD")
            self.assertEqual(o.call_count, 1)
        with self.assertRaisesRegex(pc.FetchError, "only http"):
            d._open(http, "file:///etc/passwd")

    def test_djvu_text_only(self):
        def chunk(name, data):
            return name + struct.pack(">I", len(data)) + data + b"\0" * (len(data) & 1)
        body = b"DJVU" + chunk(b"INFO", b"i" * 10) + chunk(b"INCL", b"dict") + chunk(b"Sjbz", b"abc") \
            + chunk(b"TXTz", b"text!")
        page = b"AT&TFORM" + struct.pack(">I", len(body)) + body
        out = d._djvu_text_only(page)
        self.assertEqual(out[12:], b"DJVU" + chunk(b"INFO", b"i" * 10) + chunk(b"TXTz", b"text!"))
        self.assertEqual(struct.unpack(">I", out[8:12])[0], len(out) - 12)
        self.assertIsNone(d._djvu_text_only(b"%PDF"))


OAI = '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><%s>%s</%s></OAI-PMH>'


class OaiTest(unittest.TestCase):
    def answer(self, kind, url, params):
        n = 2 if "resumptionToken" in params else 1
        rec = f"<header><identifier>oai:x:{n}</identifier><datestamp>2020</datestamp></header>"
        return OAI % ("ListIdentifiers", rec + ("<resumptionToken>t</resumptionToken>" if n == 1 else
                                               "<resumptionToken/>"), "ListIdentifiers")

    def test_follows_token(self):
        http = Fake(self.answer)
        self.assertEqual([r["edition_id"] for r in d.oai(http, LIB["sacz"], "ListIdentifiers")], ["1", "2"])
        self.assertEqual(http.calls[1][2], {"verb": "ListIdentifiers", "resumptionToken": "t"})
        self.assertEqual(len(list(d.oai(Fake(self.answer), LIB["sacz"], "ListIdentifiers", max_records=1))), 1)

    def test_errors(self):
        def err(code):
            return Fake(lambda k, u, p: '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><error code="%s"/>'
                                        '</OAI-PMH>' % code)
        self.assertEqual(list(d.oai(err("noRecordsMatch"), LIB["sacz"], "ListRecords")), [])
        with self.assertRaisesRegex(pc.FetchError, "badArgument"):
            list(d.oai(err("badArgument"), LIB["sacz"], "ListRecords"))
        with self.assertRaises(pc.FetchError):
            list(d.oai(Fake(lambda k, u, p: "<html>"), LIB["sacz"], "Identify"))


class Declined5(unittest.TestCase):
    def test_names_close_together_get_the_genitive(self):
        self.assertEqual(d._declined5('"Jan Kowalski"~3 AND Radom'),
                         '("Jan Kowalski"~3 OR "Jana Kowalskiego"~3) AND Radom')
        for same in ('Kowalski', '"Jan Kowalski"', '"księga adresowa"~2'):
            self.assertEqual(d._declined5(same), same)


if __name__ == "__main__":
    unittest.main()
