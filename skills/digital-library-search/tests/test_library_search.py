import contextlib
import io
import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from harness import FIXTURES
import dlibra_client as client
import library_search as ls
import portal_common as pc
import registry

ROW = dict(platform="dlibra6", status="ok", robots="open", genealogy=3, region="lubelskie", content=["books"])
EXTRA = [dict(ROW, id="walled", name="Walled", status="wall", url="https://walled.example/dlibra"),
         dict(ROW, id="tls", name="Broken", status="tls_error", url="https://new.example/dlibra",
              old_url="http://old.example/dlibra"),
         dict(ROW, id="moved", name="Moved", status="moved", url="https://moved.example/dlibra", fbc_provider="Moved BC"),
         dict(ROW, id="ai", name="No AI", robots="names_ai", url="https://ai.example/dlibra"),
         dict(ROW, id="bc_little", name="Little", status="tls_error", genealogy=1, region="opolskie",
              url="https://little.example/dlibra"),
         dict(ROW, id="nac", name="NAC", platform="other", url="https://nac.example/",
              query_url="https://nac.example/?s={q}")]


def hit(lib, title="Kowalski", **extra):
    return pc.Hit(portal="dlibra", query="Kowalski", title=title, url=f"https://{lib}.example/{abs(hash(title))}", date="1912",
                  extra={"library": lib, **extra})


