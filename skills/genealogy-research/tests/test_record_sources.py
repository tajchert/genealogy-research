"""Offline tests for record_sources.py and the source catalogue."""
import argparse
import contextlib
import io
import os
import re
import sys
import unittest
import urllib.robotparser
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import record_sources as r  # noqa: E402


class Fill(unittest.TestCase):
    def test_optional_part(self):
        t = "?n={surname}[[&g={given}]]"
        self.assertEqual(r.fill(t, {"surname": "Nowak"}), "?n=Nowak")
        self.assertEqual(r.fill(t, {"surname": "Nowak", "given": "Jan"}), "?n=Nowak&g=Jan")

    def test_missing_and_quoting(self):
        with self.assertRaises(KeyError):
            r.fill("{surname}", {})
        self.assertEqual(r.fill("{surname}", {"surname": "Łoś & Co"}), "%C5%81o%C5%9B%20%26%20Co")

    def test_json_body_not_url_quoted(self):
        m, _, body, h = r.request_for({"url": "https://x/", "body": {"q": ["{surname}[[ {given}]]"]}},
                                      {"surname": "Łoś"})
        self.assertEqual((m, body.decode(), h["Content-Type"]), ("POST", '{"q": ["Łoś"]}', "application/json"))


    def test_unused_variables_are_reported(self):
        q = {"url": "https://x/?n={surname}[[&y={from}-{to}]]"}
        self.assertEqual(r.unused(q, {"surname": "N", "from": "1900"}), ["from"])
        self.assertEqual(r.unused(q, {"surname": "N", "from": "1900", "to": "1910"}), [])
        self.assertEqual(r.unused({"url": "{surname}[[{year}]]"}, {"surname": "N", "from": "1900", "to": "1900"}), [])

    def test_year_and_range_translate(self):
        rng, one = {"url": "[[{from}-{to}]]"}, {"url": "[[{year}]]"}
        both = {"url": "[[r{from}-{to}]][[y{year}]]"}
        self.assertEqual(r.request_for(rng, {"year": "1900"})[1], "1900-1900")
        self.assertEqual(r.unused(rng, {"year": "1900"}), [])
        self.assertEqual(r.request_for(one, {"from": "1900", "to": "1900"})[1], "1900")
        self.assertEqual(r.request_for(both, {"from": "1900", "to": "1900"})[1], "r1900-1900")
        self.assertEqual(r.request_for(both, {"year": "1900"})[1], "y1900")

    def test_offset_and_optional_json_item(self):
        q = {"url": "?s={offset}", "page_size": 20, "body": [{"$if": "given", "t": "{given}"}]}
        self.assertEqual(r.request_for(q, {})[1:3], ("?s=0", b"[]"))
        self.assertEqual(r.request_for(q, {"page": "3", "given": "Jan"})[1:3], ("?s=40", b'[{"t": "Jan"}]'))
        self.assertEqual(r.unused(q, {"page": "3"}), [])

    def test_unencodable_letter_is_an_error(self):
        with self.assertRaises(UnicodeEncodeError):
            r.fill("{surname}", {"surname": "Wiśniewski"}, "iso-8859-1")

    def test_page_number_in_json(self):
        body = r.request_for({"url": "u", "body": {"start": "{page}"}}, {"page": "50"})[2]
        self.assertEqual(body, b'{"start": 50}')


class Robots(unittest.TestCase):
    def ok(self, txt, mode="explicit", url="https://e.org/search?q=1"):
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(txt.splitlines())
        with mock.patch.dict(r._robots, {"https://e.org": rp}):
            return r.robots_ok(url, mode)

    def test_explicit(self):
        self.assertFalse(self.ok("User-agent: Claude-User\nDisallow: /"))
        self.assertFalse(self.ok("User-agent: *\nDisallow: /"))
        self.assertTrue(self.ok("User-agent: ClaudeBot\nDisallow: /"))
        self.assertTrue(self.ok("User-agent: *\nDisallow: /search"))

    def test_group_for_us_overrides_star(self):
        self.assertTrue(self.ok("User-agent: *\nDisallow: /\n\nUser-agent: Claude-User\nAllow: /"))
        self.assertFalse(self.ok("User-agent: Claude\nDisallow: /"))

    def test_encoded_path(self):
        self.assertFalse(self.ok("User-agent: Claude-User\nDisallow: /s/A%20B", url="https://e.org/s/A%20B"))

    def test_other_modes(self):
        self.assertFalse(self.ok("User-agent: *\nDisallow: /search", "strict"))
        self.assertTrue(self.ok("User-agent: *\nDisallow: /", "ignore"))


class Check(unittest.TestCase):
    S = {"id": "x", "automation": "http", "url": "https://e.org", "query": {"url": "https://e.org/{surname}"},
         "test": {"vars": {"surname": "Nowak"}, "expect": "<td>"}}

    def run_check(self, answers):
        with mock.patch.object(r, "fetch", side_effect=answers), mock.patch.object(r.time, "sleep"):
            return r.check(self.S, "explicit")[0]

    def test_control_query(self):
        self.assertEqual(self.run_check([("ok", "<td>Nowak"), ("ok", "none")]), "ok")
        self.assertEqual(self.run_check([("ok", "<td>Nowak"), ("ok", "<td>all rows")]), "FAIL")

    def test_wall_is_not_a_result(self):
        self.assertEqual(self.run_check([("wall", "u")]), "wall")


def args(**kw):
    return argparse.Namespace(**{"country": None, "type": None, "auto": False, "no_login": False, **kw})


