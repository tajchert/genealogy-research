"""Reading one object: partial reads, Polona links, page pictures. Made-up answers only, no network."""
import contextlib
import io
import json
import os
import struct
import tempfile
import unittest
import urllib.request
import urllib.response
import zipfile
import zlib
from email.message import Message
from unittest import mock

from harness import FIXTURES
from test_dlibra_client import LIB, Fake
import dlibra_client as d
import library_search as ls
import object_pages as op
import portal_common as pc
import registry

OID = "11111111-2222-3333-4444-555555555555"
OTHER = "99999999-2222-3333-4444-555555555555"
LINK = f"https://polona.pl/item-view/{OID}"


def png(w, h=10):
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", w, h) + b"\x08\x00\x00\x00\x00"


def jpg(w, h):
    return b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x11\x08" + struct.pack(">HH", h, w) + b"\x03" + b"\0" * 12


def djvu(*chunks):
    body = b"DJVU" + b"".join(n + struct.pack(">I", len(b)) + b + b"\0" * (len(b) & 1) for n, b in chunks)
    return b"AT&TFORM" + struct.pack(">I", len(body)) + body


def manifest(n, version=3):
    if version == 3:
        return {"label": {"pl": ["Spis abonentów"]}, "metadata": [{"label": {"pl": ["Data powstania"]}, "value": {"pl": ["1930"]}}],
                "items": [{"label": {"none": [str(i)]}, "items": [{"items": [{"body": {
                    "id": f"https://polona.pl/iiif/3/p{i}/full/max/0/default.jpg", "width": 3000}}]}]} for i in range(1, n + 1)]}
    return {"label": "Spis abonentów", "sequences": [{"canvases": [{"label": str(i), "images": [{"resource": {
        "@id": f"https://polona.pl/iiif/p{i}/full/200,/0/default.jpg",
        "service": {"@id": f"https://polona.pl/iiif/p{i}"}}}]} for i in range(1, n + 1)]}]}


class Polona:
    """Answers of a Polona with one object: {scan: text}."""

    def __init__(self, texts, pages=None, version=3, total=None, broken=()):
        self.texts, self.pages, self.version = texts, pages or max(texts, default=1), version
        self.total, self.broken, self.queries = total, broken, []

    def __call__(self, kind, url, arg):
        if kind == "post":
            q = url.rsplit("?", 1)[-1] if "?" in url else self.query
            self.queries.append(q)
            hits = [{"objectId": OID, "pageNumber": n - 1, "contentId": f"c{n}", "highlights": []}
                    for n, t in self.texts.items() if q == "*" or q in t]
            other = {"objectId": OTHER, "pageNumber": 6, "contentId": "x", "highlights": [f"<em>{q}</em>"]}
            return {"hits": hits + [other], "totalElements": self.total or len(hits) + 1}
        if kind == "bytes":
            return jpg(3000, 4000)
        n = int(url.rsplit("/c", 1)[1])
        if n in self.broken:
            raise pc.FetchError(url, "HTTP 500", status=500)
        return self.texts[n]


class PolonaHttp(Fake):
    def get_json(self, url, params=None, headers=None):
        self.calls.append(("json", url, params))
        return manifest(self.answer.pages, self.answer.version)

    def post_json(self, url, json_body=None, params=None, headers=None):
        self.answer.query = params["query"]
        return super().post_json(url, json_body)


class FindTest(unittest.TestCase):
    def test_find_query(self):
        for find, want in (("Kowalski", "Kowalski"), ("Kowalski|Nowak", "Kowalski OR Nowak"),
                           (["Kowalski", "Nowak"], "Kowalski OR Nowak"), (["Jan Kowalski|Nowak"], "(Jan Kowalski) OR Nowak"),
                           (['"Jan Kowalski"', "Nowak"], '"Jan Kowalski" OR Nowak'), (["", "|"], ""), (None, "")):
            self.assertEqual(d.find_query(find), want, find)

    def test_each_alternative_is_tried_with_gaps(self):
        pages = {1: "Kowalski Jan", 2: "W i ś n i e w s k i  Jan", 3: "Wójcik"}
        self.assertEqual([n for n, _ in d.find_passages(pages, "Kowalski|Wiśniewski")], [1, 2])
        self.assertEqual([n for n, _ in d.find_passages(pages, ["Zieliński", "Wiśniewski"])], [2])
        self.assertEqual(d.find_passages(pages, "Zieliński|Mazur"), [])

    def test_spans(self):
        self.assertEqual(d.spans([7, 1, 2, 3]), "1-3,7")


