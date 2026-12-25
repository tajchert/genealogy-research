"""robots.txt policy in portal_common: explicit blocks only (our agent / Claude's user agents, or whole site)."""
import os, sys, unittest, urllib.robotparser
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import portal_common as pc


def allows(lines, url="https://example.org/search?q=Wrobel", mode="explicit"):
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(lines)
    return pc.robots_allows(rp, url, pc.Http.ROBOTS_AGENTS, mode)


class RobotsPolicy(unittest.TestCase):
    def test_whole_site_closed(self):
        self.assertFalse(allows(["User-agent: *", "Disallow: /"]))

    def test_whole_site_closed_with_other_allows(self):            # USHMM style
        self.assertFalse(allows(["User-agent: *", "Disallow: /", "Allow: /search/catalog/"],
                                "https://example.org/search/?q=x"))

    def test_path_rule_for_all_agents_does_not_stop(self):         # DigiPress style
        self.assertTrue(allows(["User-agent: *", "Disallow: /search"]))

    def test_named_claude_user_agent(self):
        self.assertFalse(allows(["User-agent: Claude-User", "Disallow: /"]))

    def test_named_tool_agent_path(self):
        self.assertFalse(allows(["User-agent: genealogy-research-skill", "Disallow: /search"]))

    def test_training_crawler_tokens_ignored(self):                # fotopolska blocks anthropic-ai
        self.assertTrue(allows(["User-agent: anthropic-ai", "Disallow: /", "", "User-agent: *", "Allow: /"]))

    def test_no_robots(self):
        self.assertTrue(pc.robots_allows(None, "https://example.org/x", pc.Http.ROBOTS_AGENTS))

    def test_strict_honours_path_rules_for_all(self):
        self.assertFalse(allows(["User-agent: *", "Disallow: /search"], mode="strict"))
        self.assertTrue(allows(["User-agent: *", "Disallow: /admin"], mode="strict"))

    def test_ignore_mode(self):
        self.assertTrue(allows(["User-agent: *", "Disallow: /"], mode="ignore"))
        self.assertTrue(allows(["User-agent: Claude-User", "Disallow: /"], mode="ignore"))

    def test_robots_closed_portal_skipped_unless_ignore(self):
        class Mod:
            PORTAL = {"id": "x", "needs": "api", "robots": "closed"}
        old = pc.ROBOTS_MODE
        try:
            for mode, skipped in (("strict", True), ("explicit", True), ("ignore", False)):
                pc._set_robots_mode(mode)
                self.assertEqual(bool(pc.skip_reason(Mod)), skipped, mode)
        finally:
            pc.ROBOTS_MODE = old

    def test_dlibra_fulltext_skips_the_library_robots_closes(self):
        """mbc.cyfrowemazowsze.pl is in its list; by default the request stops before it is sent."""
        mod = pc.load_portals("newspaper")["dlibra_fulltext"]
        lib = next(x for x in mod.LIBRARIES if x[2] == "mbc.cyfrowemazowsze.pl")
        h = pc.Http(robots="explicit")
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Disallow: /"])
        h._robots[f"https://{lib[2]}"] = rp
        with mock.patch.object(h._opener, "open", side_effect=AssertionError("request sent")) as sent:
            with self.assertRaisesRegex(pc.WallError, "robots.txt"):
                mod._ask_html(h, lib, "Kowalski", None, 10, [])
        sent.assert_not_called()

    def test_cli_flag(self):
        import argparse
        ap = argparse.ArgumentParser()
        pc.add_common_args(ap)
        old = pc.ROBOTS_MODE
        try:
            self.assertEqual(ap.parse_args([]).robots, "explicit")
            self.assertEqual(ap.parse_args(["--robots", "strict"]).robots, "strict")
            with self.assertRaises(SystemExit):
                ap.parse_args(["--robots", "whatever"])
        finally:
            pc.ROBOTS_MODE = old

    def test_offline_never_checks(self):
        h = pc.Http(offline=True, fixtures_dir=os.path.dirname(__file__))
        h._robots_check("https://example.org/anything")             # no network, no raise


if __name__ == "__main__":
    unittest.main()
