"""DE/AT portals and the GOV place helper: compgen_verlustlisten, adressbuecher, digipress, lehmann (manual),
hungaricana (manual), gov_places and --place-forms. Offline: fixtures are saved live responses (Dec 2026,
tests/fixtures/<portal>/); pure compile_query tests need no fixture.
"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock

from harness import FIXTURES, SCRIPTS, offline_http, portal  # noqa: F401  (SCRIPTS puts scripts/ on sys.path)
import gov_places
import newspaper_search
import portal_common as pc

Q = pc.Query
IDS = ("compgen_verlustlisten", "adressbuecher", "digipress", "lehmann", "hungaricana")


class MetaTest(unittest.TestCase):
    def test_contract(self):
        for pid in IDS:
            m = portal(pid)
            P = m.PORTAL
            self.assertEqual(P["id"], pid)
            self.assertIn(P["needs"], ("api", "browser", "key", "manual"))
            self.assertIn("checked Dec 2026", P["status"])
            self.assertIn("{q}", P["manual_url"])
            self.assertTrue(set(P.get("capabilities", ())) <= set(pc.FEATURES), pid)
            self.assertTrue(callable(m.compile_query) and callable(m.search))

    def test_manual_portals_raise_wall_with_url(self):
        for pid, host in (("lehmann", "wienbibliothek.at"), ("hungaricana", "hungaricana.hu")):
            m = portal(pid)
            self.assertEqual(m.PORTAL["needs"], "manual")
            for kw in ({}, {"q": Q(near=[(["Jan", "Wróbel"], 3)])}):
                with self.assertRaises(pc.WallError) as cm:
                    m.search(offline_http(), "Jan Wróbel", **kw)
                self.assertIn(host, cm.exception.url)
                self.assertIn("W", cm.exception.url)
        c = portal("lehmann").compile_query(Q(near=[(["Jan", "Wróbel"], 3)], date_from="1900"))
        self.assertIn("Jan%20Wr%C3%B3bel", c["url"])
        self.assertIn("date_year", c["unsupported"])


class VerlustlistenTest(unittest.TestCase):
    m = portal("compgen_verlustlisten")

    def test_compile_folds_names_and_sends_every_field(self):
        c = self.m.compile_query(Q(near=[(["Adolf", "Wróbel"], 3)], place="Kattowitz", date_from="1915",
                                   date_to="1915", exclude=["Nowak"]))
        p = dict(c["params"])
        self.assertEqual((p["lastname"], p["firstname"], p["value01"], p["pageValue02"]),
                         ("wrobel", "adolf", "kattowitz", "1915"))
        self.assertEqual(len(p), 14)                     # all form fields, blank ones too
        self.assertEqual(c["unsupported"], ["not"])
        self.assertIn("lastname=wrobel", c["url"])

    def test_decade_wildcard_and_wide_range(self):
        self.assertEqual(self.m.compile_query(Q(all=["Wrobel"], date_from="1910", date_to="1919"))["params"][11],
                         ("pageValue02", "191*"))
        c = self.m.compile_query(Q(all=["Wrobel"], date_from="1914", date_to="1918"))
        self.assertEqual(dict(c["params"])["pageValue02"], "")
        self.assertIn("date_year", c["unsupported"])

    def test_names_from(self):
        self.assertEqual(self.m.names_from("Adolf Wróbel"), ("Wróbel", "Adolf"))
        self.assertEqual(self.m.names_from(q=Q(any=[["Lwów", "Lemberg"], ["Wróbel", "Wróbla"]], place="Lwów")),
                         ("Wróbel", ""))

    def test_search_fixture(self):
        hits = self.m.search(offline_http(), "Adolf Wróbel", place="Kattowitz", limit=3)
        self.assertTrue(hits)
        h = hits[0]
        self.assertEqual((h.kind, h.extra["lastname"], h.extra["firstname"]), ("list-entry", "Wrobel", "Adolf"))
        self.assertIn("Kattowitz", h.extra["place"])
        for k in ("regiment", "list", "status", "year", "page", "gov_id"):
            self.assertIn(k, h.extra)
        self.assertTrue(h.url.startswith("https://des.genealogy.net/search/show/"))
        self.assertTrue(h.image_url.endswith(f"{h.extra['page']}.jpeg"))
        self.assertTrue(h.date.startswith("19"))
        self.assertIn("Scan:", self.m.fetch_text(offline_http(), h))

    def test_parse_rows_skips_short_rows(self):
        html = '<tr><td><a href="/search/show/1">x</a></td><td>a</td></tr>'
        self.assertEqual(self.m.parse_rows(html), [])


class AdressbuecherTest(unittest.TestCase):
    m = portal("adressbuecher")

    def test_compile(self):
        c = self.m.compile_query(Q(near=[(["Adalbert", "Wróbel"], 3)], place="Danzig", date_from="1930"))
        p = dict(c["params"])
        self.assertEqual((p["name"], p["givenName"], p["placeName"]), ("wrobel", "adalbert", "danzig"))
        self.assertEqual(c["unsupported"], ["date_year"])
        self.assertTrue(c["url"].startswith("https://adressbuecher.genealogy.net/search?"))

    def test_search_fixture_and_year_filter(self):
        hits = self.m.search(offline_http(), "Adalbert Wróbel", place="Danzig", limit=3)
        self.assertEqual([h.extra["year"] for h in hits], ["1926", "1942"])
        h = hits[0]
        self.assertEqual((h.kind, h.extra["occupation"], h.extra["address"], h.extra["place"]),
                         ("list-entry", "Elektromonteur", "Westerzeile 13", "Danzig"))
        self.assertTrue(h.extra["scan"])
        self.assertIn("Adressbuch Danzig", self.m.fetch_text(offline_http(), h))
        only = self.m.search(offline_http(), "Adalbert Wróbel", years=(1930, 1945), place="Danzig", limit=3)
        self.assertEqual([h.extra["year"] for h in only], ["1942"])

    def test_honest_user_agent_and_wall_guard(self):
        seen = []

        class Fake:
            def get_text(self, url, params=None, headers=None):
                seen.append(headers)
                return "<html>Making sure you're not a bot! not a bot</html>"
        with self.assertRaises(pc.WallError):
            self.m.search(Fake(), "Adalbert Wróbel", limit=3)
        self.assertNotIn("Mozilla", seen[0]["User-Agent"])


class DigipressTest(unittest.TestCase):
    m = portal("digipress")

    def test_compile_lucene_dates_sort(self):
        c = self.m.compile_query(Q(all=["Siedlce"], any=[["Lublin", "Lublinie"]], phrases=["Gouvernement Lublin"],
                                   near=[(["Siedlce", "Lublin"], 5)], exclude=["Biala"], date_from="1864-11-20",
                                   date_to="1864-11-30", pub_place="Wien", sort="date_asc", titles=["Fürther"],
                                   fuzzy=True))
        self.assertEqual(c["query"], 'Siedlce AND "Gouvernement Lublin" AND (Lublin OR Lublinie) '
                                     'AND "Siedlce Lublin"~5 NOT Biala')
        p = dict(c["params"])
        self.assertEqual((p["fromDay"], p["fromMonth"], p["fromYear"], p["untilDay"], p["untilMonth"],
                          p["untilYear"]), (20, 11, 1864, 30, 11, 1864))
        self.assertEqual((p["place"], p["sort"]), ("Wien", "chroasc"))
        self.assertEqual(c["unsupported"], ["fuzzy", "title"])

    def test_open_ended_date_sends_both_ends(self):
        p = dict(self.m.compile_query(Q(all=["x"], date_from="1914"))["params"])
        self.assertEqual((p["fromYear"], p["untilYear"]), (1914, 2025))

    def test_search_fixture(self):
        hits = self.m.search(offline_http(), "Siedlce Lublin", years=(1864, 1864), limit=3)
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual((h.kind, h.date, h.page), ("issue", "1864-11-25", "14"))
        self.assertNotIn("jsessionid", h.url)
        self.assertEqual(h.extra["total"], 14)       # "Siedlce Lublin" within 1864
        self.assertIn("[Lublin]", h.snippet)
        self.assertIn("Lublin", self.m.fetch_text(offline_http(), h))


class GovPlacesTest(unittest.TestCase):
    def test_offline_forms(self):
        http = offline_http()
        self.assertEqual(gov_places.place_forms("Warszawa", http=http), ["Warszawa", "Warschau", "Варшава", "Varsovie"])
        self.assertEqual(gov_places.place_forms("Lwów", http=http), ["Lwów", "Lemberg", "Львів", "Lviv"])
        self.assertEqual(gov_places.place_forms("Siedlce", http=http), ["Siedlce"])

    def test_homonyms_far_away_and_districts_are_dropped(self):
        def obj(i, types, lat, lon, pop, *names):
            return {"id": i, "names": list(names), "types": types, "lat": lat, "lon": lon, "pop": pop}
        objs = [obj("a", [51], 52.0, 22.0, 9000, ("pol", "Biala"), ("deu", "Bielitz")),
                obj("b", [55], 52.01, 22.01, 0, ("pol", "Biala"), ("deu", "Bialla")),
                obj("c", [55], 40.0, 10.0, 0, ("pol", "Biala"), ("deu", "Weissdorf")),            # 1000 km away
                obj("d", [26], 52.0, 22.0, 0, ("pol", "Biala"), ("deu", "Kirche Biala")),           # not a place
                obj("e", [51], 52.0, 22.0, 0, ("pol", "Biala"), ("rus", "Бяла (Biala)"), ("deu", "Biala-Kreis"))]
        forms = gov_places.forms_from_objects(objs, "Biala")
        self.assertEqual(forms, ["Biala", "Bielitz", "Bialla", "Бяла"])

    def test_given_form_first_and_capped(self):
        objs = [{"id": "a", "names": [("deu", f"Name{i}") for i in range(12)] + [("pol", "Foo")], "types": [51],
                 "lat": 1.0, "lon": 1.0, "pop": 5}]
        forms = gov_places.forms_from_objects(objs, "Foo")
        self.assertEqual(forms[0], "Foo")
        self.assertEqual(len(forms), gov_places.MAX_FORMS)

    def test_cli(self):
        out = io.StringIO()
        with mock.patch.object(gov_places, "place_forms", lambda p, http=None: [p, "X"]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(gov_places.main(["Siedlce"]), 0)
        self.assertEqual(out.getvalue().strip(), "Siedlce: Siedlce, X")


class PlaceFormsFlagTest(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = newspaper_search.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def test_forms_become_one_or_group(self):
        rc, out, err = self.run_main("--name", "Jan Kowalski", "--place", "Lwów", "--place-forms", "--portals",
                                     "anno", "--explain", "--offline", FIXTURES)
        self.assertEqual(rc, 0)
        self.assertIn("(Lwów OR Lemberg OR Львів OR Lviv) AND", out)
        self.assertIn("place forms (GOV): Lwów, Lemberg, Львів, Lviv", err)

    def test_without_flag_nothing_changes(self):
        _rc, out, _err = self.run_main("--name", "Jan Kowalski", "--place", "Lwów", "--portals", "anno",
                                       "--explain", "--offline", FIXTURES)
        self.assertNotIn("Lemberg", out)

    def test_gov_failure_warns_and_continues(self):
        with tempfile.TemporaryDirectory() as empty:
            rc, out, err = self.run_main("--name", "Jan Kowalski", "--place", "Lwów", "--place-forms", "--portals",
                                         "anno", "--explain", "--offline", empty)
        self.assertEqual(rc, 0)
        self.assertIn("warning: --place-forms", err)
        self.assertIn("Lwów", out)
        self.assertNotIn("Lemberg", out)


if __name__ == "__main__":
    unittest.main()