class PartialReadTest(unittest.TestCase):
    def read(self, texts, broken=(), **kw):
        """d.text on an object with one DjVu file a page."""
        self.http = Fake(lambda *a: b"")
        self.asked = []

        def download(http, url, max_mb=d.MAX_MB):
            n = int(url[1:])
            self.asked.append(n)
            if n in broken:
                raise pc.FetchError(url, "HTTP 500", status=500)
            return str(n).encode()
        with mock.patch.object(d, "_text_files", return_value=[[f"p{n}" for n in range(1, len(texts) + 1)]]), \
                mock.patch.object(d, "_download", download), \
                mock.patch.object(d, "djvu_pages", lambda data, url: [texts[int(data) - 1]]):
            return d.text(self.http, LIB["sacz"], 5, **kw)

    def test_limit_and_how_to_go_on(self):
        got = self.read(["x"] * 7, find="Kowalski", max_pages=3)
        self.assertEqual((got, self.asked), ([], [1, 2, 3]))
        self.assertIn("Searched pages 1-3 of 7 only", got.gap())
        self.assertIn("Next: --pages 4-6 (all 4 left: --max-pages 4 --pages 4-7)", got.gap())
        self.assertEqual(self.read(["x"] * 7, find="Kowalski", max_pages=7).gap(), "")

    def test_a_failed_page_keeps_the_others(self):
        got = self.read(["a", "b", "c", "d"], broken=[2])
        self.assertEqual([p["page"] for p in got], [1, 3, 4])
        self.assertIn("Could not be read: 2.", got.gap())

    def test_two_failures_in_a_row_end_the_run(self):
        got = self.read(["a"] * 9, broken=[2, 4, 5, 6])
        self.assertEqual((self.asked, got.failed, got.unread), ([1, 2, 3, 4, 5], [2, 4, 5], [6, 7, 8, 9]))
        with self.assertRaises(pc.FetchError):
            self.read(["a"] * 3, broken=[1, 2, 3])


