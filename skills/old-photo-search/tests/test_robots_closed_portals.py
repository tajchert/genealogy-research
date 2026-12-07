"""Photo portals that robots.txt closes to automated clients (checked 7 Dec 2026): herder, deutsche_fotothek,
ushmm. They are manual: search() makes no request (offline_http() has no fixtures, so any request would raise
OfflineMiss) and raises WallError with the one-click URL."""
import unittest

import portal_common as pc
from harness import offline_http, portal

HOSTS = {"herder": "https://bildkatalog.herder-institut.de/", "deutsche_fotothek": "https://www.deutschefotothek.de/",
         "ushmm": "https://collections.ushmm.org/search/"}


class RobotsClosedTest(unittest.TestCase):
    def test_manual_with_robots_status(self):
        for pid in HOSTS:
            mod = portal(pid)
            self.assertEqual(mod.PORTAL["needs"], "manual", pid)
            self.assertIn("checked Dec 2026", mod.PORTAL["status"])
            self.assertIn("robots.txt", mod.PORTAL["status"])
            self.assertEqual(pc.skip_reason(mod), "manual only")

    def test_search_raises_wall_with_link_and_no_network(self):
        for pid, prefix in HOSTS.items():
            with self.assertRaises(pc.WallError) as cm:
                portal(pid).search(offline_http(), "Siedlce Rynek", years=(1900, 1939), place="Siedlce", limit=3)
            self.assertTrue(cm.exception.url.startswith(prefix), pid)
            self.assertIn("Siedlce", cm.exception.url)

    def test_explain_link_is_built_from_the_query(self):
        for pid, prefix in HOSTS.items():
            c = pc.compile_for(portal(pid), pc.Query(all=["Siedlce"]))
            self.assertTrue(c["url"].startswith(prefix), pid)
            self.assertIn("Siedlce", c["url"])


if __name__ == "__main__":
    unittest.main()
