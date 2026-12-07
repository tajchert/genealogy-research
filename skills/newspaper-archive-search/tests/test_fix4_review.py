"""Offline tests for the code-review fixes: fixture scrubbing, nekrasovka robustness and fan-out, CompGen date
filtering and paging, Digipress paging and Lucene escaping, --place-forms with --query, nlr offline replay and
GOV village aliases. Fake HTTP objects only: nothing touches the network."""
import contextlib
import glob
import io
import json
import os
import re
import tempfile
import unittest

from harness import FIXTURES, offline_http, portal
import gov_places
import newspaper_search
import portal_common as pc

Q = pc.Query


# ------------------------------------------------------------------------------------------------ B1 scrubbing
class FixtureScrubTest(unittest.TestCase):
    def test_committed_fixtures_hold_no_session_ids_or_csrf_tokens(self):
        for f in glob.glob(os.path.join(FIXTURES, "*", "*.json")):
            with open(f, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIsNone(re.search(r"(?i)jsessionid=(?!SESSIONID)[0-9A-Za-z]{8}", text), f)
            for tok in re.findall(r'name=\\"_csrf\\" content=\\"([^"\\]*)', text):
                self.assertEqual(tok, "CSRF-TOKEN-PLACEHOLDER", f)

    def test_scrub_functions(self):
        dp, cg = portal("digipress"), portal("compgen_verlustlisten")
        self.assertEqual(dp.scrub('<a href="/view/x;jsessionid=F95A6E2A2980AE88?fromMonth=1">'),
                         '<a href="/view/x;jsessionid=SESSIONID?fromMonth=1">')
        self.assertEqual(cg.scrub('<meta name="_csrf" content="abc-DEF_123"/>'),
                         '<meta name="_csrf" content="CSRF-TOKEN-PLACEHOLDER"/>')

    def _record(self, mod, body, call):
        """Run call(http) against an Http that 'records' a live response containing a secret."""
        with tempfile.TemporaryDirectory() as rec:
            class Rec(pc.Http):
                def _request(self, method, url, body_, headers):
                    resp = {"status": 200, "headers": {}, "body": body}
                    self._fixture_write(pc.request_key(method, url, body_),
                                        dict(resp, request={"method": method, "url": url, "body": body_}))
                    return resp
            http = Rec(record_dir=rec, min_interval=0)
            http.set_portal(mod.PORTAL["id"])
            call(http)
            out = []
            for f in glob.glob(os.path.join(rec, "*", "*.json")):
                with open(f, encoding="utf-8") as fh:
                    out.append(json.load(fh))
            return out

    def test_recording_is_scrubbed_digipress(self):
        mod = portal("digipress")
        fx = self._record(mod, "<html>/view/abc;jsessionid=DEADBEEF1234?x=1</html>",
                          lambda http: mod._get(http, "https://digipress.digitale-sammlungen.de/x", [("a", 1)]))
        self.assertEqual(len(fx), 1)
        self.assertIn("jsessionid=SESSIONID", fx[0]["body"])
        self.assertNotIn("DEADBEEF", json.dumps(fx))

    def test_recording_is_scrubbed_compgen(self):
        mod = portal("compgen_verlustlisten")
        body = '<meta name="_csrf" content="SECRET-token_123"/>'
        fx = self._record(mod, body, lambda http: mod._get(http, [("lastname", "wrobel")]))
        self.assertEqual(len(fx), 1)
        self.assertNotIn("SECRET", json.dumps(fx))
        self.assertIn("CSRF-TOKEN-PLACEHOLDER", fx[0]["body"])


# ------------------------------------------------------------------------------------------------ B3 / B4 nekrasovka
class NekFake:
    def __init__(self, post=None, get=None):
        self.post, self.get, self.bodies = post, get, []

    def set_portal(self, pid):
        pass

    def take_notes(self, pid):
        return []

    def post_json(self, url, body, **kw):
        self.bodies.append(body)
        return self.post(body) if callable(self.post) else self.post

    def get_json(self, url, params=None, headers=None):
        return self.get


def nek_item(book, page, year=1910):
    return {"type": "pages", "title": f"Газета {book}", "year": year, "url": f"/books/{book}/pages/{page}",
            "edition": {"title": "Ed"}, "breadcrumbs": [{"url": "/editions", "title": "Периодика"}]}


class NekrasovkaRobustTest(unittest.TestCase):
    mod = portal("nekrasovka")

    def hit(self):
        return pc.Hit(portal="nekrasovka", query="q", title="t", url="u", page="3", extra={"book_id": "7"})

    def test_null_text_is_empty(self):
        for text in (None, ""):
            http = NekFake(get={"response": {"items": [{"text": text}]}})
            self.assertEqual(self.mod.fetch_text(http, self.hit()), "")
        self.assertEqual(self.mod.fetch_text(NekFake(get={"response": {"items": []}}), self.hit()), "")
        self.assertEqual(self.mod.fetch_text(NekFake(get={"response": {"items": [{"text": "a<br />b"}]}}),
                                             self.hit()), "a b")

    def test_malformed_responses_are_fetch_errors(self):
        for bad in (None, [], "oops", {"response": None}, {"response": []}, {"response": {"items": {"a": 1}}},
                    {"response": {"items": ["x"]}}):
            with self.assertRaises(pc.FetchError, msg=repr(bad)):
                self.mod.search(NekFake(post=bad), "Седлец")
            with self.assertRaises(pc.FetchError, msg=repr(bad)):
                self.mod.fetch_text(NekFake(get=bad), self.hit())
        with self.assertRaises(pc.FetchError):                      # a non-string text
            self.mod.fetch_text(NekFake(get={"response": {"items": [{"text": ["a"]}]}}), self.hit())
        with self.assertRaises(pc.FetchError):                      # an item whose parts are the wrong type
            self.mod.search(NekFake(post={"response": {"items": [dict(nek_item(1, 1), breadcrumbs=["x"])]}}), "x")

    def test_runner_reports_error_instead_of_crashing(self):
        http = NekFake(post={"response": None})
        hits, st = pc.run_portals(http, {"nekrasovka": self.mod}, lambda m: ["Седлец"], limit=3, mode="newspaper",
                                  log=lambda *a, **k: None)
        self.assertEqual(hits, [])
        self.assertEqual(st["nekrasovka"]["state"], "error")

    def test_fan_out_one_request_per_form_merged_and_deduped(self):
        pages = {"Львов": [nek_item(1, 1), nek_item(2, 2)], "Лемберг": [nek_item(2, 2), nek_item(3, 3)],
                 "Лвів": [nek_item(4, 4)]}

        def post(body):
            word = body["query"].split()[-1]
            return {"response": {"items": pages.get(word, []), "items_count": 9}}
        http = NekFake(post=post)
        q = Q(all=["Кравец"], any=[["Львов", "Лемберг", "Лвів"]], date_from="1900", date_to="1914")
        c = self.mod.compile_query(q)
        self.assertEqual(c["variants"], ["Кравец Львов", "Кравец Лемберг", "Кравец Лвів"])
        self.assertIn("group", c["unsupported"])                      # still verified by the post filter
        hits = self.mod.search(http, "", limit=10, q=q)
        self.assertEqual(len(http.bodies), 3)
        self.assertEqual([b["query"] for b in http.bodies], c["variants"])
        self.assertEqual(sorted(h.signature for h in hits),
                         sorted(["books/1/pages/1", "books/2/pages/2", "books/3/pages/3", "books/4/pages/4"]))
        for b in http.bodies:
            self.assertEqual(b["filter"], [{"type": "dates", "value": ["1900", "1914"]}])

    def test_fan_out_is_capped_and_place_in_group_is_not_anded(self):
        forms = ["Львов", "Лемберг", "Лвів", "Леополис", "Лавов", "Лвов"]
        c = self.mod.compile_query(Q(any=[forms], place="Львов"))
        self.assertEqual(len(c["variants"]), self.mod.MAX_FANOUT)
        self.assertEqual(c["variants"][1], "Лемберг")                  # place not appended to a variant
        # a shared-stem group needs no fan-out
        self.assertEqual(self.mod.compile_query(Q(any=[["Седлец", "Седльце"]]))["variants"], ["Седл*"])
        # the legacy / raw paths stay single-request
        self.assertEqual(self.mod.compile_query(Q(raw="Седлец", any=[forms]))["variants"], ["Седлец"])


# ------------------------------------------------------------------------------------------------ B5 / B6 / B7 CompGen
def cg_row(i, date, last="Wrobel"):
    cells = [last, "Adolf", "Kattowitz", "Preuss. Verlustliste 1", "IR 63", "verwundet", f"KATOWJ{i}", "", "", "",
             "", "Nr. 1", date, "10"]
    return f'<tr><td><a href="/search/show/{i}">x</a></td>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


class CgFake:
    """n rows in total, 50 per page; dates from date_of(index)."""

    def __init__(self, n, date_of):
        self.n, self.date_of, self.calls = n, date_of, []

    def get_text(self, url, params=None, headers=None):
        p = dict(params)
        self.calls.append(p)
        page = int(p.get("page", 0))
        rows = "".join(cg_row(i, self.date_of(i)) for i in range(page * 50, min(self.n, page * 50 + 50)))
        return f"<html>Es wurden <span>{self.n}</span> Ergebnisse<table>{rows}</table></html>"


class CompGenReviewTest(unittest.TestCase):
    m = portal("compgen_verlustlisten")

    def test_wide_range_filters_before_limit(self):
        # rows 0-59 are 1914, rows 60-109 are 1917: a 1917-1918 search must skip every 1914 row
        http = CgFake(110, lambda i: "1914-08-12" if i < 60 else "1917-05-01")
        hits = self.m.search(http, "Adolf Wrobel", limit=5, q=Q(near=[(["Adolf", "Wrobel"], 3)], date_from="1917",
                                                                 date_to="1918"))
        self.assertEqual(len(hits), 5)
        self.assertTrue(all(h.date.startswith("1917") for h in hits))
        self.assertEqual(len(http.calls), 2)                       # needed page 1 as well
        self.assertFalse(any(h.extra.get("post_filter") for h in hits))

    def test_unknown_or_coarse_dates_are_unchecked_when_precision_asked(self):
        dates = ["1917-03-02", "1917", "", "n/a", "1917-04-09", "1916-12-31"]
        http = CgFake(len(dates), lambda i: dates[i])
        hits = self.m.search(http, "Adolf Wrobel", limit=20,
                             q=Q(near=[(["Adolf", "Wrobel"], 3)], date_from="1917-03-02", date_to="1917-03-02"))
        got = {h.date: h.extra.get("post_filter") for h in hits}
        self.assertEqual(got, {"1917-03-02": None, "1917": "unchecked", "": "unchecked", "n/a": "unchecked"})
        self.assertIn("date_day", self.m.compile_query(Q(all=["Wrobel"], date_from="1917-03-02"))["unsupported"])
        # no range asked: nothing is marked
        hits = self.m.search(CgFake(2, lambda i: ""), "Adolf Wrobel", limit=5)
        self.assertEqual(len(hits), 2)
        self.assertFalse(any(h.extra.get("post_filter") for h in hits))

    def test_paging_until_limit_end_or_page_cap(self):
        http = CgFake(120, lambda i: "1915-01-01")
        self.assertEqual(len(self.m.search(http, "Wrobel", limit=120)), 120)
        self.assertEqual([c.get("page", 0) for c in http.calls], [0, 1, 2])         # stops when results end
        http = CgFake(120, lambda i: "1915-01-01")
        self.assertEqual(len(self.m.search(http, "Wrobel", limit=60)), 60)
        self.assertEqual(len(http.calls), 2)                                          # stops at the limit
        http = CgFake(1000, lambda i: "1914-01-01")                                   # nothing matches 1917
        self.assertEqual(self.m.search(http, "Wrobel", limit=20, years=(1917, 1918)), [])
        self.assertEqual(len(http.calls), self.m.MAX_PAGES)                           # capped

    def test_raw_beats_structured_terms_but_keeps_filters(self):
        q = Q(raw="Adolf Kowalczyk", near=[(["Jan", "Nowak"], 3)], all=["Nowak"], date_from="1915", date_to="1915")
        self.assertEqual(self.m.names_from(q=q), ("Kowalczyk", "Adolf"))
        p = dict(self.m.compile_query(q)["params"])
        self.assertEqual((p["lastname"], p["firstname"], p["pageValue02"]), ("kowalczyk", "adolf", "1915"))


# ------------------------------------------------------------------------------------------------ B6 / B8 Digipress
class DigipressReviewTest(unittest.TestCase):
    def mod_with(self, total, per_page_hits):
        mod = portal("digipress")
        mod.calls = []

        def get(http, url, params=None):
            mod.calls.append(dict(params))
            return dict(params).get("start", 0)

        def parse(page):
            n = per_page_hits(page)
            return total, [{"href": f"/view/p{page}-{i}", "title": "T", "page": "1", "date": "01.01.1864",
                            "fields": {}, "snippets": ["s"], "image": "", "hits": 1} for i in range(n)]
        mod._get, mod.parse_results = get, parse
        return mod

    def test_pages_until_limit(self):
        mod = self.mod_with(100, lambda page: 20)
        hits = mod.search(None, "Siedlce", limit=45)
        self.assertEqual(len(hits), 45)
        self.assertEqual([c.get("start", 0) for c in mod.calls], [0, 1, 2])
        self.assertTrue(all(c["rows"] == 20 for c in mod.calls))

    def test_stops_when_results_end_and_caps_pages(self):
        mod = self.mod_with(27, lambda page: 20 if page == 0 else 7)
        self.assertEqual(len(mod.search(None, "Siedlce", limit=100)), 27)
        self.assertEqual(len(mod.calls), 2)
        mod = self.mod_with(10_000, lambda page: 20)
        self.assertEqual(len(mod.search(None, "Siedlce", limit=1000)), 100)
        self.assertEqual(len(mod.calls), mod.MAX_PAGES)

    def test_small_limit_is_one_request(self):
        mod = self.mod_with(100, lambda page: 3)
        self.assertEqual(len(mod.search(None, "Siedlce", limit=3)), 3)
        self.assertEqual((len(mod.calls), mod.calls[0]["rows"]), (1, 3))

    def test_lucene_reserved_characters_escaped(self):
        mod = portal("digipress")
        q = mod.compile_query(Q(all=["Wróbel-Nowak", "C++", "a:b", "Wrob*", "Wr?bel"], phrases=['say "hi" (now)'],
                                exclude=["x/y"]))["query"]
        self.assertEqual(q, r'Wróbel\-Nowak AND C\+\+ AND a\:b AND Wrob* AND Wr?bel AND "say \"hi\" (now)" NOT x\/y')
        self.assertEqual(mod.compile_query(Q(near=[(["Jan", "Wróbel"], 3)], any=[["a-b", "c"]]))["query"],
                         '(a\\-b OR c) AND "Jan Wróbel"~3')
        self.assertEqual(mod.compile_query(Q(raw='Wróbel AND (a-b OR "c")', all=["x"]))["query"],
                         'Wróbel AND (a-b OR "c")')                                    # raw is unchanged


# ------------------------------------------------------------------------------------------------ B4 --place-forms
class PlaceFormsQueryTest(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = newspaper_search.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def test_query_keeps_the_place_forms_group(self):
        rc, out, err = self.run_main("--query", '"Jan Kowalski" Zamosc -Nowak', "--place", "Lwów", "--place-forms",
                                     "--portals", "anno", "--explain", "--offline", FIXTURES)
        self.assertEqual(rc, 0)
        self.assertIn("(Lwów OR Lemberg OR Львів OR Lviv)", out)
        self.assertIn('"Jan Kowalski"', out)
        self.assertIn("NOT Nowak", out)

    def test_query_without_the_flag_is_unchanged(self):
        _rc, out, _err = self.run_main("--query", '"Jan Kowalski"', "--place", "Lwów", "--portals", "anno",
                                       "--explain", "--offline", FIXTURES)
        self.assertNotIn("Lemberg", out)


# ------------------------------------------------------------------------------------------------ B9 nlr
class NlrOfflineCliTest(unittest.TestCase):
    def test_offline_replay_through_the_cli(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = newspaper_search.main(["--query", "Седлецкая губерния памятная книжка", "--years", "1900-1914",
                                        "--limit", "3", "--portals", "nlr", "--offline", FIXTURES])
        self.assertEqual(rc, 0, err.getvalue())
        self.assertIn("nlr: 3 hits", out.getvalue())

    def test_token_key_is_fixed_offline_and_when_recording_only(self):
        mod = portal("nlr")
        self.assertEqual(mod._bucket(offline_http()), 0)
        self.assertEqual(mod._bucket(pc.Http(record_dir="/nonexistent", min_interval=0)), 0)
        self.assertGreater(mod._bucket(pc.Http(min_interval=0)), 1000)


# ------------------------------------------------------------------------------------------------ B10 GOV
class GovVillageTest(unittest.TestCase):
    @staticmethod
    def obj(i, types, lat, lon, pop, *names):
        return {"id": i, "names": list(names), "types": types, "lat": lat, "lon": lon, "pop": pop}

    def test_village_as_only_exact_match_keeps_aliases(self):
        objs = [self.obj("v", [54], 52.0, 22.0, 120, ("pol", "Nowa Wieś"), ("deu", "Neudorf"), ("rus", "Нова Весь"))]
        self.assertEqual(gov_places.forms_from_objects(objs, "Nowa Wieś"), ["Nowa Wieś", "Neudorf", "Нова Весь"])

    def test_administrative_objects_are_still_excluded(self):
        objs = [self.obj("v", [54], 52.0, 22.0, 120, ("pol", "Nowa Wieś"), ("deu", "Neudorf")),
                self.obj("d", [129], 52.0, 22.0, 0, ("pol", "Nowa Wieś"), ("deu", "Amtsbezirk Neudorf")),    # district
                self.obj("c", [26], 52.0, 22.0, 0, ("pol", "Nowa Wieś"), ("deu", "Kirche Neudorf")),         # church
                self.obj("k", [54], 52.0, 22.0, 5, ("pol", "Nowa Wieś"), ("deu", "Neudorf-Kreis"))]          # Kreis
        self.assertEqual(gov_places.forms_from_objects(objs, "Nowa Wieś"), ["Nowa Wieś", "Neudorf"])

    def test_cities_behave_as_before(self):
        objs = [self.obj("a", [51], 52.0, 22.0, 9000, ("pol", "Biala"), ("deu", "Bielitz")),
                self.obj("b", [54], 52.01, 22.01, 0, ("pol", "Biala"), ("deu", "Bialla"))]    # village: a lesser tier
        self.assertEqual(gov_places.forms_from_objects(objs, "Biala"), ["Biala", "Bielitz"])


if __name__ == "__main__":
    unittest.main()
