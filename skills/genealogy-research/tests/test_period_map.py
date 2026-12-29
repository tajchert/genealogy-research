"""Offline tests for period_map.py."""
import contextlib
import io
import json
import os
import random
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import period_map as m  # noqa: E402

JPEG = b"\xff\xd8 not a real picture \xff\xd9"
PLACES = [("*Żelazowa Wola", 52.258, 20.313), ("Brochów", 52.319, 20.270), ("Sochaczew", 52.229, 20.238), ("Łowicz", 52.107, 19.945)]


def boxes(svg):
    return [tuple(map(float, r)) for r in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx', svg)]


class Frame(unittest.TestCase):
    def test_true_proportions_and_all_places_inside(self):
        box, height = m.frame(PLACES, 160)
        k = m.math.cos(m.math.radians((box[1] + box[3]) / 2))
        self.assertAlmostEqual((box[2] - box[0]) * k / (box[3] - box[1]), 160 / height, places=2)
        for _, lat, lon in PLACES:
            self.assertTrue(box[1] < lat < box[3] and box[0] < lon < box[2])

    def test_fixed_height_and_single_place(self):
        box, height = m.frame(PLACES[:1], 120, 90)
        self.assertEqual(height, 90)
        self.assertGreater((box[3] - box[1]) * m.KM, 4)

    def test_request_has_longitude_first(self):
        url = m.request_url("chrzanowski", (19.5, 52, 20.5, 52.5), 160, 100, 300)
        self.assertIn("bbox=19.500000%2C52.000000%2C20.500000%2C52.500000&width=1890&height=1181", url)

    def test_warnings(self):
        whole = m.frame([("A", 54, 18.6), ("B", 50, 22)], 160)
        self.assertIn("can't be read", " ".join(m.warnings("wig100", *whole)))
        outside = m.frame([("A", 50, 20), ("B", 50.1, 20.1)], 160)
        self.assertIn("blank", " ".join(m.warnings("gaul", *outside)))
        near = m.frame(PLACES, 160)
        self.assertEqual(m.warnings("chrzanowski", *near), [])


class Render(unittest.TestCase):
    def test_labels_inside_and_apart(self):
        box, height = m.frame(PLACES, 160)
        svg = m.render(PLACES, box, 160, height, JPEG)
        ET.fromstring(svg)
        plates = boxes(svg)
        self.assertEqual(len(plates), 4)
        rects = [(x, y, x + w, y + h) for x, y, w, h in plates]
        for i, a in enumerate(rects):
            self.assertTrue(a[0] >= 1 and a[1] >= 1 and a[2] <= 159.01 and a[3] <= height - .99)
            self.assertFalse(any(m.overlaps(a, b) for b in rects[i + 1:]))

    def test_pin_moves_marker_and_names_are_escaped(self):
        box, height = m.frame([("A & B", 52, 20)], 160, 100)
        svg = m.render([("A & B", 52, 20)], box, 160, height, JPEG, {"A & B": (30, 40)})
        self.assertIn('cx="30.00" cy="40.00"', svg)
        self.assertIn("A &amp; B", svg)
        with self.assertRaises(ValueError):
            m.render([("A", 52, 20)], box, 160, height, JPEG, {"A": (300, 40)})


class Command(unittest.TestCase):
    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = m.main(list(args))
        return code, out.getvalue()

    def test_layers_at_a_point(self):
        text = self.run_main("--layers", "--at", "49.84,24.03")[1]
        self.assertIn("chrzanowski", text)
        self.assertNotIn("gaul", text)

    def test_sheet_is_downloaded_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            svg, tsv = os.path.join(tmp, "map.svg"), os.path.join(tmp, "places.tsv")
            with open(tsv, "w", encoding="utf-8") as f:
                f.write("# name\tlat\tlon\n" + "".join("\t".join(map(str, p)) + "\n" for p in PLACES))
            args = ("--layer", "chrzanowski", "--places", tsv, "--out", svg)
            with mock.patch.object(m, "download", return_value=JPEG) as get:
                self.run_main(*args)
                self.run_main(*args, "--pin", "Brochów=82,16")
                self.assertEqual(get.call_count, 1)
                self.run_main(*args, "--width", "120")
                self.assertEqual(get.call_count, 2)
            with open(svg + ".json", encoding="utf-8") as f:
                note = json.load(f)
            self.assertEqual((note["years"], note["credit"]), ("1859", m.CREDIT))

    def test_mistakes_stop_before_any_request(self):
        for extra in (("--pin", "Nowhere=1,2"), ("--place", "Brochów=52,20"), ("--width", "10")):
            with mock.patch.object(m, "download") as get, self.assertRaises(SystemExit):
                self.run_main("--layer", "tkkp", "--out", "x.svg", "--place", "Brochów=52.319,20.270", *extra)
            get.assert_not_called()

    def stops(self, *args, download=JPEG):
        """The message of a run that must fail, and the number of map requests it made."""
        err = io.StringIO()
        with mock.patch.object(m, "download", return_value=download) as get, contextlib.redirect_stderr(err), \
                contextlib.redirect_stdout(err), self.assertRaises(SystemExit) as e:
            m.main(list(args))
        return f"{e.exception} {err.getvalue()}", get.call_count

    def test_problems_are_found_before_the_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, tsv = os.path.join(tmp, "map.svg"), os.path.join(tmp, "p.tsv")
            with open(tsv, "w", encoding="utf-8") as f:
                f.write("X\tnan\t20\n")
            base = ("--layer", "tkkp", "--out", out)
            here = (*base, "--place", "Brochów=52.319,20.270")
            for args, text in (
                    ((*here, "--width", "60", "--place", "A very long name of a place on a river=52.3,20.2"), "no room"),
                    ((*here, "--pin", "Brochów=900,1"), "outside the map"),
                    ((*here, "--width", "nan"), "at least 40"),
                    ((*here, "--height", "nan"), "at least 40"),
                    ((*here, "--width", "2000", "--dpi", "600"), "too large"),
                    ((*here, "--out", os.path.join(tmp, "none", "map.svg")), "no such folder"),
                    ((*base, "--place", "X=20.27,52.319"), "swapped"),
                    ((*base, "--place", "X=95,20"), "not a latitude"),
                    ((*base, "--place", "Paris=48.85,2.35"), "no place lies on"),
                    ((*base, "--places", tsv), "line 1"),
                    ((*base, "--places", os.path.join(tmp, "none.tsv")), "can't read"),
                    (("--layers", "--at", "52.25"), "LAT,LON")):
                with self.subTest(text):
                    message, requests = self.stops(*args)
                    self.assertIn(text, message)
                    self.assertEqual(requests, 0)

    def test_blank_sheet_is_not_saved(self):
        # Progressive, as the server sends it: a long empty first scan, then short ones.
        blank = b"\xff\xd8\xff\xda\x00\x0c\x03\x01" + bytes(700) + b"\xff\xda\x00\x08\x01\x01?\x10m\x9f" * 9 + b"\xff\xd9"
        self.assertFalse(m.is_blank(b"\xff\xd8\xff\xda" + bytes(random.Random(1).randbytes(1200))))
        with tempfile.TemporaryDirectory() as tmp:
            message, _ = self.stops("--layer", "kummersberg", "--place", "Lwów=49.84,23.9", "--out", os.path.join(tmp, "map.svg"),
                                    download=blank)
            self.assertIn("no sheet here", message)
            self.assertEqual(os.listdir(tmp), [])

    def test_foreign_file_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "map.svg")
            with open(out, "w", encoding="utf-8") as f:
                f.write("my drawing")
            message, requests = self.stops("--layer", "tkkp", "--place", "Brochów=52.319,20.270", "--out", out)
            self.assertIn("not made by this script", message)
            self.assertEqual(requests, 0)
            with open(out + ".json", "w", encoding="utf-8") as f:
                json.dump({"url": m.WMS}, f)  # a note left over from another map
            self.assertIn("not made by this script", self.stops("--layer", "tkkp", "--place", "Brochów=52.319,20.270", "--out", out)[0])
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), "my drawing")

    def test_damaged_sheet_is_downloaded_again(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(m, "download", return_value=JPEG) as get:
            out = os.path.join(tmp, "map.svg")
            args = ("--layer", "tkkp", "--place", "Brochów=52.319,20.270", "--out", out)
            self.run_main(*args)
            with open(out, encoding="utf-8") as f:
                svg = f.read()
            with open(out, "w", encoding="utf-8") as f:
                f.write(svg.replace("base64,", "base64,AAAA"))
            self.run_main(*args)
            self.assertEqual(get.call_count, 2)

    def test_pin_accepts_the_star_of_the_main_place(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(m, "download", return_value=JPEG):
            out = os.path.join(tmp, "map.svg")
            self.run_main("--layer", "tkkp", "--place", "*Brochów=52.319,20.270", "--pin", "*Brochów=20,30", "--out", out)
            with open(out, encoding="utf-8") as f:
                self.assertIn('cx="20.00" cy="30.00"', f.read())

    def test_server_error_is_not_saved_as_a_map(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = b"<ServiceException>\n Could not find layer\n</ServiceException>"
        with mock.patch("record_sources.robots_ok", return_value=True), \
                mock.patch("urllib.request.urlopen", return_value=answer), self.assertRaises(SystemExit) as e:
            m.download("https://example.org/", "explicit")
        self.assertIn("Could not find layer", str(e.exception))


if __name__ == "__main__":
    unittest.main()
