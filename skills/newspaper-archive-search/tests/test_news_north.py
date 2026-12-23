"""Offline tests for the northern newspaper adapters. Fixtures: real responses (Dec 2026, long-past issues).

Re-record: python3 test_news_north.py record
"""
import sys
import unittest
import urllib.parse

from harness import FIXTURES, offline_http, pc, portal

NONSENSE = "qzxvbnmqq"
SURNAME = {"se_kb": "Andersson"}  # only 3 Kowalski in the open Swedish papers, none 1900-1939
Q = dict(all=["Kowalski"], date_from="1900", date_to="1939")
API = ("no_nb", "nz_digitalnz", "gb_gazette", "fi_digi", "se_kb", "lu_bnl")
MANUAL = {"dk_mediestream": "statsbiblioteket.dk/mediestream/avis/search/Jan%20Kowalski",
          "is_timarit": "timarit.is/?q=Jan%20Kowalski",
          "ch_enewspaperarchives": "e-newspaperarchives.ch/?a=q&txq=Jan%20Kowalski",
          "gb_welsh": "newspapers.library.wales/search?query=Jan%20Kowalski",
          "gb_bna": "britishnewspaperarchive.co.uk/search/results?basicsearch=Jan%20Kowalski"}


def run(http, pid, word=None):
    word = word or SURNAME.get(pid, "Kowalski")
    q = pc.Query(**dict(Q, all=[word]))
    mod = portal(pid)
    hits = mod.search(http, word, years=(1900, 1939), limit=3, q=q)
    if word != NONSENSE and pid in ("no_nb", "fi_digi"):
        return hits, mod.fetch_text(http, hits[0])
    return hits, None


class Search(unittest.TestCase):
    def test_hits(self):
        for pid in API:
            with self.subTest(pid):
                hits, text = run(offline_http(), pid)
                self.assertTrue(1 <= len(hits) <= 3)
                h = hits[0]
                self.assertEqual(h.portal, pid)
                self.assertRegex(h.date, r"^(19[0-3]\d)-\d\d-\d\d$")
                self.assertTrue(h.title and h.url.startswith("https://"))
                self.assertIn(SURNAME.get(pid, "kowals").lower(), h.snippet.lower())
                self.assertGreater(int(h.extra["total"]), 0)
                if text is not None:
                    self.assertRegex(text.lower(), "kowals")

    def test_nz_full_text_needs_no_request(self):
        mod = portal("nz_digitalnz")
        hits, _ = run(offline_http(), "nz_digitalnz")
        self.assertIn("kowalski", mod.fetch_text(None, hits[0]).lower())

    def test_zero_hits(self):
        for pid in API:
            with self.subTest(pid):
                self.assertEqual(run(offline_http(), pid, NONSENSE)[0], [])

    def test_bad_response_is_an_error(self):
        class Broken:
            def get_json(self, *a, **k):
                return {"status": "OK"}

            def post_json(self, *a, **k):
                return {"status": "OK"}

            def note(self, msg):
                pass
        for pid in API:
            with self.subTest(pid), self.assertRaises(pc.FetchError):
                portal(pid).search(Broken(), "Kowalski", limit=3)


class Compile(unittest.TestCase):
    q = pc.Query(any=[["Jan Kowalski", "Kowalskiego"]], exclude=["Anna"], date_from="1920-03", date_to="1925",
                 sort="date_asc")

    def c(self, pid, **kw):
        return portal(pid).compile_query(pc.Query(**kw) if kw else self.q)

    def test_no(self):
        c = self.c("no_nb")
        self.assertEqual(c["query"], '("Jan Kowalski" OR Kowalskiego) -Anna')
        self.assertIn(("filter", "date:[19200301 TO 19251231]"), c["params"])
        self.assertIn(("sort", "date,asc"), c["params"])
        self.assertEqual(self.c("no_nb", all=["Wiśniewski"])["query"], "(Wiśniewski OR Wisniewski)")

    def test_nz(self):
        c = self.c("nz_digitalnz")
        self.assertEqual(c["query"], '("Jan Kowalski" OR Kowalskiego) NOT Anna')
        self.assertIn(("and[date]", "[1920-03-01 TO 1925-12-31]"), c["params"])
        self.assertIn(("and[date]", "[1800-01-01 TO 1900-12-31]"),
                      self.c("nz_digitalnz", all=["a"], date_to="1900")["params"])
        two = self.c("nz_digitalnz", all=["a"], titles=["Star", "Evening Post"])["params"]
        self.assertIn(("or[collection][]", "Star"), two)

    def test_gazette(self):
        c = self.c("gb_gazette")
        self.assertEqual(c["query"], '("Jan Kowalski" OR Kowalskiego) NOT Anna')
        self.assertEqual(c["params"]["start-publish-date"], "1920-03-01")
        self.assertEqual(c["params"]["sort-by"], "oldest-date")
        self.assertEqual(self.c("gb_gazette", all=["Kowalsk*"])["unsupported"], ["wildcard"])

    def test_gazette_one_day_uses_path(self):
        seen = []

        class Spy:
            def get_json(self, url, params=None, headers=None):
                seen.append((url, params))
                return {"f:total": "0"}
        portal("gb_gazette").search(Spy(), "x", q=pc.Query(all=["x"], date_from="1955-11-04", date_to="1955-11-04"))
        self.assertIn("/publish-date/1955-11-04/", seen[0][0])
        self.assertNotIn("start-publish-date", seen[0][1])

    def test_fi(self):
        c = self.c("fi_digi")
        self.assertEqual(c["body"]["startDate"], "1920-03-01")
        self.assertEqual(c["body"]["orderBy"], "DATE")
        self.assertEqual(self.c("fi_digi", all=["a"], language="sv")["body"]["languages"], ["SWE"])
        self.assertEqual(self.c("fi_digi", all=["a"], titles=["Uusi Suomi"])["unsupported"], ["title"])

    def test_se(self):
        c = self.c("se_kb")
        self.assertEqual((c["params"]["from"], c["params"]["to"]), ("1920-03-01", "1925-12-31"))
        self.assertEqual(c["unsupported"], ["sort"])

    def test_lu_drops_what_the_site_cannot_do(self):
        c = self.c("lu_bnl")
        self.assertEqual(c["queries"], ['"Jan Kowalski"', "Kowalskiego"])
        self.assertEqual(set(c["unsupported"]), {"not"})
        self.assertEqual(c["params"]["sort"], "date")