class FilesTest(unittest.TestCase):
    def test_publication_link(self):
        def page(*ids):
            return Fake(lambda k, u, p: "".join(f'<a href="/dlibra/publication/12/edition/{i}">' for i in ids))
        url = "https://sbc.nowysacz.pl/dlibra/publication/12"
        self.assertEqual(d.resolve(page(34, 34), LIB["sacz"], url), "34")
        with self.assertRaisesRegex(pc.FetchError, "2 editions: use one of the ids 34, 35"):
            d.resolve(page(35, 34), LIB["sacz"], url)
        with self.assertRaisesRegex(pc.FetchError, "no editions"):
            d.resolve(page(), LIB["sacz"], url)
        none = page()
        self.assertEqual(d.resolve(none, LIB["sacz"], url + "/edition/56"), "56")
        self.assertEqual(none.calls, [])

    def test_routes_closed_by_robots_are_never_asked(self):
        http = Fake(lambda *a: b"%PDF-")
        for route in ("download", "download/", "zip", "zip/x.zip"):
            with self.assertRaisesRegex(pc.FetchError, "robots"):
                d._download(http, f"https://sbc.nowysacz.pl/Content/5/{route}")
        self.assertEqual(http.calls, [])
        self.assertEqual(d._download(http, "https://sbc.nowysacz.pl/Content/5/zipser_1900.pdf"), b"%PDF-")

    def test_a_redirect_to_a_closed_route_is_not_followed(self):
        asked = []

        class Site(urllib.request.BaseHandler):
            handler_order = 1

            def https_open(self, req):
                asked.append(req.full_url)
                h = Message()
                h["Location"] = {"https://x.example/Content/5/": "/Content/5/download/",
                                 "https://x.example/Content/6/": "/Content/6/a.pdf"}.get(req.full_url, "")
                r = urllib.response.addinfourl(io.BytesIO(b"%PDF-"), h, req.full_url, 302 if h["Location"] else 200)
                r.msg = "x"
                return r
        for ask in (d._download, d._open):
            asked.clear()
            http = pc.Http(min_interval=0, retries=0)
            http._robots_check = lambda url: None
            http._opener.add_handler(Site())
            with self.assertRaisesRegex(pc.FetchError, "robots.txt closes"):
                ask(http, "https://x.example/Content/5/")
            self.assertEqual(asked, ["https://x.example/Content/5/"])
            ask(http, "https://x.example/Content/6/")
            self.assertEqual(asked[1:], ["https://x.example/Content/6/", "https://x.example/Content/6/a.pdf"])

    def test_too_large(self):
        http = Fake(lambda *a: b"")
        http.get_bytes = mock.Mock(side_effect=pc.FetchError("u", "file larger than 5000000 bytes"))
        with self.assertRaisesRegex(pc.FetchError, "larger than 5 MB: run again with --max-mb 200"):
            d._download(http, "https://x/a.pdf", 5)
        self.assertEqual(http.get_bytes.call_args[1]["max_bytes"], 5_000_000)

    def test_files_are_kept_on_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            http = Fake(lambda *a: b"%PDF-1.4")
            http.cache_dir = tmp
            for _ in range(2):
                self.assertEqual(d._download(http, "https://x/a.pdf"), b"%PDF-1.4")
            self.assertEqual(len(http.calls), 1)
            http.cache_dir = None
            d._download(http, "https://x/a.pdf")
            self.assertEqual(len(http.calls), 2)

    def test_zip(self):
        def pack(**files):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                for n, data in files.items():
                    z.writestr(n.replace("_", "."), data)
            return b.getvalue()
        data = pack(p10_pdf=b"%PDF-c", p2_pdf=b"%PDF-b", note_txt=b"x")
        self.assertEqual([n for n, _ in d._unzip(data)], ["p2.pdf", "p10.pdf"])
        with mock.patch.object(d, "_download", return_value=data), \
                mock.patch.object(d, "pdf_pages", lambda f, u: [f.decode(), "z"]):
            got = d._file_pages(None, "u", None)
        self.assertEqual((got, got.total), ({1: "%PDF-b", 2: "z", 3: "%PDF-c", 4: "z"}, 4))
        with self.assertRaisesRegex(d.ToolMissing, "no PDF or DjVu"):
            d._unzip(pack(note_txt=b"x"))
        with self.assertRaisesRegex(pc.FetchError, "could not be opened"):
            d._unzip(b"PK\x03\x04broken")
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("a.pdf", b"%PDF-" + bytes(range(256)) * 20)
        bad = bytearray(b.getvalue())
        bad[35:60] = b"\xff" * 25                    # the packed data after the 30-byte header and the name
        with self.assertRaisesRegex(pc.FetchError, "could not be opened"):
            d._unzip(bytes(bad))

    def test_restricted(self):
        self.assertFalse(d.restricted({}) or d.restricted({"access": "AVAILABLE"}))
        with mock.patch.object(d, "_item7", return_value={"access": "LIMITED", "files": []}), \
                self.assertRaisesRegex(pc.FetchError, "access restricted by the library"):
            d._text_files(None, LIB["pbc"], "5", None)


