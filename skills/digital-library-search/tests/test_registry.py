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


class ShippedRegistryTest(unittest.TestCase):
    """assets/libraries.json itself, and the guide written from it."""

    def test_unknown_id_suggests_the_right_one(self):
        for wrong, right in (("plock", "plocka_bc"), ("wbp_lodz", "bc_wbp_lodz"), ("mbc_mazowsze", "mazowiecka_bc")):
            with self.assertRaisesRegex(ValueError, f"unknown library .*{wrong} \\(did you mean {right}"):
                registry.select([wrong])
        with self.assertRaisesRegex(ValueError, "zzz$"):
            registry.get("zzz")

    def test_rows(self):
        rows = registry.load()
        by_id = {r["id"]: r for r in rows}
        self.assertEqual(len(by_id), len(rows))
        self.assertEqual({n for r in rows for n in r["list_no"]}, set(range(209)))   # every entry of the source list
        for r in rows:
            with self.subTest(r["id"]):
                self.assertIn(r["status"], registry.USABLE + ("wall", "login", "robots_closed", "tls_error", "merged", "dead"))
                self.assertTrue(r["url"] or r["status"] in ("dead", "merged"))
                self.assertTrue(r["successor"] in by_id if r["status"] == "merged" else True)

    def test_guide_in_step(self):
        with open(os.path.join(os.path.dirname(registry.PATH), "..", "references", "libraries-guide.md"),
                  encoding="utf-8") as f:
            guide = f.read()
        rows = registry.load()
        self.assertEqual([r["id"] for r in rows if (r["genealogy"] or 0) >= 2 and f"`{r['id']}`" not in guide], [])


if __name__ == "__main__":
    unittest.main()