class Base(unittest.TestCase):
    """The small test registry plus EXTRA, client.search / client.text replaced, no network."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        with open(os.path.join(FIXTURES, "dlibra_registry.json"), encoding="utf-8") as f:
            data = json.load(f)
        rows = data["libraries"] if isinstance(data, dict) else data
        path = os.path.join(self.tmp.name, "libraries.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"libraries": rows + EXTRA}, f)
        self.answers, self.asked = {}, []
        self.patch(registry, "PATH", path)
        self.patch(client, "search", self.fake_search)
        self.patch(pc.Http, "_request", mock.Mock(side_effect=AssertionError("a test touched the network")))

    def patch(self, obj, name, value):
        p = mock.patch.object(obj, name, value)
        p.start()
        self.addCleanup(p.stop)

    def fake_search(self, http, lib, query, **kw):
        self.asked.append((lib["id"], kw))
        a = self.answers.get(lib["id"], ([], 0))
        if isinstance(a, Exception):
            raise a
        return a

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ls.main(list(argv))
        self.err = err.getvalue()
        return code, out.getvalue()

    def fails(self, *argv):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as e:
                ls.main(list(argv))
        self.assertEqual(e.exception.code, 2)
        return err.getvalue()

    def ids(self):
        return {i for i, _ in self.asked}


class QueryTest(unittest.TestCase):
    def test_parse(self):
        q = ls.parse_query('Siedlce "księga adresowa" (Radom OR "Nowe Miasto") -Nowak "Jan Kowalski"~5')
        self.assertEqual(q["all"], ["Siedlce"])
        self.assertEqual(q["phrases"], ["księga adresowa"])
        self.assertEqual(q["any"], [["Radom", "Nowe Miasto"]])
        self.assertEqual(q["exclude"], ["Nowak"])
        self.assertEqual(q["near"], [(["Jan", "Kowalski"], 5)])

    def test_or_without_brackets_not_and_errors(self):
        self.assertEqual(ls.parse_query("a OR b c")["any"], [["a", "b"]])
        self.assertEqual(ls.parse_query("a NOT b")["exclude"], ["b"])
        for bad in ("(a OR b", "a OR"):
            with self.assertRaises(ValueError):
                ls.parse_query(bad)

    def test_links_keep_the_name_together(self):
        a = SimpleNamespace(name="Jan Kowalski", place="Radom")
        self.assertEqual(ls.plain_words(a), "Jan Kowalski Radom")
        near = ls.plain_words(a, near=True)
        self.assertEqual(near, '"Jan Kowalski"~3 Radom')
        dl = {"platform": "dlibra6", "url": "https://x.pl/dlibra"}
        self.assertIn("q=%22Jan%20Kowalski%22~3%20Radom", ls.link(dl, near))
        self.assertEqual(ls.link({"platform": "other", "query_url": "https://y.pl/?s={q}"}, near),
                         "https://y.pl/?s=Jan%20Kowalski%20Radom")

    def test_name_forms(self):
        self.assertEqual(ls.client.name_forms("Jan Kowalski"), (["Kowalski", "Kowalskiego"], ["Jan", "Jana"]))
        self.assertEqual(ls.client.name_forms("Anna Kowalska"), (["Kowalska", "Kowalskiej"], ["Anna", "Anny"]))

    def test_name_is_written_for_each_portal(self):
        a = ls.parser().parse_args(["search", "--name", "Jan Kowalski", "--years", "1900-1939"])
        self.assertEqual(ls.build_query(a, "dlibra").near, [(["Jan", "Kowalski"], 3)])
        self.assertEqual(ls.build_query(a, "polona").phrases, ["Jan Kowalski"])
        self.assertIn("Jana Kowalskiego", ls.build_query(a, "ia_texts").any[0])
        self.assertEqual((ls.build_query(a).date_from, ls.build_query(a).date_to), ("1900", "1939"))


class SearchTest(Base):
    def search(self, *argv):
        return self.run_cli("search", "Kowalski", "--portals", "dlibra", *argv)

    def test_lists_answers_and_everything_not_searched(self):
        self.answers = {"jbc": ([hit("jbc")], 12), "pbc": pc.WallError("https://pbc.gda.pl/dlibra", "Verifying Browser")}
        code, out = self.search()
        self.assertEqual(code, 0)
        self.assertRegex(out, r"jbc +12 matches, 1 listed → https://jbc")
        self.assertRegex(out, r"no matches: .*sacz")
        missed = out.split("not searched: ")[1]
        self.assertRegex(missed, r"pbc +bot wall → https://pbc\.gda\.pl/\S+Kowalski")
        self.assertRegex(missed, r"mbc +robots\.txt closes the site → https://mbc")
        self.assertRegex(missed, r"ai +robots\.txt excludes AI agents")
        self.assertRegex(missed, r"tls +TLS certificate error")
        self.assertRegex(missed, r"nac +no script for this site → https://nac\.example/\?s=Kowalski")
        self.assertNotIn("gone", out)

    def test_closed_libraries_are_not_asked_walled_and_moved_ones_are(self):
        self.search()
        self.assertFalse({"mbc", "ai", "tls", "gone", "old", "nac"} & self.ids())
        self.assertLessEqual({"walled", "moved", "jbc"}, self.ids())

    def test_skipped_libraries_are_not_asked(self):
        _, out = self.search("--skip-libraries", "walled")
        self.assertIn("jbc", self.ids())
        self.assertNotIn("walled", self.ids())
        self.assertIn("left out on request: walled", out)
        a = SimpleNamespace(libraries=None, skip_libraries="walled", region=None, content=None, portals=None)
        self.assertEqual(ls.choose(a, "explicit")[1:3], (None, list(ls.DEFAULT_PORTALS)))  # skipping narrows nothing else
        self.assertIn("not all", self.fails("search", "x", "--skip-libraries", "all"))
        self.assertIn("nope", self.fails("search", "x", "--skip-libraries", "nope"))

    def test_robots_ignore_never_overrides_a_broken_certificate(self):
        self.search("--robots", "ignore")
        self.assertLessEqual({"mbc", "ai"}, self.ids())
        self.assertNotIn("tls", self.ids())

    def test_zero_hits_is_not_absence(self):
        code, out = self.search()
        self.assertEqual(code, 0)
        self.assertIn("No hits in the libraries that answered.", out)
        self.assertIn("This is not proof of absence", out)

    def test_nothing_could_run(self):
        code, out = self.search("--libraries", "mbc")
        self.assertEqual((code, self.asked), (1, []))
        self.assertRegex(out, r"mbc +robots\.txt closes the site → https://mbc")
        self.answers = {"jbc": pc.WallError("https://jbc", "Verifying Browser")}
        self.assertEqual(self.search("--libraries", "jbc")[0], 1)

    def test_filters_the_library_cannot_apply(self):
        self.answers = {"jbc": ([], 10495), "pbc": ([], 7),
                        "sacz": ([hit("sacz", total_unfiltered=True, not_checked=["date"])], 90)}
        _, out = self.search("--years", "1900-1939")
        self.assertRegex(out, r"jbc +can't filter by year: only the first 500 of 10495 matches checked, none fits →")
        self.assertRegex(out, r"no matches: .*pbc")
        self.assertIn("90 matches before the filters, 1 listed", out)
        self.assertIn("1 hit(s) give no date or type", out)

    def test_title_filter_checked_on_the_first_hits_only(self):
        path = os.path.join(self.tmp.name, "f.json")
        self.answers = {"bmino": ([], 900), "sacz": ([], None)}
        _, out = self.search("--title", "Dziennik", "--findings", path)
        self.assertRegex(out, r"bmino +can't filter by title: only the first 45 of 900 matches checked, none fits → http")
        self.assertRegex(out, r"no matches: .*sacz")          # dLibra 6 filters by title itself
        with open(path, encoding="utf-8") as f:
            self.assertIn("bmino (can't filter by title", json.load(f)["log"][0]["result"])

    def test_no_count_and_filter_is_not_zero(self):
        self.answers = {"bmino": ([], None)}
        self.assertRegex(self.search("--type", "book")[1], r"bmino +can't filter by type: only the first 45 of its matches")

    def test_libraries_of_little_use_are_counted(self):
        path = os.path.join(self.tmp.name, "f.json")
        _, out = self.search("--findings", path)
        self.assertRegex(out, r"2 more of little use for genealogy, not searched either \(list: .*libraries --by-hand\)")
        self.assertNotIn("bc_little", out)
        with open(path, encoding="utf-8") as f:
            self.assertIn("2 more of little use", json.load(f)["log"][0]["result"])
        self.assertIn("| bc_little |", self.run_cli("libraries", "--by-hand")[1])
        self.assertNotIn("| jbc |", self.run_cli("libraries", "--by-hand")[1])

    def test_missed_without_a_link_is_printed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            ls.print_missed([("nolink", "no address", "")])
        self.assertIn("nolink", out.getvalue().split("\n")[1])

    def test_partly_read_text_is_marked(self):
        self.answers = {"jbc": ([hit("jbc", elementId="7")], 1)}

        def text(http, lib, eid, **kw):
            http.note("only 40 of 90 pages read; ask for the rest with pages=")
            return [{"page": 1, "text": "Kowalski", "url": "u"}]
        self.patch(client, "text", text)
        _, out = self.search("--libraries", "jbc", "--fetch-text", "1", "--texts-dir", self.tmp.name)
        self.assertRegex(out, r"#1 .*only 40 of 90 pages read")

    def test_metadata_only_leaves_polona_out(self):
        polona = pc.load_portals(None)["polona"]
        self.patch(polona, "search", mock.Mock(side_effect=AssertionError("asked for scanned text")))
        _, out = self.run_cli("search", "Kowalski", "--portals", "dlibra,polona", "--metadata-only")
        self.assertRegex(out, r"polona +searches scanned text, not descriptions → https://\S*polona\S*Kowalski")

    def test_explain_shows_the_type_asked(self):
        _, out = self.run_cli("search", "Kowalski", "--portals", "polona,dlibra,ia_texts", "--type", "book", "--explain")
        self.assertIn("== polona (library)", out)
        self.assertNotIn("(newspaper)", out)
        self.assertRegex(out.split("== dlibra")[1], r"type: +book")
        self.assertRegex(out.split("== ia_texts")[1], r"type: +filter not applied here")

    def test_findings_log_names_what_was_not_searched(self):
        path = os.path.join(self.tmp.name, "f.json")
        self.answers = {"jbc": ([hit("jbc")], 12)}
        self.search("--findings", path)
        with open(path, encoding="utf-8") as f:
            entry = json.load(f)["log"][0]
        self.assertIn("jbc 12", entry["params"])
        self.assertRegex(entry["result"], r"1 hits.*not searched: .*mbc \(robots\.txt closes the site\)")
        self.assertIn("https://mbc", entry["next"])

    def test_log_when_only_closed_libraries_were_chosen(self):
        path = os.path.join(self.tmp.name, "f.json")
        self.run_cli("search", "Kowalski", "--libraries", "nac", "--findings", path)
        with open(path, encoding="utf-8") as f:
            entry = json.load(f)["log"][0]
        self.assertIn("nac (no script for this site)", entry["result"])

    def test_options_reach_the_library(self):
        self.search("--libraries", "jbc", "--type", "book,map", "--metadata-only", "--limit", "7")
        kw = dict(self.asked)["jbc"]
        self.assertEqual((set(kw["types"]), kw["fulltext"], kw["limit"]), ({"book", "map"}, False, 7))

    def test_region_and_fbc_providers(self):
        a = ls.parser().parse_args(["search", "Kowalski", "--region", "lubelskie"])
        dl, providers, want, by_hand = ls.choose(a, "explicit")
        self.assertEqual({r["id"] for r in dl}, {"walled", "moved"})
        self.assertEqual((providers, want), (["Moved BC"], ["dlibra", "fbc_index"]))
        self.assertEqual({r["id"] for r, _ in by_hand}, {"tls", "ai", "nac"})

    def test_explain_sends_nothing(self):
        code, out = self.run_cli("search", "--name", "Jan Kowalski", "--explain")
        self.assertEqual((code, self.asked), (0, []))
        self.assertIn('"Jan Kowalski"~3', out)
        self.assertIn("== polona", out)

    def test_name_match_first(self):
        self.answers = {"jbc": ([hit("jbc", "Kronika"), hit("jbc", "Jan Kowalski, rolnik")], 2)}
        _, out = self.run_cli("search", "--name", "Jan Kowalski", "--portals", "dlibra", "--libraries", "jbc")
        self.assertLess(out.index("Jan Kowalski, rolnik"), out.index("Kronika"))

    def test_bad_arguments(self):
        self.assertIn("unknown library", self.fails("search", "x", "--libraries", "nosuch"))
        self.assertIn("unknown type", self.fails("search", "x", "--type", "nosuch"))
        self.assertIn("unknown portal", self.fails("search", "x", "--portals", "nosuch"))
        self.assertIn("no library", self.fails("search", "x", "--region", "nosuch"))
        self.assertIn("give QUERY", self.fails("search"))

    def test_polona_with_and_without_library_mode(self):
        calls, notes = [], []

        def search(http, query, *, years=None, place=None, limit=20, mode=None, q=None, types=None):
            calls.append((mode, types))
            return [mode]
        http = SimpleNamespace(note=notes.append)
        a = ls.parser().parse_args(["search", "Kowalski"])
        for kinds, types, want in ((["newspaper"], [], [("newspaper", None)]),
                                   (["newspaper", "library"], [], [("newspaper", None), ("library", None)]),
                                   (["newspaper", "library"], ["book"], [("library", ["book"])]),
                                   (["newspaper", "library"], ["newspaper"], [("newspaper", None)])):
            calls.clear()
            mod = SimpleNamespace(PORTAL={"id": "polona", "kinds": kinds}, compile_query=None, search=search)
            ls.wrap(mod, a, types, [], None, {}).search(http, "Kowalski")
            self.assertEqual(calls, want)
        self.assertEqual(len(notes), 1)
        self.assertIn("were not searched", notes[0])


class LibrariesTest(Base):
    def test_table_and_json(self):
        code, out = self.run_cli("libraries", "--region", "Lubelskie")
        self.assertEqual(code, 0)
        self.assertIn("5 libraries, 3 open to scripts", out)
        rows = json.loads(self.run_cli("libraries", "jbc", "--json")[1])
        self.assertEqual([r["id"] for r in rows], ["jbc"])
        self.assertEqual(self.run_cli("libraries", "--region", "nosuch")[0], 1)

    def test_help_of_every_subcommand(self):
        for c in ("libraries", "search", "item", "text", "page", "check"):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as e:
                ls.main([c, "--help"])
            self.assertEqual(e.exception.code, 0)


class ObjectTest(Base):
    def setUp(self):
        super().setUp()
        self.copy, self.urls = None, []
        mods = {"ia_texts": SimpleNamespace(MIRRORS={}, find_copy=lambda http, u: self.urls.append(u) or self.copy)}
        self.patch(pc, "load_portals", lambda *_: mods)

    def test_text(self):
        self.patch(client, "text", lambda http, lib, eid, **kw: [{"page": 3, "text": f"{lib['id']} {eid}", "url": "u"}])
        self.assertIn("[scan 3]\njbc 77", self.run_cli("text", "jbc", "77")[1])
        self.assertIn("jbc https://", self.run_cli("text", "https://jbc.bj.uj.edu.pl/dlibra/publication/1/edition/77")[1])
        self.assertIn("no library in the registry has this address", self.fails("text", "https://other.example/1"))
        self.assertIn("give LIBRARY and ID", self.fails("text", "jbc"))

    def test_no_text_layer_is_not_a_negative(self):
        self.patch(client, "text", lambda *a, **k: [])
        code, out = self.run_cli("text", "jbc", "77", "--find", "Kowalski")
        self.assertEqual(code, 0)
        self.assertIn("Not found in this object", out)
        self.assertIn("look at the page pictures", out)

    def test_archive_copy_for_a_closed_library(self):
        self.patch(client, "text", mock.Mock(side_effect=AssertionError("asked a closed library")))
        self.copy = {"title": "Copy", "url": "https://archive.org/details/x", "text_url": "https://archive.org/x_djvu.txt"}
        self.patch(pc.Http, "get_text", lambda self, url, **k: "Nic\n\nJan Kowalski z Lublina\n")
        code, out = self.run_cli("text", "tls", "77", "--find", "Kowalski")
        self.assertEqual(code, 0)
        self.assertIn("read from the Internet Archive's copy https://archive.org/details/x", out)
        self.assertIn("[scan unknown]", out)
        self.assertIn("not read (TLS certificate error)", self.err)

    def test_archive_is_asked_with_the_old_address_too(self):
        code, _ = self.run_cli("text", "tls", "77")
        self.assertEqual(code, 1)
        self.assertIn("http://old.example/dlibra/doccontent?id=77", self.urls)
        self.assertIn("No copy found", self.err)

    def test_wall_while_reading_falls_back(self):
        self.patch(client, "text", mock.Mock(side_effect=pc.WallError("https://jbc", "Verifying Browser")))
        self.assertEqual(self.run_cli("text", "jbc", "77")[0], 1)
        self.assertIn("jbc: not read (bot wall) → https://jbc", self.err)

    def test_item(self):
        it = {"title": "Kalendarz", "date": "1912", "url": "https://jbc/77", "files": [{"url": "u1", "label": "a"}] * 7}
        self.patch(client, "item", lambda *a: it)
        code, out = self.run_cli("item", "jbc", "77", "--files", "2")
        self.assertEqual((code, out.count("file: ")), (0, 2))
        self.assertIn("5 more", out)
        self.assertRegex(out, r"cite: +Kalendarz, 1912, .+, https://jbc/77")
        self.assertEqual(self.run_cli("item", "mbc", "77")[0], 1)


class UnseenTest(Base):
    """Hits that don't show the name: counted, read with --verify, left out of --brief."""

    def setUp(self):
        super().setUp()
        self.answers = {"jbc": ([hit("jbc", "Jan Kowalski, kupiec", elementId="1"), hit("jbc", "Kalendarz", elementId="2"),
                                 hit("jbc", "Rocznik", elementId="3")], 3)}
        self.read = []

        def text(http, lib, eid, find=None, **kw):
            self.read.append((eid, find))
            return [{"page": 12, "text": "kupcy: Kowalski Jan, Radom", "url": "u"}] if eid == "2" else []
        self.patch(client, "text", text)

    def search(self, *argv):
        return self.run_cli("search", "--name", "Jan Kowalski", "--portals", "dlibra", "--libraries", "jbc", *argv)[1]

    def test_unopened_hits_are_always_counted(self):
        path = os.path.join(self.tmp.name, "findings.json")
        out = self.search("--findings", path)
        self.assertIn("2 hit(s) without the name in title or snippet were not opened", out)
        self.assertEqual(self.read, [])
        with open(path, encoding="utf-8") as f:
            self.assertIn("2 hits without the name in title or snippet not opened", json.load(f)["log"][0]["result"])
        self.assertNotIn("not opened", self.search("--metadata-only"))

    def test_verify_reads_only_those_and_says_what_is_there(self):
        out = self.search("--verify", "5")
        self.assertEqual([e for e, _ in self.read], ["2", "3"])
        self.assertIn("Kowalski", self.read[0][1])
        self.assertRegex(out, r"name, p\. 12 \(read\) \| Kalendarz")
        self.assertRegex(out, r"not found in its text \| Rocznik")
        self.assertNotIn("not opened", out)
        self.assertIn("1 hit(s) without the name", self.search("--verify", "1"))

    def test_verify_that_fails_stays_unopened(self):
        self.patch(client, "text", mock.Mock(side_effect=pc.FetchError("https://jbc", "timeout", slow=True)))
        out = self.search("--verify", "5")
        self.assertIn("not read (no answer in time)", out)
        self.assertIn("2 hit(s) without the name", out)

    def test_brief(self):
        md = os.path.join(self.tmp.name, "all.md")
        out = self.search("--brief", "--verify", "1", "--md", md)
        self.assertIn("3 hits, 2 show the name", out)
        self.assertIn("#2 ", out)
        self.assertNotIn("Rocznik", out)
        self.assertIn("1 hit(s) without the name", out)
        with open(md, encoding="utf-8") as f:
            self.assertIn("Rocznik", f.read())
        _, out = self.run_cli("search", "Kowalski", "--portals", "dlibra", "--brief")
        self.assertRegex(out, r"not searched: \d+;.*no script for this site: .*nac")

    def test_words_without_a_name(self):
        _, out = self.run_cli("search", "Kowalski", "--portals", "dlibra", "--libraries", "jbc")
        self.assertIn("2 hit(s) without the words", out)

    def test_certificates_have_their_own_reason(self):
        bad = pc.FetchError("https://x", "certificate error: CERTIFICATE_VERIFY_FAILED")
        self.answers = {"jbc": bad, "pbc": bad}
        _, out = self.run_cli("search", "Kowalski", "--portals", "dlibra")
        self.assertRegex(out, r"jbc +certificate error")
        self.assertEqual(out.count(pc.CERT_HINT), 1)