class PolonaTest(unittest.TestCase):
    def test_link(self):
        self.assertEqual(op.polona_id(LINK + "?page=6"), (OID, 7))              # Polona counts from 0
        self.assertEqual(op.polona_id(LINK), (OID, None))
        self.assertIsNone(op.polona_id("https://jbc.bj.uj.edu.pl/dlibra/publication/1/edition/2"))
        self.assertIsNone(op.polona_id(f"https://polona.pl.evil.example/item-view/{OID}"))
        with self.assertRaises(ValueError):
            op.polona_id("https://polona.pl/")
        self.assertEqual(op.polona_url(OID, 7), LINK + "?page=6")

    def test_both_manifest_forms(self):
        for version, image in ((3, "https://polona.pl/iiif/3/p2/full/max/0/default.jpg"),
                               (2, "https://polona.pl/iiif/p2/full/max/0/default.jpg")):
            m = op.polona_manifest(PolonaHttp(Polona({1: ""}, 3, version)), OID)
            self.assertEqual((m["title"], len(m["pages"]), m["pages"][1]["label"], m["pages"][1]["image"]),
                             ("Spis abonentów", 3, "2", image))

    def test_find(self):
        site = Polona({3: "Kowalski Jan, szewc", 5: "Nowak Anna", 6: "Wójcik"}, 9)
        got = op.polona_text(PolonaHttp(site), OID, find="Kowalski|Nowak")
        self.assertEqual([(p["page"], p["text"], p["url"]) for p in got],
                         [(3, "Kowalski Jan, szewc", LINK + "?page=2"), (5, "Nowak Anna", LINK + "?page=4")])
        self.assertEqual((site.queries, got.gap()), (["Kowalski", "Nowak"], ""))

    def test_nothing_found_needs_text_to_search(self):
        got = op.polona_text(PolonaHttp(Polona({3: "Nowak"}, 9)), OID, find="Kowalski")
        self.assertEqual((got, got.gap()), ([], ""))
        with self.assertRaisesRegex(pc.FetchError, "does not have this object"):
            op.polona_text(PolonaHttp(Polona({}, 9)), OID, find="Kowalski")
        got = op.polona_text(PolonaHttp(Polona({3: "Nowak"}, 9, total=99999)), OID, find="Kowalski")
        self.assertIn("NOT a negative", got.gap())

    def test_partial(self):
        texts = {n: f"Kowalski {n}" for n in range(1, 8)}
        got = op.polona_text(PolonaHttp(Polona(texts)), OID, find="Kowalski", max_pages=2)
        self.assertEqual([p["page"] for p in got], [1, 2])
        self.assertIn("The words are on pages 1-7; read here: 1-2. Next: --pages 3-4", got.gap())
        got = op.polona_text(PolonaHttp(Polona(texts, broken=[2])), OID, pages="1-3")
        self.assertEqual([p["page"] for p in got], [1, 3])
        self.assertIn("Could not be read: 2", got.gap())
        got = op.polona_text(PolonaHttp(Polona({1: "a"}, 5)), OID, pages="1-2")
        self.assertIn("No text on scan(s) 2", got.gap())

    def test_pages_the_object_does_not_have(self):
        site = Polona({n: "Kowalski" for n in range(1, 11)})
        for kw in ({}, {"find": "Kowalski"}):
            got = op.polona_text(PolonaHttp(site), OID, pages="500", **kw)
            self.assertEqual((got, got.total), ([], 10))

    def test_images(self):
        http = PolonaHttp(Polona({1: ""}, 3))
        got = op.polona_images(http, OID, [2, 9])
        self.assertEqual((got[0]["size"], got[0]["label"], got[0]["ext"]), ((3000, 4000), "2", "jpg"))
        self.assertEqual(got[1], {"page": 9, "error": "the object has 3 scans"})
        self.assertEqual([u for k, u, _ in http.calls if k == "bytes"], ["https://polona.pl/iiif/3/p2/full/max/0/default.jpg"])


