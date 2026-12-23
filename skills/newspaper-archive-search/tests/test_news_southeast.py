"""Offline tests for the south-east Europe newspaper adapters (responses recorded Dec 2026)."""
import unittest

from harness import offline_http, pc, portal


def query(**kw):
    return pc.Query(**kw)


class Stub:
    """An Http that answers every request with the same broken response."""

    def __init__(self, body):
        self.body = body

    def get_text(self, *a, **k):
        return self.body

    def get_json(self, *a, **k):
        return {}

    def post_json(self, *a, **k):
        return {"error": self.body}

    def note(self, msg):
        pass


class Search(unittest.TestCase):
    def check(self, hits, portal_id, date):
        self.assertTrue(hits)
        self.assertEqual(hits[0].portal, portal_id)
        self.assertEqual(hits[0].date, date)
        self.assertTrue(hits[0].title)
        self.assertTrue(hits[0].url.startswith("http"))

    def test_pretraziva(self):
        p, http = portal("pretraziva"), offline_http()
        hits = p.search(http, '"Petar Kovačević"', years=(1900, 1939), limit=3)
        self.check(hits, "pretraziva", "1901")
        self.assertEqual(hits[0].page, "117")
        self.assertIn("Ковачевић", hits[0].snippet)
        self.assertIn("Николић", p.fetch_text(http, hits[0]))
        self.assertEqual(p.search(http, "Kowalski", years=(1900, 1939), limit=3), [])

    def test_dlib_si(self):
        p, http = portal("dlib_si"), offline_http()
        hits = p.search(http, '"Janez Novak"', years=(1920, 1939), limit=3)
        self.check(hits, "dlib_si", "1923-02-06")
        self.assertTrue(hits[0].signature.startswith("URN:NBN:SI:"))
        self.assertTrue(hits[0].extra["txt"].endswith("/TEXT"))
        self.assertFalse(hasattr(p, "fetch_text"))
        self.assertEqual(p.search(http, "Qzxwvkjq", limit=3), [])

    def test_dikda(self):
        p, http = portal("dikda"), offline_http()
        hits = p.search(http, "Kowalski", years=(1900, 1939), limit=3)
        self.check(hits, "dikda", "1938-07-08")
        self.assertEqual(hits[0].page, "3")
        self.assertIn("Kowalski", p.fetch_text(http, hits[0]))
        self.assertEqual(p.search(http, "Qzxwvkjq", limit=3), [])

    def test_moldavica(self):
        p, http = portal("moldavica"), offline_http()
        hits = p.search(http, "Ion Popescu", years=(1900, 1939), limit=3)
        self.check(hits, "moldavica", "1938-04")
        self.assertEqual(p.search(http, "Qzxwvkjq", limit=3), [])

    def test_plovdiv(self):
        p, http = portal("plovdiv"), offline_http()
        hits = p.search(http, "Ковалски", years=(1900, 1939), limit=3)
        self.check(hits, "plovdiv", "1906-03")
        self.assertEqual(p.search(http, "Qzxwvkjq", limit=3), [])

    def test_unexpected_response_is_an_error(self):
        for pid in ("pretraziva", "dlib_si", "dikda", "moldavica", "plovdiv"):
            with self.subTest(pid), self.assertRaises(pc.FetchError):
                portal(pid).search(Stub("<html>Service unavailable</html>"), "Kowalski", limit=3)


