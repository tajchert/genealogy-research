import unittest

from harness import offline_http, portal


class EuropeanaTest(unittest.TestCase):
    def test_photo_search(self):
        mod = portal("europeana")
        self.assertEqual(mod.PORTAL["id"], "europeana")
        hits = mod.search(offline_http(), "Siedlce", years=(1900, 1939), place="Siedlce", limit=3)
        self.assertEqual(len(hits), 3)
        kinds = [x.kind for x in hits]
        self.assertEqual(kinds, ["other", "other", "photo"])     # tactical map and Karte are not photos
        self.assertTrue(hits[0].title.startswith("Mapa taktyczna"))
        h = hits[2]
        self.assertTrue(h.url.startswith("https://www.europeana.eu/item/"))
        self.assertNotIn("utm_", h.url)
        self.assertTrue(h.title and h.holder and h.image_url.startswith("http"))
        self.assertEqual(h.kind, "photo")
        self.assertEqual(h.rights, "public domain")

    def test_kind_from_concepts_and_words(self):
        mod = portal("europeana")
        self.assertEqual(mod._kind({"edmConceptPrefLabelLangAware": {"en": ["Map"]}}, "Siedlce"), "other")
        self.assertEqual(mod._kind({"edmConceptPrefLabelLangAware": {"en": ["Photograph"]}}, "Plan miasta"), "photo")
        self.assertEqual(mod._kind({}, "Pocztówka. Siedlce, Rynek"), "postcard")
        self.assertEqual(mod._kind({}, "Rynek w Siedlcach"), "photo")


if __name__ == "__main__":
    unittest.main()
