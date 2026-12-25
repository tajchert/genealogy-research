"""Offline tests for the Polish / Central / Eastern European newspaper adapters (fixtures: tests/fixtures/<id>/)."""
import unittest

from harness import offline_http, portal
import portal_common as pc  # noqa: E402  (harness puts scripts/ on sys.path)

Y = (1900, 1939)


class EastPortalsTest(unittest.TestCase):
    def setUp(self):
        self.http = offline_http()

    def search(self, pid, **kw):
        return portal(pid).search(self.http, "Siedlce", years=Y, limit=3, **kw)

    def test_meta(self):
        for pid, needs in [("dlibra_fulltext", "api"), ("anno", "api"), ("kramerius", "api"), ("epaveldas", "api"),
                           ("periodika", "browser"), ("libraria", "api"), ("digar", "manual"), ("jpress", "manual")]:
            meta = portal(pid).PORTAL
            self.assertEqual(meta["id"], pid)
            self.assertEqual(meta["needs"], needs)
            self.assertIn("newspaper", meta["kinds"])
            self.assertIn("{q}", meta["manual_url"])
            self.assertIn("checked Dec 2026", meta["status"])

    def test_dlibra_fulltext(self):
        hits = self.search("dlibra_fulltext")
        self.assertGreaterEqual(len(hits), 2)
        self.assertTrue(all("/dlibra/publication/" in h.url and "/edition/" in h.url for h in hits))
        self.assertTrue(all(h.date == "" or h.date.strip("[]").startswith("19") for h in hits))
        self.assertIn("Kolejowe Przysposobienie Wojskowe", {h.title.split(",")[0] for h in hits})

    def test_dlibra_years_filter_on_the_server_and_keeps_undated(self):
        mod = portal("dlibra_fulltext")
        self.assertEqual(mod._date_filter("Date_range", (None, 1939)), "Date_range:~19391231")
        self.assertIsNone(mod._date_filter(None, Y))
        sent = []

        def run(qf):
            sent.append(qf)
            urls = ["dated"] if any("Date_range" in f for f in qf) else ["dated", "undated"]
            return [pc.Hit("dlibra_fulltext", "x", u, u) for u in urls]
        hits = mod._with_date_filter(None, "host", run, "Date_range", Y, ["Language:pol"])
        self.assertEqual([h.url for h in hits], ["dated", "undated"])
        self.assertEqual(sent, [["Language:pol", "Date_range:19000101~19391231"], ["Language:pol"]])
        self.assertIn("www.wbc.poznan.pl", [lib[2] for lib in mod.LIBRARIES])

    def test_dlibra_failed_undated_query_is_noted(self):
        mod = portal("dlibra_fulltext")
        notes = []

        class Noted:
            def note(self, msg):
                notes.append(msg)

        def run(qf):
            if not qf:
                raise pc.FetchError("u", "timeout", slow=True)
            return [pc.Hit("dlibra_fulltext", "x", "dated", "dated")]
        self.assertEqual(len(mod._with_date_filter(Noted(), "host.example", run, "Date_range", Y, [])), 1)
        self.assertEqual(len(notes), 1)
        self.assertIn("host.example", notes[0])

    def test_dlibra_wall_page_is_dropped_from_the_cache(self):
        mod = portal("dlibra_fulltext")
        dropped = []

        class Walled:
            def get_text(self, url, params=None, headers=None):
                return "<title>Just a moment</title>"

            def forget(self, url, params=None):
                dropped.append(url)

        with self.assertRaises(pc.WallError):
            mod._ask_html(Walled(), ("x", "X", "host.example"), "q", None, 3, [])
        self.assertEqual(dropped, ["https://host.example/dlibra/results"])

    def test_dlibra_wall_is_reported_not_fatal(self):
        # the wbc fixture is a "High Load - Verifying Browser" page: that library is skipped, others answer
        self.assertTrue(portal("dlibra_fulltext").search(self.http, "Siedlce", years=Y, limit=3))

    def test_dlibra_slow_libraries_are_noted_and_patient_waits(self):
        import threading
        mod = portal("dlibra_fulltext")
        gate = threading.Event()
        old = (mod.LIBRARIES, mod._search_gql, mod.GRACE, mod.PATIENT_GRACE)

        def fake(http, lib, query, years, size):
            if lib[0] == "b":
                gate.wait(2.0)
            return [pc.Hit("dlibra_fulltext", query, lib[0], f"https://{lib[2]}/x")]
        try:
            mod.LIBRARIES = [("a", "A", "a.example", "gql"), ("b", "B", "b.example", "gql")]
            mod._search_gql, mod.GRACE, mod.PATIENT_GRACE = fake, 0.2, 3.0
            http = pc.Http(min_interval=0)
            http.set_portal("dlibra_fulltext")
            hits = mod.search(http, "x", limit=5)
            self.assertEqual([h.title for h in hits], ["a"])
            self.assertEqual(http.take_notes(), ["slow libraries b not searched"])
            gate.clear()
            threading.Timer(0.6, gate.set).start()
            patient = pc.Http(min_interval=0, patient=True)
            patient.set_portal("dlibra_fulltext")
            self.assertEqual(sorted(h.title for h in mod.search(patient, "x", limit=5)), ["a", "b"])
            self.assertEqual(patient.take_notes(), [])
        finally:
            gate.set()
            mod.LIBRARIES, mod._search_gql, mod.GRACE, mod.PATIENT_GRACE = old

    def test_anno_and_fetch_text(self):
        mod = portal("anno")
        hits = self.search("anno")
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertTrue(h.url.startswith("https://data.onb.ac.at/ANNO/"))
        self.assertEqual(h.date[:4], "1906")
        self.assertIn("Siedlce", h.snippet)
        self.assertIn("Siedlce", mod.fetch_text(self.http, h))

    def test_kramerius_and_fetch_text(self):
        mod = portal("kramerius")
        hits = self.search("kramerius")
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual(h.kind, "newspaper-page")
        self.assertTrue(h.url.startswith("https://ndk.cz/view/uuid:"))
        self.assertIn("**Siedlce**", h.snippet)
        self.assertIn("Siedlce", mod.fetch_text(self.http, h))

    def test_epaveldas(self):
        hits = self.search("epaveldas")
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.url.startswith("https://www.epaveldas.lt/object/") for h in hits))
        self.assertEqual(hits[-1].kind, "issue")

    def test_periodika(self):
        hits = self.search("periodika")
        self.assertEqual(len(hits), 3)
        self.assertTrue(all(h.url.startswith("https://periodika.lv/viewerOpener?id=") for h in hits))
        self.assertTrue(all(h.date[:4] in ("1934", "1936") for h in hits))
        self.assertIn("Siedlce", hits[0].snippet)

    def test_libraria(self):
        hits = self.search("libraria")
        self.assertEqual(len(hits), 3)
        h = hits[0]
        self.assertEqual((h.date, h.page), ("26.09.1929", "14"))
        self.assertIn("Chwila", h.title)
        self.assertIn("Siedlce", h.snippet)
        self.assertTrue(h.url.startswith("https://libraria.ua/issues/"))

    def test_manual_portals_raise_wall_with_user_url(self):
        for pid, host in (("digar", "dea.digar.ee"), ("jpress", "nli.org.il")):
            with self.assertRaises(pc.WallError) as cm:
                portal(pid).search(self.http, "Kowalski Siedlce")
            self.assertIn(host, cm.exception.url)
            self.assertIn("Kowalski%20Siedlce", cm.exception.url)


if __name__ == "__main__":
    unittest.main()