class Compile(unittest.TestCase):
    def test_pretraziva(self):
        c = portal("pretraziva").compile_query
        r = c(query(all=["Petar"], exclude=["Jovan"], date_from="1914-03", date_to="1914-03"))
        self.assertEqual(r["query"], "Petar NOT Jovan")
        self.assertEqual((r["params"]["dateFrom"], r["params"]["dateTo"]), ("01.03.1914.", "31.03.1914."))
        self.assertEqual(c(query(any=[["Kowalski", "Kowalskiego"]]))["query"], "Kowalski OR Kowalskiego")
        self.assertIn("group", c(query(all=["Jan"], any=[["Nowak", "Nowaka"]]))["unsupported"])

    def test_dlib_si(self):
        c = portal("dlib_si").compile_query
        r = c(query(all=["Novak"], exclude=["Jan"], date_from="1920", date_to="1939"))
        self.assertEqual(r["query"], "fts=Novak@NOT@fts=Jan")
        self.assertEqual(len(r["urls"]), 2)
        self.assertIn("date%3D192%2A", r["urls"][0])
        self.assertNotIn("date_year", r["unsupported"])
        either = c(query(any=[["Novak", "Novaka"]], date_from="1920", date_to="1920"))
        self.assertEqual(either["query"], "fts=Novak@OR@fts=Novaka")
        self.assertIn("date_year", either["unsupported"])

    def test_dikda(self):
        r = portal("dikda").compile_query(query(any=[["Kováč", "Kováča"]], exclude=["Ján"], date_from="1925-09",
                                               date_to="1925-09", language="de"))
        self.assertEqual(r["query"], "(Kováč OR Kováča) AND NOT Ján")
        self.assertIn(("fq", "date.min:[1925-09-01T00:00:00Z TO 1925-09-30T23:59:59Z]"), r["params"])
        self.assertIn(("fq", "languages.facet:ger"), r["params"])
        self.assertEqual(r["unsupported"], [])

    def test_moldavica(self):
        r = portal("moldavica").compile_query(query(any=[["Popescu", "Popescului"]], date_from="1920"))
        self.assertEqual((r["params"]["t"], r["unsupported"]), ("1", ["date_year"]))
        self.assertIn("not", portal("moldavica").compile_query(query(all=["a"], exclude=["b"]))["unsupported"])

    def test_plovdiv(self):
        c = portal("plovdiv").compile_query
        self.assertEqual(c(query(any=[["Ковалски", "Ковальски"]]))["query"], "Ковалски | Ковальски")
        r = c(query(phrases=["Иван Иванов"], exclude=["Петров"], sort="date_desc"))
        self.assertEqual(r["query"], '"Иван Иванов" -Петров')
        self.assertEqual(r["body"]["sort"], {"issue.year": -1})


class Recorder:
    """An Http that records requests and notes and answers with a fixed body."""

    def __init__(self, body="", data=None):
        self.body, self.data, self.urls, self.notes, self.bodies = body, data, [], [], []

    def get_text(self, url, params=None, **kw):
        self.urls.append(url)
        return self.body

    def post_json(self, url, json_body=None, **kw):
        self.bodies.append(json_body)
        return self.data

    def note(self, msg):
        self.notes.append(msg)


EMPTY_DLIB = '<div>\u0160tevilo rezultatov iskanja: 0</div><div id="Body_ResultsDiv"></div>'


