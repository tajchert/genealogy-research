"""Offline tests for the US and Canada newspaper adapters (fixtures are trimmed real responses, Dec 2026)."""
import unittest
import urllib.parse

from harness import offline_http, portal
import portal_common as pc

ZERO = "Zzqxvkwj"


class FakeHttp:
    """Answers every request with the same value: stands for an error page or a changed format."""
    offline = True

    def __init__(self, answer):
        self.answer = answer

    def get_json(self, *a, **k):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def get_text(self, *a, **k):
        return self.answer

    def note(self, msg):
        pass


def run(pid, q, http=None, limit=3):
    return portal(pid).search(http or offline_http(), "", limit=limit, q=q)


class Recorder(FakeHttp):
    def __init__(self, answer):
        super().__init__(answer)
        self.notes, self.sent = [], []

    def get_json(self, url, params=None, **k):
        self.sent.append((url, params))
        return self.answer(url, params) if callable(self.answer) else self.answer

    def note(self, msg):
        self.notes.append(msg)


def udn_api(days):
    """A fake UDN index: sorted by date, honouring start, limit (max 100) and the sort direction."""
    def answer(url, params):
        args = dict(urllib.parse.parse_qsl(url.split("?", 1)[1]))
        ordered = sorted(days, reverse=args.get("sort") == "date|desc")
        start, limit = int(args.get("start", 0)), min(int(args["limit"]), 100)
        docs = [{"id": i, "date": f"{d}T00:00:00Z", "ocr": "Kowalski", "type": "page"}
                for i, d in enumerate(ordered[start:start + limit], start)]
        return {"numFound": len(days), "docs": docs}
    return Recorder(answer)


DAYS = ([f"1900-01-{1 + i % 28:02d}" for i in range(250)] + [f"1925-{1 + i % 12:02d}-10" for i in range(130)]
        + [f"1950-01-{1 + i % 28:02d}" for i in range(300)])


class UdnPaging(unittest.TestCase):
    Q = dict(all=["Kowalski"], date_from="1925", date_to="1925")

    def test_large_limits_keep_every_page(self):                     # finding 1
        for limit, want in ((60, 60), (100, 100), (200, 130)):
            for sort in ("relevance", "date_desc"):
                hits = run("udn", pc.Query(sort=sort, **self.Q), udn_api(DAYS), limit)
                self.assertEqual(len(hits), want, (limit, sort))
                self.assertEqual(len({h.url for h in hits}), want)

    def test_page_straddling_the_range_start(self):                  # finding 2
        days = ["1900-01-01"] * 3 + ["1925-02-01"] * 9 + ["1950-01-01"] * 40
        http = udn_api(days)
        hits = run("udn", pc.Query(**self.Q), http, 5)
        self.assertEqual(len(hits), 5)
        self.assertEqual(http.notes, [])
        self.assertEqual(hits[0].extra["total_all_years"], len(days))
        self.assertNotIn("total", hits[0].extra)


