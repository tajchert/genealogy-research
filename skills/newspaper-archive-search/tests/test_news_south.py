"""Offline tests for the southern Europe adapters (Italy, Spain, Cyprus; manual: Italy, Portugal, Greece)."""
import unittest

from harness import offline_http, portal
import portal_common as pc

YEARS = (1900, 1939)


class Fake:
    """Answers every request with one body."""

    def __init__(self, body):
        self.body = body

    def get_text(self, url, params=None, headers=None):
        return self.body

    def get_json(self, url, params=None, headers=None):
        return self.body

    def note(self, msg):
        pass


class Post(Fake):
    def post_form(self, url, data, params=None, headers=None):
        return self.body


class Lastampa(unittest.TestCase):
    def test_search_and_text(self):
        m, http = portal("lastampa"), offline_http()
        hits = m.search(http, "Kowalski", years=YEARS, limit=3)
        self.assertEqual(3, len(hits))
        self.assertRegex(hits[0].date, r"^19\d\d-\d\d-\d\d$")
        self.assertTrue(hits[0].title and hits[0].page and hits[0].url.startswith("http://"))
        self.assertIn("Kowalski", " ".join(h.snippet for h in hits) + m.fetch_text(http, hits[0]))

    def test_zero_and_bad_page(self):
        m = portal("lastampa")
        self.assertEqual([], m.search(offline_http(), "xqzvwkjq", years=YEARS, limit=3))
        with self.assertRaises(pc.FetchError):
            m.search(Fake("<html>maintenance</html>"), "Kowalski")

    def test_untitled_and_last_items_are_read(self):
        item = ('<li class="search_item{c}"><a href="http://x/thumb"><img/></a><dl><dt><a href="http://x/articleid,{n}/" '
                'title="Apri">Notizia a pagina 1</a></dt><dd class="footer"><span>LaStampa 03/09/1908</span></dd></dl></li>')
        page = "Risultati 1 - 2 di 2" + item.format(c="", n=1) + item.format(c=" search_item_last", n=2)
        total, hits = portal("lastampa")._parse(page, "q", "u")
        self.assertEqual((total, [h.extra["article_id"] for h in hits]), (2, ["1", "2"]))
        self.assertEqual(hits[0].date, "1908-09-03")

    def test_compile(self):
        m = portal("lastampa")
        c = m.compile_query(pc.Query(phrases=["Jan Wałęsa"], exclude=["Łódź"], date_from="1915-11"))
        self.assertEqual('"Jan Walesa" NOT Lodz', c["params"]["keywords"])
        self.assertEqual(("01/11/1915", "31/12/2006"),
                         (c["params"]["datePickerFrom"], c["params"]["datePickerTo"]))
        c = m.compile_query(pc.Query(any=[["Kowalski", "Kowalska"]]))
        self.assertEqual("Kowalski OR Kowalska", c["params"]["keywords"])
        c = m.compile_query(pc.Query(all=["Jan"], any=[["Kowalski", "Kowalska"]]))
        self.assertEqual("Jan Kowalski", c["params"]["keywords"])
        self.assertIn("boolean", c["unsupported"])


class Digibis(unittest.TestCase):
    def test_search(self):
        hits = portal("digibis").search(offline_http(), "Kowalski", years=YEARS, limit=3)
        self.assertEqual(3, len(hits))
        self.assertTrue(all(h.title and h.url.startswith("https://") and h.holder for h in hits))
        self.assertRegex(hits[0].date, r"^1[89]\d\d")
        self.assertIn("Kowalski", " ".join(h.snippet for h in hits))

    def test_zero_wall_and_bad_page(self):
        m = portal("digibis")
        self.assertEqual([], m.search(offline_http(), "xqzvwkjq", years=YEARS, limit=3))
        with self.assertRaises(pc.FetchError):
            m.search(Fake("<html>error</html>"), "Kowalski")
        with self.assertRaises(pc.WallError):
            m.search(Fake("<script>eval(function(p,a,c,k){})</script>"), "Kowalski")

    def test_compile(self):
        c = portal("digibis").compile_query(pc.Query(any=[["Kowalski", "Kowalska"]], exclude=["x"],
                                                     date_from="1900", date_to="1939-05"))
        self.assertEqual("Kowalsk*", c["params"]["busq_general"])
        self.assertEqual("1939", c["params"]["busq_rango1_fechainicial__fechafinal"])
        self.assertTrue({"not", "boolean", "date_day"} <= set(c["unsupported"]))