class Spy:
    """Records requests and answers with an empty result of every shape."""

    def __init__(self):
        self.seen, self.notes = [], []

    def get_json(self, url, params=None, headers=None):
        self.seen.append(params)
        return {"page": {"totalElements": 0}, "total": 0, "hits": [], "f:total": "0",
                "data": {"numFound": 0, "articles": []}}

    def post_json(self, url, body=None, params=None, headers=None):
        self.seen.append(body)
        return {"totalResults": 0, "rows": []}

    def note(self, msg):
        self.notes.append(msg)


def sent(pid, *a, **k):
    http = Spy()
    portal(pid).search(http, *a, **k)
    p = http.seen[0]
    if pid == "no_nb":
        return dict(p)["q"], http
    return p[{"fi_digi": "query", "se_kb": "q", "gb_gazette": "text", "lu_bnl": "query"}[pid]], http


class Review(unittest.TestCase):
    def test_near_sends_both_spellings(self):
        for pid in ("no_nb", "fi_digi", "se_kb"):
            with self.subTest(pid):
                c = portal(pid).compile_query(pc.Query(near=[(["Jan", "Wiśniewski"], 3)]))
                self.assertEqual(c["query"], '("Jan Wiśniewski"~3 OR "Jan Wisniewski"~3)')

    def test_plain_query_is_folded(self):
        for pid in ("no_nb", "fi_digi", "se_kb", "gb_gazette"):
            with self.subTest(pid):
                text = sent(pid, '"Jan Wiśniewski" OR Łódź')[0]
                self.assertEqual(text, '("Jan Wiśniewski" OR "Jan Wisniewski") OR (Łódź OR Lodz)')
        self.assertEqual(sent("no_nb", "Kowalski NOT Jan")[0], "Kowalski -Jan")
        self.assertEqual(sent("fi_digi", "Kowalski")[0], "Kowalski")

    def test_title_quoted(self):
        c = portal("no_nb").compile_query(pc.Query(all=["a"], titles=["Bergens Tidende"]))
        self.assertIn(("filter", 'title:"Bergens Tidende"'), c["params"])

    def test_region_only_known_counties(self):
        mod = portal("no_nb")
        bad = mod.compile_query(pc.Query(all=["a"], region="Illinois"))
        self.assertEqual(bad["unsupported"], ["region"])
        self.assertNotIn("county", str(bad["params"]))
        ok = mod.compile_query(pc.Query(all=["a"], region="møre og romsdal"))
        self.assertIn(("filter", 'county:"Møre og Romsdal"'), ok["params"])

    def test_lu_asks_each_name_form(self):
        _, http = sent("lu_bnl", "x", q=pc.Query(any=[["Kowalski", "Kowalskiego", "Kowalska", "Kowalskiej"]]))
        self.assertEqual([p["query"] for p in http.seen], ["Kowalski", "Kowalskiego", "Kowalska"])
        with self.assertRaises(pc.FetchError):
            portal("lu_bnl").search(Spy(), "x", q=pc.Query(exclude=["Jan"]))

    def test_gazette_wildcard(self):
        text, http = sent("gb_gazette", "x", q=pc.Query(any=[["Kowalsk*", "Kowalski"]]))
        self.assertEqual((text, http.notes), ("Kowalski", []))
        text, http = sent("gb_gazette", "x", q=pc.Query(all=["Kowalsk*"]))
        self.assertEqual(text, "Kowalsk")
        self.assertEqual(len(http.notes), 1)


class Manual(unittest.TestCase):
    def test_wall_with_url(self):
        for pid, want in MANUAL.items():
            with self.subTest(pid):
                with self.assertRaises(pc.WallError) as cm:
                    portal(pid).search(offline_http(), "Jan Kowalski")
                self.assertIn(want, cm.exception.url)
                c = portal(pid).compile_query(pc.Query(all=["Jan Kowalski"], date_from="1920"))
                self.assertIn("date_year", c["unsupported"])
                self.assertTrue(urllib.parse.urlparse(c["url"]).netloc)


def record():
    for pid in API:
        http = pc.Http(record_dir=FIXTURES, min_interval=1.6)
        http.set_portal(pid)
        for word in (None, NONSENSE):
            hits, text = run(http, pid, word)
            print(pid, word, len(hits), hits and (hits[0].date, hits[0].snippet[:60]), text and len(text))
        http.close()


if __name__ == "__main__":
    record() if sys.argv[1:] == ["record"] else unittest.main()
