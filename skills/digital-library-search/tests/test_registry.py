import os
import unittest
from unittest import mock

from harness import FIXTURES
import registry

REGISTRY = os.path.join(FIXTURES, "dlibra_registry.json")


def ids(rows):
    return [r["id"] for r in rows]


class RegistryTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(registry, "PATH", REGISTRY)
        p.start()
        self.addCleanup(p.stop)

    def test_default_leaves_out_unusable(self):
        self.assertEqual(ids(registry.select()), ["bmino", "jbc", "omk", "pbc", "sacz"])
        self.assertEqual(len(registry.select(usable=False)), 8)

    def test_filters(self):
        self.assertEqual(ids(registry.select(platform="dlibra7,dlibra5")), ["bmino", "jbc", "pbc"])
        self.assertEqual(ids(registry.select(region="Lodzkie")), ["omk"])
        self.assertEqual(ids(registry.select(content=["books"], min_genealogy=3)), ["jbc"])

    def test_named_libraries(self):
        self.assertEqual(ids(registry.select("mbc, old")), ["mbc", "jbc"])      # unusable stays, merged is followed
        self.assertEqual(ids(registry.select("all")), ids(registry.select()))
        with self.assertRaisesRegex(ValueError, "nope"):
            registry.select("jbc,nope")

    def test_reasons(self):
        self.assertIn("robots", registry.why_unusable(registry.get("mbc")))
        self.assertEqual(registry.why_unusable(registry.get("jbc")), "")

    def test_rows_are_copies(self):
        registry.load()[0]["name"] = "changed"
        self.assertNotEqual(registry.load()[0]["name"], "changed")


if __name__ == "__main__":
    unittest.main()