class ReviewFixes(unittest.TestCase):
    def test_oni_polish_letters(self):                               # finding 3
        m = portal("open_oni")
        p = m.compile_query(pc.Query(all=["Łukasiewicz"]))["params"]
        self.assertEqual(p["ortext"], "Łukasiewicz lukasiewicz")
        p = m.compile_query(pc.Query(all=["Łódź"], any=[["Wróbel", "Wróbla"]]))["params"]
        self.assertEqual(p["ortext"], "Wróbel Wróbla wrobel wrobla")
        self.assertEqual(p["alt"], {"andtext": "lodz"})
        http = Recorder({"totalItems": 0, "items": []})
        run("open_oni", pc.Query(phrases=["Jan Wróbel"], region="us-ne"), http)
        self.assertEqual([s[1]["phrasetext"] for s in http.sent], ["Jan Wróbel", "jan wrobel"])

    def test_canadiana_polish_letters(self):                         # finding 3
        p = portal("canadiana").compile_query(pc.Query(all=["Łukasiewicz"], exclude=["Wróbel"]))["params"]
        self.assertEqual(p, {"q0.0": "Łukasiewicz", "q0.1": "lukasiewicz", "q1.0": "-Wróbel", "q2.0": "-wrobel"})

    def test_oni_wildcards(self):                                    # finding 4
        m = portal("open_oni")
        c = m.compile_query(pc.Query(all=["Omaha", "Kowalsk*"]))
        self.assertEqual(c["params"], {"andtext": "Omaha"})
        self.assertIn("wildcard", c["unsupported"])
        c = m.compile_query(pc.Query(near=[(["Jan", "Kowalsk?"], 3)]))
        self.assertEqual(c["params"], {"andtext": "Jan"})
        self.assertIn("wildcard", c["unsupported"])
        for q in (pc.Query(all=["Kowalsk*"]), pc.Query(exclude=["Nowak"])):
            with self.assertRaises(pc.FetchError):
                run("open_oni", q, Recorder({}))

    def test_plain_string_exclusions(self):                          # finding 5
        http = udn_api(["1925-01-01"])
        portal("udn").search(http, "Kowalski -Nowak")
        self.assertIn(urllib.parse.quote("Kowalski%20AND%20NOT%20Nowak", safe=""), http.sent[0][0])
        m = portal("udn")
        self.assertEqual(m._from_string("Jan OR John -Nowak"), "Jan OR John AND NOT Nowak")
        for pid, empty in (("open_oni", {"totalItems": 0, "items": []}),
                           ("contentdm_news", {"totalResults": 0, "items": []})):
            http = Recorder(empty)
            portal(pid).search(http, "Kowalski -Nowak")
            self.assertIn("-Nowak", " ".join(http.notes), pid)
            self.assertNotIn("Nowak", str(http.sent), pid)

    def test_udn_fuzzy_and_exclude_only(self):                       # finding 6
        m = portal("udn")
        c = m.compile_query(pc.Query(any=[["Kowalski", "Kowalska"]], fuzzy=True))
        self.assertEqual((c["query"], c["unsupported"]), ("(Kowalski~1 OR Kowalska~1)", []))
        self.assertIn("fuzzy", m.compile_query(pc.Query(phrases=["Jan Kowalski"], fuzzy=True))["unsupported"])
        self.assertEqual(m.compile_query(pc.Query(exclude=["Nowak"]))["query"], "")
        with self.assertRaises(pc.FetchError):
            run("udn", pc.Query(exclude=["Nowak"]), Recorder({}))
        with self.assertRaises(pc.FetchError):
            m.search(Recorder({}), "-Nowak")

    def test_contentdm_multiword_group(self):                        # finding 7
        c = portal("contentdm_news").compile_query(pc.Query(any=[["Jan Kowalski", "Jana Kowalskiego"]]))
        self.assertEqual(c["params"]["terms"], [("Jan Kowalski", "exact")])
        self.assertIn("group", c["unsupported"])

    def test_contentdm_fetch_text_row_and_mode(self):                # finding 8
        m = portal("contentdm_news")
        hit = pc.Hit(portal="contentdm_news", query="", title="t", url="https://ohiomemory.org/digital/x",
                     extra={"collection": "c", "item": "1", "term": "Jan Kowalski", "mode": "exact"})
        http = Recorder({"records": []})
        with self.assertRaises(pc.FetchError):
            m.fetch_text(http, hit)
        self.assertIn("CISOSEARCHALL^Jan%20Kowalski^exact^and", http.sent[0][0])

    def test_canadiana_boxes(self):                                  # finding 9
        m = portal("canadiana")
        self.assertEqual(m.compile_query(pc.Query(raw="Jan Kowalski"))["params"], {"q0.0": "Jan", "q1.0": "Kowalski"})
        self.assertEqual(m._from_string('(Kowalski OR Nowak) AND "Jan Maria" NOT Smith', None, None),
                         {"q0.0": "Kowalski", "q0.1": "Nowak", "q1.0": '"Jan Maria"', "q2.0": "-Smith"})

    def test_small_items(self):                                      # finding 12
        unt = portal("unt_newspapers")
        self.assertIn("gateway.okhistory.org/explore/collections/ODNP",
                      unt.compile_query(pc.Query(all=["Kowalski"], region="us-ok"))["url"])
        oh = portal("contentdm_news").compile_query(pc.Query(all=["Kowalski"], region="us-oh"))
        self.assertEqual(oh["unsupported"], [])
        oni = portal("open_oni")
        raw = oni.compile_query(pc.Query(raw="Kowalski", any=[["a", "b"]], near=[(["c", "d"], 3)]))["params"]
        self.assertEqual(raw, {"andtext": "Kowalski"})
        item = {"id": "/lccn/sn1/1925-01-01/ed-1/seq-1/", "date": "19250101", "title": "t", "ocr_pol": "Kowalski"}
        http = Recorder({"totalItems": 1, "items": [item]})
        hits = oni.search(http, "Kowalski", limit=1)
        self.assertEqual(oni.fetch_text(http, hits[0]), "Kowalski")
        self.assertIn('%22Jan%20Kowalski%22', portal("banq").compile_query(
            pc.Query(any=[["Jan Kowalski", "J. Kowalski"]]))["url"])
        for pid in ("unt_newspapers", "udn", "banq"):
            self.assertIn("manual URL not seen working", portal(pid).PORTAL["status"])