class BatchTest(Base):
    def batch(self, *lines, extra=()):
        self.tsv, self.out = os.path.join(self.tmp.name, "q.tsv"), os.path.join(self.tmp.name, "out")
        with open(self.tsv, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return self.run_cli("batch", self.tsv, self.out, *extra)

    def summary(self):
        with open(os.path.join(self.out, "summary.tsv"), encoding="utf-8") as f:
            head, *rows = [x.split("\t") for x in f.read().splitlines()]
        return {r[0]: dict(zip(head[1:], r[1:])) for r in rows}

    def test_table_keeps_the_nothing_cases_apart_and_resumes(self):
        self.answers = {"jbc": ([hit("jbc")], 7), "pbc": pc.FetchError("https://pbc", "timeout", slow=True)}
        lines = ["# comment", "a\tKowalski --portals dlibra", 'b\t--name "Anna Nowak" --portals dlibra --libraries jbc']
        code, out = self.batch(*lines)
        self.assertEqual(code, 0)
        s = self.summary()
        self.assertEqual((s["a"]["jbc"], s["a"]["pbc"], s["a"]["sacz"]), ("7", "no answer", "none"))
        self.assertEqual((s["b"]["jbc"], s["b"]["pbc"]), ("7", "not asked"))
        self.assertIn("mbc", out.split("never asked")[1])
        self.assertIn("--retry-failed", out)
        for name in ("a.md", "a.jsonl", "b.md"):
            self.assertTrue(os.path.exists(os.path.join(self.out, name)), name)
        self.asked.clear()
        self.assertIn("2 done before", self.batch(*lines)[1])
        self.assertEqual(self.asked, [])
        self.batch(lines[1], lines[2] + " --years 1900-1910")        # changed line: only that one again
        self.assertEqual(self.ids(), {"jbc"})
        self.asked.clear()
        self.answers["pbc"] = ([], 0)
        self.batch(*lines[:2], extra=["--retry-failed"])
        self.assertIn("pbc", self.ids())
        self.assertEqual(self.summary()["a"]["pbc"], "none")

    def test_library_is_dropped_after_three_failures_and_a_wall_at_once(self):
        self.answers = {"jbc": pc.FetchError("https://jbc", "timeout", slow=True), "pbc": pc.WallError("https://pbc")}
        _, out = self.batch(*(f"q{n}\tKowalski{n} --portals dlibra" for n in range(5)))
        count = [i for i, _ in self.asked].count
        self.assertEqual((count("jbc"), count("pbc"), count("sacz")), (3, 1, 5))
        self.assertIn("jbc is left alone from here on: 3 failures in a row", out)
        s = self.summary()
        self.assertEqual([s[f"q{n}"]["jbc"] for n in range(5)], ["no answer"] * 3 + ["not asked"] * 2)
        with open(os.path.join(self.out, "q4.md"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r"jbc +left alone in this batch")

    def test_a_query_nobody_answered_is_not_finished(self):
        self.answers = {"jbc": pc.FetchError("https://jbc", "timeout", slow=True)}
        lines = [f"q{n}\tx{n} --portals dlibra --libraries jbc" for n in range(4)]
        self.assertEqual(self.batch(*lines)[0], 1)
        self.answers = {}
        self.asked.clear()
        code, out = self.batch(*lines)
        self.assertEqual((code, len(self.asked)), (0, 4))
        self.assertNotIn("done before", out)

    def test_an_unanswered_name_form_is_shown_and_asked_again(self):
        down, sent = [True], []

        def post(http, url, body=None, params=None, headers=None):
            sent.append(params["query"])
            if "Nowak" in params["query"] and down[0]:
                raise pc.FetchError(url, "timeout", slow=True)
            return {"totalElements": 1, "hits": [{"objectId": "7", "contentId": "c", "pageNumber": 0}] * hits[0]}
        self.patch(pc.Http, "post_json", post)
        line = "a\t'(Kowalski OR Nowak) Radom' --portals polona --type newspaper"
        for hits, cell in (([1], "1; rest no answer"), ([0], "part; rest no answer")):
            down[0] = True
            _, out = self.batch(line, extra=["--retry-failed"])
            self.assertEqual(self.summary()["a"]["polona"], cell)
            self.assertIn("partly no answer: polona", out)
            self.assertIn("--retry-failed.", out)
        sent.clear()
        self.batch(line)
        self.assertEqual(sent, [])
        down[0] = False
        self.assertNotIn("--retry-failed.", self.batch(line, extra=["--retry-failed"])[1])
        self.assertEqual((len(sent), self.summary()["a"]["polona"]), (2, "none"))

    def test_own_json_file_is_left_alone_and_connection_options_reach_every_line(self):
        mine = os.path.join(self.tmp.name, "mine.jsonl")
        with open(mine, "w") as f:
            f.write("keep")
        seen, real = [], pc.make_http
        self.patch(pc, "make_http", lambda a: seen.append((a.min_interval, a.patient, a.record)) or real(a))
        self.batch(f"a\tNikt --portals dlibra --libraries jbc --json {mine}",
                   extra=["--min-interval", "2.5", "--patient", "--record", self.tmp.name])
        with open(mine) as f:
            self.assertEqual(f.read(), "keep")
        self.assertEqual(seen, [(2.5, True, self.tmp.name)])

    def test_an_answer_in_between_resets_the_count(self):
        slow, n = pc.FetchError("https://jbc", "timeout", slow=True), []

        def search(http, lib, query, **kw):
            n.append(1)
            if len(n) in (1, 2, 4, 5):
                raise slow
            return [], 0
        self.patch(client, "search", search)
        self.batch(*(f"q{i}\tx{i} --portals dlibra --libraries jbc" for i in range(6)))
        self.assertEqual(len(n), 6)

    def test_bad_lines_stop_it_before_anything_is_asked(self):
        for line, why in (("b", "name<TAB>search"), ("b\t--nope x", "unrecognized"), ("b\tx (a OR b)", "in quotes"), ("a\tx", "used twice"),
                          ("../b\tx", "file name"), ("b\tx --libraries nope", "unknown library"),
                          ('b\t"x', "quotation"), ("b\tx --explain", "--explain"), ("b\t--help", "--help doesn't search")):
            with self.subTest(line):
                path = os.path.join(self.tmp.name, "bad.tsv")
                with open(path, "w", encoding="utf-8") as f:
                    f.write("a\tKowalski\n" + line + "\n")
                err = self.fails("batch", path, os.path.join(self.tmp.name, "out"))
                self.assertIn("line 2", err)
                self.assertIn(why, err)
        self.assertEqual(self.asked, [])

    def test_a_query_polona_cannot_take_is_not_a_failure(self):
        self.patch(ls, "polona_plan", lambda mod, types: [{"mode": "newspaper"}])
        self.batch(*(f"q{n}\t'(a{n} OR b OR c) (d OR e OR f)' --portals polona" for n in range(4)))
        self.assertEqual({r.get("polona", "not asked") for r in self.summary().values()}, {"not asked"})


class CheckTest(Base):
    def test_several_ids(self):
        _, out = self.run_cli("check", "jbc,pbc", "walled")
        self.assertEqual(self.ids(), {"jbc", "pbc", "walled"})
        self.assertIn("3 checked", out)
        self.assertEqual(self.run_cli("libraries", "jbc", "pbc")[1].count("\n| "), 2 + 1 - 1)

    def test_differences_and_closed(self):
        self.answers = {"jbc": pc.FetchError("https://jbc", "HTTP 500", status=500), "walled": ([], 3)}
        self.patch(client, "_get_text", lambda http, url, *a, **k: "page")
        code, out = self.run_cli("check", "--all")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"DIFFERS jbc +registry: ok; now: unreachable \(HTTP 500\)")
        self.assertRegex(out, r"DIFFERS walled +registry: wall; now: ok \(search works, Kowalski: 3\)")
        self.assertNotRegex(out, r"DIFFERS pbc ")
        self.assertRegex(out, r"not asked \(robots\.txt\): ai, mbc")
        self.assertFalse({"ai", "mbc", "old"} & self.ids())

    def test_named_closed_library(self):
        code, out = self.run_cli("check", "mbc")
        self.assertEqual((code, self.asked), (1, []))
        self.assertIn("mbc: not asked", out)


class FixesTest(Base):
    def test_moved_and_walled_rows_are_usable(self):
        rows = {r["id"]: registry.is_usable(r) for r in registry.load()}
        self.assertEqual([rows[i] for i in ("moved", "walled", "tls", "ai", "mbc", "gone")],
                         [True, True, False, False, False, False])

    def test_years_in_a_title(self):
        ok = client._date_ok
        self.assertFalse(ok("", "Gazeta Codzienna. 1995, nr 143 (1830)", "1900", "1939"))
        self.assertTrue(ok("", "Amtsblatt (1890-1950)", "1900", "1939"))
        self.assertTrue(ok("", "Gazeta Kielecka, 1911, R.42, nr 29", "1900", "1939"))
        self.assertIsNone(ok("", "Gazeta", "1900", "1939"))


if __name__ == "__main__":
    unittest.main()