class PictureTest(unittest.TestCase):
    def test_sizes(self):
        tiff = b"II*\0" + struct.pack("<IH", 8, 2) + struct.pack("<HHIHH", 256, 3, 1, 640, 0) + struct.pack("<HHII", 257, 4, 1, 480)
        for data, want in ((png(1200, 900), (1200, 900)), (jpg(800, 600), (800, 600)), (tiff, (640, 480)), (b"GIF89a", None),
                           (b"\xff\xd8\xff", None)):
            self.assertEqual(op.image_size(data), want)

    def test_ppm_to_png(self):
        for pix, colour, row in ((bytes([5, 5, 5, 9, 9, 9]), 0, b"\0\x05\x09"), (bytes(range(6)), 2, b"\0" + bytes(range(6)))):
            out = op.ppm_to_png(b"P6\n2 1\n255\n" + pix)
            self.assertEqual((op.image_size(out), out[25]), ((2, 1), colour))
            n = struct.unpack(">I", out[33:37])[0]
            self.assertEqual(zlib.decompress(out[41:41 + n]), row)
        with self.assertRaises(ValueError):
            op.ppm_to_png(b"")

    def test_shared_parts_stay_in_the_folder(self):
        page = djvu((b"INFO", b"i" * 10), (b"INCL", b"dict.iff"), (b"INCL", b"../evil"), (b"INCL", b"/etc/x"), (b"Sjbz", b"a"))
        self.assertEqual(op._shared_parts(page), ["dict.iff"])
        many = djvu(*[(b"INCL", b"d%d" % n) for n in range(3000)])
        self.assertLessEqual(len(op._shared_parts(many)), 4)

    def test_a_fetched_file_is_never_taken_for_the_drawn_page(self):
        page = djvu(*[(b"INCL", n) for n in (b"page-drawn.ppm", b"page.ppm")])
        http = Fake(lambda *a: b"P6\n1 1\n255\nabc")
        with mock.patch.object(op, "_call", return_value=""), mock.patch.object(op.shutil, "which", return_value="/x"), \
                self.assertRaisesRegex(pc.FetchError, "could not draw"):
            op.djvu_picture(http, page, 1, "https://x/p1.djvu", own_file=True)
        self.assertEqual(len(http.calls), 2)

    def test_huge_pages_are_not_drawn(self):
        cmds = []

        def call(cmd):
            cmds.append(cmd[0])
            return "Page    3 size: 14400 x 14400 pts (rotated 0 degrees)\n"
        with mock.patch.object(op, "_call", call), mock.patch.object(op.shutil, "which", return_value="/x"):
            with self.assertRaisesRegex(pc.FetchError, "too large to draw: try a lower --dpi"):
                op.pdf_picture("a.pdf", 3, "u")
            with self.assertRaisesRegex(pc.FetchError, "too large to draw"):
                op.djvu_picture(None, djvu((b"INFO", b"\xff\xff\xff\xff" + b"i" * 6)), 1, "u")
        self.assertEqual(cmds, ["pdfinfo"])
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"12345")
            f.flush()
            self.assertEqual(op._drawn("u", f.name, 5), b"12345")
            with self.assertRaisesRegex(pc.FetchError, "too large to read"):
                op._drawn("u", f.name, 4)

    def test_missing_tool_is_named_before_the_download(self):
        http = Fake(mock.Mock(side_effect=AssertionError("downloaded")))
        for ext, tool in (("pdf", "install poppler"), ("djvu", "install djvulibre")):
            with mock.patch.object(op.shutil, "which", return_value=None), \
                    mock.patch.object(d, "_text_files", return_value=[f"https://x/a.{ext}"]), \
                    self.assertRaisesRegex(d.ToolMissing, tool):
                op.dlibra_images(http, LIB["sacz"], "5", [1])

    def test_page_files_and_failures(self):
        def answer(kind, url, arg):
            if "p2" in url:
                raise pc.FetchError(url, "HTTP 500", status=500)
            return jpg(2000, 3000)
        http = Fake(answer)
        with mock.patch.object(d, "_text_files", return_value=[[f"https://x/p{n}.jpg" for n in (1, 2, 3)]]):
            got = op.dlibra_images(http, LIB["sacz"], "5", [1, 2, 3, 4])
        self.assertEqual([p.get("error") for p in got], [None, "HTTP 500", None, "the object has 3 scans"])

    def test_pdf_page(self):
        cmds = []

        def call(cmd):
            cmds.append(cmd)
            if cmd[0] == "pdfinfo":
                return "Pages:          4\n"
            if cmd[0] == "pdfimages":
                return "head\n----\n 3 0 image 600 900 rgb\n 3 1 mask 2400 3600 -\n"
            with open(cmd[-1] + "-3.png", "wb") as f:
                f.write(png(2480, 3508))
            return ""
        with mock.patch.object(op, "_call", call), mock.patch.object(op.shutil, "which", return_value="/x"):
            got = op._from_file(None, [b"%PDF-"], 3, "u", "link", 60, 300)
            self.assertEqual((got["size"], got["scan_width"]), ((2480, 3508), 2400))
            self.assertEqual(op._from_file(None, [b"%PDF-", b"%PDF-"], 9, "u", "link", 60, 300)["error"], "the object has 8 scans")
        self.assertIn(["pdftoppm", "-r", "300", "-f", "3", "-l", "3", "-png"], [c[:8] for c in cmds])


class CommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for obj, name, value in ((registry, "PATH", os.path.join(FIXTURES, "dlibra_registry.json")),
                                 (pc.Http, "_request", mock.Mock(side_effect=AssertionError("a test touched the network")))):
            self.patch(obj, name, value)

    def patch(self, obj, name, value):
        p = mock.patch.object(obj, name, value)
        p.start()
        self.addCleanup(p.stop)

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ls.main([*argv, "--no-cache"])
        self.err = err.getvalue()
        return code, out.getvalue()

    def fails(self, *argv):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            ls.main(list(argv))
        return err.getvalue()

    def path(self, *names):
        return os.path.join(self.tmp.name, *names)

    def test_partial_text_is_not_a_negative(self):
        def text(*a, **kw):
            p = d.Pages()
            p.searched, p.total, p.unread, p.limit = list(range(1, 41)), 90, list(range(41, 91)), 40
            return p
        self.patch(d, "text", text)
        code, out = self.run_cli("text", "jbc", "77", "--find", "Kowalski")
        self.assertIn("Searched pages 1-40 of 90 only", out)
        self.assertNotIn("Not found in this object", out)
        self.run_cli("text", "jbc", "77", "--find", "Kowalski", "--out", self.path("t.txt"))
        with open(self.path("t.txt"), encoding="utf-8") as f:
            saved = f.read()
        self.assertIn("Searched pages 1-40 of 90 only", saved)
        self.assertNotIn("Not found in this object", saved)

    def test_text_options_reach_the_client(self):
        seen = {}
        self.patch(d, "text", lambda http, lib, eid, **kw: seen.update(kw) or d.Pages())
        self.run_cli("text", "jbc", "77", "--find", "Kowalski", "--find", "Nowak|Mazur", "--max-pages", "90", "--max-mb", "150")
        self.assertEqual((seen["find"], seen["max_pages"], seen["max_mb"]), ("Kowalski OR Nowak OR Mazur", 90, 150))
        self.assertIn("start at 1", self.fails("text", "jbc", "77", "--max-pages", "0"))

    def test_scan_outside_the_object(self):
        def text(*a, **kw):
            p = d.Pages()
            p.total = 10
            return p
        self.patch(d, "text", text)
        out = self.run_cli("text", "jbc", "77", "--pages", "90")[1]
        self.assertIn("No scan 90: the object has 10.", out)
        self.assertNotIn("negative", out)

        p = d.Pages()
        p.total, p.searched = 7, [6, 7]
        self.patch(d, "text", lambda *a, **kw: p)
        out = self.run_cli("text", "jbc", "77", "--pages", "6-9", "--find", "Kowalski")[1]
        self.assertIn("No scan 8-9: the object has 7.", out)
        self.assertIn("Not found on scan(s) 6-7 (of 7).", out)

    def test_polona_word_on_another_scan(self):
        site = Polona({n: "Kowalski" if n == 9 else "Nowak" for n in range(1, 11)})
        text = op.polona_text
        self.patch(op, "polona_text", lambda http, oid, **kw: text(PolonaHttp(site), oid, **kw))
        out = self.run_cli("text", LINK, "--find", "Kowalski", "--pages", "3-5")[1]
        self.assertIn("Not found on scan(s) 3-5 (of 10).", out)
        self.assertNotIn("No scan", out)
        self.assertIn("No scan 500: the object has 10.", self.run_cli("text", LINK, "--pages", "500")[1])
        self.assertIn("can't combine", self.fails("text", LINK, "--find", "(a|b) c", "--no-cache"))

    def test_bad_page_numbers_are_usage_errors(self):
        for pages in ("abc", "5-3", "0"):
            for cmd in (("page", LINK, pages), ("page", "jbc", "77", pages), ("text", LINK, "--pages", pages),
                        ("text", "jbc", "77", "--pages", pages)):
                self.assertIn("bad pages", self.fails(*cmd, "--no-cache"), cmd)

    def test_polona_link_stays_with_polona(self):
        for name in ("text", "item"):
            self.patch(d, name, mock.Mock(side_effect=AssertionError("dLibra code asked")))
        self.patch(ls, "archive_copy", mock.Mock(side_effect=AssertionError("Archive asked")))
        seen = {}
        self.patch(op, "polona_text", lambda http, oid, **kw: seen.update(kw, oid=oid) or d.Pages(
            [{"page": 7, "text": "Kowalski", "url": "u"}]))
        self.assertIn("[scan 7]\nKowalski", self.run_cli("text", LINK + "?page=6")[1])
        self.assertEqual((seen["oid"], seen["pages"]), (OID, "7"))
        self.patch(op, "polona_text", mock.Mock(side_effect=pc.FetchError(LINK, "HTTP 500", status=500)))
        self.assertEqual(self.run_cli("text", LINK, "--find", "Kowalski")[0], 1)
        self.assertIn("give the link", self.fails("text", "polona", "123"))

    def test_several_items(self):
        self.patch(d, "item", lambda http, lib, eid: {"title": f"T {eid[-2:]}", "date": "1912", "url": "u", "files": [],
                                                      "access": "LIMITED" if eid.endswith("78") else "AVAILABLE"})
        a, b = (f"https://jbc.bj.uj.edu.pl/dlibra/publication/1/edition/{n}" for n in (77, 78))
        code, out = self.run_cli("item", a, b)
        self.assertEqual((code, out.count("title: "), out.count("limited by the library")), (0, 2, 1))
        self.assertEqual([x["title"] for x in json.loads(self.run_cli("item", "jbc", "77", "78", "--json")[1])], ["T 77", "T 78"])
        self.assertEqual(json.loads(self.run_cli("item", "jbc", "77", "--json")[1])["title"], "T 77")
        self.assertIn("give LIBRARY and ID", self.fails("item", "jbc"))
        self.patch(op, "polona_item", lambda http, oid: {"title": oid, "date": "", "url": "u", "files": []})
        self.assertIn(OID, self.run_cli("item", "polona", OID)[1])

    def pictures(self, width=3000, scan_width=None):
        self.patch(op, "polona_images", lambda http, oid, nums, mb: [
            {"page": n, "data": b"img", "ext": "jpg", "size": (width, 4000), "scan_width": scan_width, "label": "5", "url": "u"}
            for n in nums])

    def test_page_saves_files(self):
        self.pictures()
        folder = self.path("scans")
        code, out = self.run_cli("page", LINK, "7-8", "--out", folder)
        self.assertEqual((code, sorted(os.listdir(folder))), (0, [f"polona-{OID}-scan-0007.jpg", f"polona-{OID}-scan-0008.jpg"]))
        self.assertIn("3000 x 4000 px, scan 7, printed page 5", out)
        self.assertNotIn("WARNING", out)
        self.run_cli("page", LINK + "?page=6", "--out", self.path("one.png"))
        self.assertTrue(os.path.exists(self.path("one.jpg")))                   # the name says what the file is

    def test_page_warns_about_small_pictures(self):
        self.pictures(600)
        self.assertIn("WARNING: only 600 px", self.run_cli("page", LINK, "1", "--out", self.path("a"))[1])
        self.pictures(2480, 700)                    # drawn large from a small scan
        self.assertIn("WARNING: only 700 px", self.run_cli("page", LINK, "1", "--out", self.path("a"))[1])

    def test_page_refuses(self):
        self.patch(op, "dlibra_images", mock.Mock(side_effect=AssertionError("asked a closed library")))
        code, out = self.run_cli("page", "mbc", "77", "1")
        self.assertEqual(code, 1)
        self.assertIn("mbc: not asked", out)
        self.assertIn("which page?", self.fails("page", LINK))
        self.assertIn("at most 20", self.fails("page", LINK, "1-21"))
        self.assertIn("give a folder", self.fails("page", LINK, "1-2", "--out", "x.png"))
        self.assertIn("start at 1", self.fails("page", LINK, "0"))


if __name__ == "__main__":
    unittest.main()