class Hephaestus(unittest.TestCase):
    def test_search_and_zero(self):
        m = portal("hephaestus")
        hits = m.search(offline_http(), "Λοΐζου", years=(1880, 1930), limit=3)
        self.assertEqual(3, len(hits))
        self.assertTrue(all(h.title and h.date and "/handle/" in h.url for h in hits))
        self.assertEqual([], m.search(offline_http(), "xqzvwkjq", years=(1880, 1930), limit=3))
        with self.assertRaises(pc.FetchError):
            m.search(Fake({"error": 500}), "x")

    def test_compile(self):
        c = portal("hephaestus").compile_query(pc.Query(all=["Jan"], exclude=["x"], date_to="1889"))
        self.assertEqual("[* TO 1889-12-31],equals", c["params"]["f.dateIssued"])
        self.assertIn("not", c["unsupported"])


class Efimeris(unittest.TestCase):
    def test_search_zero_bad_page(self):
        m = portal("efimeris_nlg")
        hits = m.search(offline_http(), "Βενιζέλος", years=(1920, 1920), limit=3)
        self.assertEqual(3, len(hits))
        self.assertTrue(all(h.date.startswith("1920-") and h.page and "pdfwin" in h.url for h in hits))
        self.assertEqual([], m.search(offline_http(), "ξζψωξζ", years=(1920, 1920), limit=3))
        with self.assertRaises(pc.FetchError):
            m.search(Post("<html>error</html>"), "x")

    def test_compile(self):
        m = portal("efimeris_nlg")
        c = m.compile_query(pc.Query(all=["Γιάννης", "Παπαδόπουλος"], date_from="1920-02"))
        self.assertEqual("Παπαδόπουλος", c["query"])
        self.assertEqual(("1/2/1920", "31/12/1983"), (c["params"]["date_from"], c["params"]["date_to"]))
        self.assertTrue(c["notes"])
        name = pc.Query(near=[(["Ελευθέριος", "Βενιζέλος"], 1)])
        self.assertEqual("Βενιζέλος", m.compile_query(name)["query"])
        self.assertEqual("α β", m.compile_query(pc.Query(any=[["α", "β"]]))["query"])


class Review(unittest.TestCase):
    def test_raw_query_is_folded(self):
        c = portal("lastampa").compile_query(pc.Query(raw="Wałęsa"))
        self.assertEqual("Walesa", c["params"]["keywords"])

    def test_wildcards_do_not_narrow(self):
        for pid, key in (("lastampa", "keywords"), ("hephaestus", "query")):
            m = portal(pid)
            for q in (pc.Query(all=["Jan", "Kowal*"]), pc.Query(raw="Jan Kowal*")):
                c = m.compile_query(q)
                self.assertEqual("Jan", c["params"][key], pid)
                self.assertTrue(c["notes"])
            c = m.compile_query(pc.Query(all=["Kowal*"]))
            self.assertEqual("Kowal", c["params"][key])
            self.assertIn("literal stem", c["notes"][0])

    def test_hephaestus_scope_and_changed_format(self):
        m = portal("hephaestus")
        self.assertEqual(m.SCOPE, m.compile_query(pc.Query(all=["x"]))["params"]["scope"])
        bad = {"_embedded": {"searchResult": {"page": {"totalElements": 1}, "_embedded": {"objects": [{}]}}}}
        with self.assertRaises(pc.FetchError):
            m.search(Fake(bad), "x")


class Manual(unittest.TestCase):
    def test_wall_with_url(self):
        for pid, host in (("tessmann", "digital.tessmann.it"), ("hemeroteca_lisboa", "cm-lisboa.pt")):
            with self.assertRaises(pc.WallError) as e:
                portal(pid).search(None, "Kowalski")
            self.assertIn(host, e.exception.url)


if __name__ == "__main__":
    unittest.main()