class OpenOni(unittest.TestCase):
    def test_compile(self):
        c = portal("open_oni").compile_query(pc.Query(
            all=["Omaha"], any=[["Kowalski", "Kowalskiego"]], phrases=["Jan Kowalski"], exclude=["Nowak"],
            date_from="1925-03", date_to="1925", sort="date_desc"))
        self.assertEqual(c["params"]["andtext"], "Omaha")
        self.assertEqual(c["params"]["ortext"], "Kowalski Kowalskiego")
        self.assertEqual((c["params"]["date1"], c["params"]["date2"]), ("1925-03-01", "1925-12-31"))
        self.assertNotIn("Nowak", str(c["params"]))
        self.assertIn("not", c["unsupported"])
        self.assertIn("sort", c["unsupported"])

    def test_us_date_style_only_on_sc(self):
        m = portal("open_oni")
        p = {"date1": "1900-01-01", "date2": "1939-12-31"}
        self.assertEqual(m._host_params("historicnewspapers.sc.edu", p)["date2"], "12/31/1939")
        self.assertEqual(m._host_params("nebnewspapers.unl.edu", p), p)

    def test_search_and_text(self):
        http = offline_http()
        m = portal("open_oni")                       # one module object: it keeps the page text
        hits = m.search(http, "", limit=3, q=pc.Query(all=["Kowalski"], region="us-ne", date_from="1920",
                                                      date_to="1930"))
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertRegex(h.date, r"^19[23]\d-\d\d-\d\d$")
        self.assertTrue(h.title and h.page and h.url.startswith("https://nebnewspapers.unl.edu/lccn/"))
        self.assertIn("kowalsk", pc.fold(h.snippet))
        self.assertIn("kowalsk", pc.fold(m.fetch_text(http, h)))

    def test_zero_and_errors(self):
        self.assertEqual(run("open_oni", pc.Query(all=[ZERO], region="us-ne")), [])
        for bad in ({}, {"totalItems": 5, "items": []}, pc.FetchError("https://nebnewspapers.unl.edu/", "503")):
            with self.assertRaises(pc.FetchError):
                run("open_oni", pc.Query(all=["Kowalski"]), FakeHttp(bad))


class Unt(unittest.TestCase):
    def test_compile(self):
        c = portal("unt_newspapers").compile_query(pc.Query(
            phrases=["John Kowalski"], exclude=["Nowak"], any=[["Kowalski", "Kowalskiego"]],
            date_from="1925-03-10", date_to="1926", language="pl"))
        self.assertEqual(c["query"], '"John Kowalski" Kowalski* NOT Nowak')
        self.assertEqual(c["params"]["years"], [1925, 1926])
        for feat in ("boolean", "date_day", "language"):
            self.assertIn(feat, c["unsupported"])

    def test_search(self):
        hits = run("unt_newspapers", pc.Query(all=["Kowalski"], region="us-tx", date_from="1925", date_to="1925"))
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.date.startswith("1925-") and h.title and "/ark:/" in h.url for h in hits))

    def test_zero_and_errors(self):
        self.assertEqual(run("unt_newspapers", pc.Query(all=[ZERO], region="us-tx")), [])
        with self.assertRaises(pc.FetchError):
            run("unt_newspapers", pc.Query(all=["Kowalski"]), FakeHttp({"html": "challenge"}))


