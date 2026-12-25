import unittest

from harness import offline_http, pc, portal


class BnBibsTest(unittest.TestCase):
    def setUp(self):
        self.mod = portal("bn_bibs")

    def test_compile(self):
        c = self.mod.compile_query(pc.Query(all=["parafia"], any=[["Siedlce", "Siedlcach"]], exclude=["Lublin"],
                                            date_from="1918", date_to="1920"))
        self.assertEqual(c["query"], "parafia (Siedlce|Siedlcach) -Lublin")
        self.assertEqual(c["params"]["publicationYear"], "1918|1919|1920")
        self.assertEqual(c["unsupported"], [])

    def test_multi_word_exclusion_is_not_dropped_silently(self):
        c = self.mod.compile_query(pc.Query(all=["parafia"], exclude=["Biała Podlaska", "Lublin"]))
        self.assertIn("not", c["unsupported"])
        self.assertEqual(c["query"], "parafia -Lublin")
        hit = pc.Hit(portal="bn_bibs", query="parafia", title="Parafia w Białej, Biała Podlaska", url="u",
                     snippet="dzieje parafii")
        q = pc.Query(all=["parafia"], exclude=["Biała Podlaska"])
        self.assertEqual(pc.post_filter(q, [hit], features=c["unsupported"], strict=True), [])

    def test_search(self):
        hits = self.mod.search(offline_http(), "parafi*|kościół", place="Siedlce", years=(1910, 1920), limit=3)
        self.assertEqual(len(hits), 3)
        self.assertEqual(len({h.extra["id"] for h in hits}), 3)          # merged by record id
        for h in hits:
            self.assertTrue(1910 <= int(h.date[:4]) <= 1920, h.date)
        self.assertIn("Siedlce", hits[0].title)


if __name__ == "__main__":
    unittest.main()
