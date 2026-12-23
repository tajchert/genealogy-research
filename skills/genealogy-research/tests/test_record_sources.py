"""Offline tests for record_sources.py and the source catalogue."""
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


class Catalogue(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(r.validate(r.load()), [])

    def test_guides_name_known_ids_only(self):
        ids = {s["id"] for s in r.load()}
        prefixes = {i.split("-")[0] for i in ids}
        refs = os.path.join(ROOT, "references")
        guide = r"sources-(habsburg|germany-swiss|east-automation|benelux-france|nordics|uk-ireland|north-america|" \
                r"latin-south|oceania-africa-asia|worldwide|catalogue)\.md"
        for fn in filter(re.compile(guide).fullmatch, sorted(os.listdir(refs))):
            with open(os.path.join(refs, fn), encoding="utf-8") as f:
                for tok in re.findall(r"`([a-z]{2,5}(?:-[a-z0-9]+)+)`", f.read()):
                    if tok.split("-")[0] in prefixes:
                        self.assertIn(tok, ids, f"{fn} mentions unknown source {tok}")


if __name__ == "__main__":
    unittest.main()
