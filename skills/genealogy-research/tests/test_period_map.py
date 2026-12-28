"""Offline tests for period_map.py."""
import contextlib
import io
import json
import os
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

    def test_server_error_is_not_saved_as_a_map(self):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = b"<ServiceException>\n Could not find layer\n</ServiceException>"
        with mock.patch("record_sources.robots_ok", return_value=True), \
                mock.patch("urllib.request.urlopen", return_value=answer), self.assertRaises(SystemExit) as e:
            m.download("https://example.org/", "explicit")
        self.assertIn("Could not find layer", str(e.exception))


if __name__ == "__main__":
    unittest.main()