class Udn(unittest.TestCase):
    def test_compile(self):
        c = portal("udn").compile_query(pc.Query(
            all=["Łukasiewicz"], any=[["Jan", "John"]], exclude=["Nowak"], near=[(["Jan", "Wróbel"], 3)],
            date_from="1925-03", language="pl"))
        self.assertEqual(c["query"], 'Lukasiewicz AND (Jan OR John) AND "Jan Wrobel"~3 AND NOT Nowak')
        self.assertEqual(c["params"]["dates"], ["1925-03-01", ""])
        self.assertEqual(c["unsupported"], ["language"])

    def test_search_reaches_year_by_bisection(self):
        http = offline_http()
        m = portal("udn")
        hits = m.search(http, "", limit=3, q=pc.Query(all=["Kowalski"], date_from="1925", date_to="1925"))
        self.assertEqual([h.date for h in hits], ["1925-09-20", "1925-11-17"])
        self.assertTrue(all(h.title and h.url and h.page for h in hits))
        self.assertIn("kowalsk", hits[0].snippet.lower())
        self.assertIn("kowalsk", m.fetch_text(http, hits[0]).lower())

    def test_zero_and_errors(self):
        self.assertEqual(run("udn", pc.Query(all=[ZERO])), [])
        for bad in ({"error": "x"}, {"numFound": 4, "docs": []}):
            with self.assertRaises(pc.FetchError):
                run("udn", pc.Query(all=["Kowalski"]), FakeHttp(bad))


class Contentdm(unittest.TestCase):
    def test_compile_and_path(self):
        m = portal("contentdm_news")
        c = m.compile_query(pc.Query(all=["Toledo"], any=[["Kowalski", "Kowalska"]], exclude=["Nowak"],
                                     date_from="1906-08", date_to="1906-08"))
        self.assertEqual(c["params"]["terms"], [("Toledo", "all"), ("Kowalski Kowalska", "any")])
        self.assertIn("not", c["unsupported"])
        path = m._path(c["params"]["terms"], *c["params"]["dates"], 30, "")
        self.assertIn("!19060801-19060831/field/all!all!date/mode/all!any!all/conn/and!and!and", path)

    def test_search_and_text(self):
        http = offline_http()
        hits = run("contentdm_news", pc.Query(all=["Kowalski"], date_from="1900", date_to="1939"), http)
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.title and h.url and "1900" <= h.date[:4] <= "1939" for h in hits))
        self.assertIn("kowalsk", portal("contentdm_news").fetch_text(http, hits[0]).lower())
        self.assertTrue(hits[0].page)

    def test_zero_and_errors(self):
        self.assertEqual(run("contentdm_news", pc.Query(all=[ZERO])), [])
        for bad in ({}, {"totalResults": 3, "items": []}):
            with self.assertRaises(pc.FetchError):
                run("contentdm_news", pc.Query(all=["Kowalski"]), FakeHttp(bad))


class Canadiana(unittest.TestCase):
    def test_compile_one_word_per_row(self):
        c = portal("canadiana").compile_query(pc.Query(
            all=["Jan", "Kowalski"], any=[["Nowak", "Novak"]], exclude=["Smith"], date_from="1900",
            date_to="1920-05", sort="date_asc"))
        self.assertEqual(c["params"], {"q0.0": "Jan", "q1.0": "Kowalski", "q2.0": "Nowak", "q2.1": "Novak",
                                       "q3.0": "-Smith", "df": "1900", "dt": "1920", "so": "oldest"})
        self.assertEqual(c["unsupported"], ["date_day"])

    def test_search(self):
        hits = run("canadiana", pc.Query(all=["Kowalski"]))
        self.assertEqual(len(hits), 3)
        self.assertEqual(hits[0].date, "1872")
        self.assertTrue(all(h.title and "/view/" in h.url for h in hits))
        self.assertIn("Kowalski", hits[0].extra["fields"]["Creator"])

    def test_zero_and_errors(self):
        self.assertEqual(run("canadiana", pc.Query(all=[ZERO])), [])
        for bad in ("<html>Just a moment</html>", "<p>27 results for x</p>"):
            with self.assertRaises(pc.FetchError):
                run("canadiana", pc.Query(all=["Kowalski"]), FakeHttp(bad))


class Banq(unittest.TestCase):
    def test_manual(self):
        with self.assertRaises(pc.WallError) as e:
            run("banq", pc.Query(all=["Kowalski"]))
        self.assertEqual(e.exception.url, "https://numerique.banq.qc.ca/patrimoine/recherche?q=Kowalski")


if __name__ == "__main__":
    unittest.main()
