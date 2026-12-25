import importlib.util
import os
import unittest

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "check-stores.py")
spec = importlib.util.spec_from_file_location("check_stores", PATH)
cs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cs)


class ConflictsTest(unittest.TestCase):
    def test_entries_of_one_store_are_compared(self):
        got = cs.conflicts([("libraries.json a", {"x.pl"}, {"script", "browser"}), ("adapter b", {"x.pl"}, {"script"}),
                            ("libraries.json c", {"x.pl"}, {"by hand"}), ("adapter d", {"y.pl", ""}, {"script"})])
        self.assertEqual(list(got), ["x.pl"])
        self.assertIn("by hand in libraries.json c", got["x.pl"])

    def test_a_way_in_common_is_no_conflict(self):
        self.assertEqual(cs.conflicts([("a", {"x.pl"}, {"script", "browser"}), ("b", {"x.pl"}, {"browser"})]), {})


class CodeHostsTest(unittest.TestCase):
    def test_requested_hosts_only(self):
        got = cs.code_hosts('"""See https://docs.example.org"""\n'
                            'LIBRARIES = [("a", "www.a.pl", "gql")]\nHOSTS = {"b.edu": ("us-tx", "B")}\n'
                            'MIRRORS = {"c.pl": "C"}\nNS = "{http://purl.org/dc/elements/1.1/}"\n'
                            'def f(q):\n    return f"https://api.d.org/s?q={q}"\n')
        self.assertEqual(got, {"a.pl", "b.edu", "api.d.org"})

    def test_every_dlibra_fulltext_library_is_compared(self):
        hosts = next(h for name, h, _ in cs.portals() if name.startswith("adapter dlibra_fulltext"))
        self.assertLessEqual({"jbc.bj.uj.edu.pl", "sbc.org.pl", "pbc.gda.pl", "dlibra.umcs.lublin.pl", "kpbc.umk.pl",
                              "bibliotekacyfrowa.eu", "mbc.cyfrowemazowsze.pl", "dbc.wroc.pl", "pbc.rzeszow.pl",
                              "wbc.poznan.pl"}, hosts)


if __name__ == "__main__":
    unittest.main()