class Review(unittest.TestCase):
    def dlib(self, **kw):
        return portal("dlib_si").compile_query(query(**kw))

    def test_dlib_dates_one_request_per_decade(self):
        r = self.dlib(all=["Novak"], date_from="1950", date_to="1979")
        self.assertEqual([u.split("date%3D")[1][:3] for u in r["urls"]], ["195", "196", "197"])
        self.assertEqual(r["notes"], [])
        r = self.dlib(all=["Novak"], date_from="1930", date_to="1989")
        self.assertIn("1930-1939 NOT searched", r["notes"][0])
        self.assertIn("date_year", r["unsupported"])
        self.assertIn("whole decades", self.dlib(all=["Novak"], date_from="1925", date_to="1933")["notes"][0])
        r = self.dlib(all=["Novak"], date_from="1925", date_to="1927")      # short ranges: one request per year
        self.assertEqual([u.split("date%3D")[1][:4] for u in r["urls"]], ["1925", "1926", "1927"])
        self.assertEqual((r["notes"], r["unsupported"]), ([], []))
        for lo, hi in (("", "1910"), ("1900", "")):
            r = self.dlib(all=["Novak"], date_from=lo, date_to=hi)
            self.assertNotIn("date%3D", r["url"])
            self.assertIn("no date filter", r["notes"][0])
        http = Recorder(EMPTY_DLIB)
        portal("dlib_si").search(http, "Novak", years=(1930, 1989))
        self.assertEqual(len(http.urls), 5)
        self.assertEqual(len(http.notes), 1)

    def test_dlib_diacritics(self):
        self.assertEqual(self.dlib(all=["Wi\u015bniewski"])["query"], "fts=Wi\u015bniewski@OR@fts=Wisniewski")
        for kw in ({"all": ["Jan", "Wi\u015bniewski"]}, {"all": ["Wi\u015bniewski"], "date_from": "1920", "date_to": "1920"}):
            r = self.dlib(**kw)
            self.assertNotIn("@OR@", r["query"])
            self.assertIn("diacritics", r["notes"][0])

    def test_wildcard_stems(self):
        for pid in ("pretraziva", "moldavica"):
            with self.subTest(pid):
                c = portal(pid).compile_query
                r = c(query(all=["Jan", "Kowal*"]))
                self.assertEqual((r["query"], r["unsupported"]), ("Jan", ["wildcard"]))
                self.assertIn("left out", r["notes"][0])
                r = c(query(any=[["Kowal*", "Kowalski"]]))
                self.assertEqual(r["query"], "Kowalski")
                r = c(query(all=["Kowal*"]))
                self.assertEqual(r["query"], "Kowal")
                self.assertIn("literal stem", r["notes"][0])
                http = Recorder("No matches for query \u043d\u0438\u0448\u0442\u0430 \u043d\u0438\u0458\u0435 ni\u0161ta nije prona\u0111eno")
                portal(pid).search(http, "Kowal*")
                self.assertIn("literal stem", http.notes[0])

    def test_years_are_applied_before_the_limit(self):
        rec = ('class="col-xs-12 col-sm-12 col-md-12 col-lg-12 record"><p class="Naslov">'
               '<a href="/details/URN:NBN:SI:doc-{y}"><b>Jutro (03.05.{y}, 1)</b></a>')
        page = "\u0160tevilo rezultatov iskanja: 3" + "".join(rec.format(y=y) for y in (1921, 1927, 1934))
        hits = portal("dlib_si").search(Recorder(page), "", limit=1, q=query(all=["Novak"], date_from="1925",
                                                                             date_to="1933"))
        self.assertEqual([h.date for h in hits], ["1927-05-03"])
        row = ('alt="open this document"></a><a href="?d=HASH{y}">Ziar</a>'
               "<script>document.write('{y}-02')</script></tr>")
        page = "Word count 3 documents matched" + "".join(row.format(y=y) for y in (1921, 1927, 1934))
        hits = portal("moldavica").search(Recorder(page), "", limit=1, q=query(all=["Popescu"], date_from="1925",
                                                                               date_to="1930"))
        self.assertEqual([h.date for h in hits], ["1927-02"])

    def test_plovdiv_undated_issue_uses_the_years_in_its_title(self):
        data = {"count": 3, "data": [{"_id": str(i), "_title": t, "date": {"_v": ""}} for i, t in enumerate(
            ["Детски живот (1943-1944), кн. 4", "Друг (1909-1911), кн. 1", "Без година"])]}
        hits = portal("plovdiv").search(Recorder(data=data), "", q=query(all=["Иванов"], date_from="1900",
                                                                         date_to="1910"))
        self.assertEqual([(h.extra and h.url[-1], h.date) for h in hits], [("1", "1909"), ("2", "")])

    def test_plovdiv_quotes_and_limit(self):
        p = portal("plovdiv")
        http = Recorder(data={})
        with self.assertRaises(pc.FetchError):
            p.search(http, "x", q=query(raw='"\u0418\u0432\u0430\u043d'))
        self.assertEqual(http.bodies, [])
        p.search(http, "x", limit=7)
        p.search(http, "x", years=(1900, 1939), limit=7)
        self.assertEqual([b["limit"] for b in http.bodies], [7, 1000])


class Manual(unittest.TestCase):
    def test_wall_with_url(self):
        for pid, url in (("nsk_hr", "https://digitalna.nsk.hr/"),
                         ("bcucluj", "https://dspace.bcucluj.ro/simple-search?query=Ion+Popescu")):
            with self.subTest(pid), self.assertRaises(pc.WallError) as e:
                portal(pid).search(offline_http(), "Ion Popescu")
            self.assertEqual(e.exception.url, url)


if __name__ == "__main__":
    unittest.main()