def entry(sid, countries, status="unverified", name="", coverage="", automation="manual"):
    return {"id": sid, "name": name, "coverage": coverage, "countries": countries, "types": ["birth"],
            "status": status, "automation": automation, "login": "none"}


class Geneteka(unittest.TestCase):
    URL = "https://geneteka.genealodzy.pl/index.php?search_lastname={surname}"
    S = {"id": "x", "automation": "http", "status": "verified", "url": URL, "query": {"url": URL},
         "test": {"vars": {"surname": "Nowak"}, "expect": "<td>"}}

    def assert_no_request(self, fn):
        with mock.patch.object(r.urllib.request.OpenerDirector, "open") as open_, \
                mock.patch.object(r.urllib.request, "urlopen") as urlopen, mock.patch.object(r.time, "sleep"):
            out = fn()
        open_.assert_not_called()
        urlopen.assert_not_called()
        return out

    def test_hosts(self):
        for url in (self.URL, "http://GENETEKA.genealodzy.pl./", "https://u@geneteka.genealodzy.pl:443/api",
                    "https://www.geneteka.genealodzy.pl/", "https://geneteka%2Egenealodzy%2Epl/"):
            self.assertTrue(r.never(url), url)
        self.assertFalse(r.never("https://metryki.genealodzy.pl/?next=geneteka.genealodzy.pl"))

    def test_fetch_check_and_robots_send_nothing_in_any_mode(self):
        for mode in ("strict", "explicit", "ignore"):
            self.assertEqual(self.assert_no_request(lambda: r.fetch(self.S, {"surname": "Nowak"}, mode))[0], "manual")
            self.assertEqual(self.assert_no_request(lambda: r.check(self.S, mode))[0], "skip")
            self.assertFalse(self.assert_no_request(lambda: r.robots_ok(self.URL, mode)))

    def test_step_and_redirect(self):
        s = {"query": {"url": "https://e.org/", "steps": [{"url": "https://geneteka.genealodzy.pl/"}]}}
        self.assertEqual(self.assert_no_request(lambda: r.fetch(s, {}, "ignore"))[0], "manual")
        with self.assertRaises(r.urllib.error.URLError):
            r.NoForbiddenRedirect().redirect_request(None, None, 302, "", {}, "https://geneteka.genealodzy.pl/")

    def test_catalogue_entries_and_command_line(self):
        ids = [s["id"] for s in r.load() if r.forbidden(s)]
        self.assertEqual(ids, ["pl-geneteka"])
        for argv in (["--check"], ["--check", "pl-geneteka"], ["--check", "--region", "poland"]):
            with mock.patch.object(sys, "argv", ["x", *argv]), mock.patch.object(r, "fetch") as fetch, \
                    mock.patch.object(r, "check", wraps=lambda s, m: r.forbidden(s) and ("skip", "") or ("ok", "")), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                r.main()
            fetch.assert_not_called()
            if "pl-geneteka" in argv:
                self.assertIn("skip", out.getvalue())
        for s in (s for s in r.load() if r.forbidden(s)):
            self.assert_no_request(lambda: r.check(s, "ignore"))


class FindAndOrder(unittest.TestCase):
    S = [entry("pl-a", ["PL"], name="Cmentarze", coverage="Łódź graves"),
         entry("de-b", ["DE", "PL"], "verified", name="Gräber", coverage="Posen"),
         entry("int-c", ["*"], "verified", coverage="lodz camps")]

    def ids(self, sources):
        return [s["id"] for s in sources]

    def test_find_ignores_accents_and_case(self):
        self.assertEqual(self.ids(r.find(self.S, "lodz")), ["pl-a", "int-c"])
        self.assertEqual(self.ids(r.find(self.S, "ŁÓDŹ Grav")), ["pl-a"])
        self.assertEqual(self.ids(r.find(self.S, "graber")), ["de-b"])
        self.assertEqual(self.ids(r.find(self.S, "PL-A")), ["pl-a"])
        self.assertEqual(r.find(self.S, " "), [])

    def test_find_command(self):
        with mock.patch.object(sys, "argv", ["x", "--find", "SZUKAJ w archiwach"]), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(r.main(), 0)
        self.assertIn("pl-szukajwarchiwach", out.getvalue())

    def test_home_country_comes_first(self):
        self.assertEqual(self.ids(r.select(self.S, args(country="PL"))), ["pl-a", "de-b", "int-c"])
        self.assertEqual(self.ids(r.select(self.S, args())), ["de-b", "pl-a", "int-c"])

    def test_real_catalogue_lists_polish_sources_first(self):
        rows = r.select(r.load(), args(country="PL"))
        home = [s["countries"][0] == "PL" for s in rows]
        self.assertEqual(home, sorted(home, reverse=True))


class Catalogue(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(r.validate(r.load()), [])

    def test_guides_name_known_ids_only(self):
        ids = {s["id"] for s in r.load()}
        prefixes = {i.split("-")[0] for i in ids}
        refs = os.path.join(ROOT, "references")
        guide = r"sources-(habsburg|germany|germany-swiss|east|east-automation|france|poland|benelux-france|nordics|uk-ireland|north-america|" \
                r"latin-south|oceania-africa-asia|worldwide|catalogue)\.md"
        for fn in filter(re.compile(guide).fullmatch, sorted(os.listdir(refs))):
            with open(os.path.join(refs, fn), encoding="utf-8") as f:
                for tok in re.findall(r"`([a-z]{2,5}(?:-[a-z0-9]+)+)`", f.read()):
                    if tok.split("-")[0] in prefixes:
                        self.assertIn(tok, ids, f"{fn} mentions unknown source {tok}")


if __name__ == "__main__":
    unittest.main()
