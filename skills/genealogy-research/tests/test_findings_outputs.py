import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import findings_to_gedcom as fg  # noqa: E402
import findings_to_xlsx as fx  # noqa: E402
import gedcom_patch as gp  # noqa: E402


def findings(source, **record):
    return {
        "people": [{"id": "P1", "given": "Jan", "surname": "Kowalski", "sex": "M",
                    "events": [{"type": "BIRT", "date": "1877", "sources": [{"id": "S1", "page": "act 57"}]}]}],
        "sources": [{"id": "S1", "title": "Births 1877"}],
        "records": [{"id": "R1", "type": "BIRT", "source": source, "people": [{"person": "P1", "role": "child"}], **record}],
    }


class RecordSourceTest(unittest.TestCase):
    """A record may cite its source like an event does: "S1" or {"id": "S1", "page": ...}."""

    def test_both_forms_are_valid(self):
        for source in ("S1", {"id": "S1", "page": "act 57"}, None):
            self.assertEqual(fg.validate(findings(source))[0], [], source)

    def test_unknown_source_is_reported_in_both_forms(self):
        for source in ("S9", {"id": "S9", "page": "act 57"}):
            self.assertEqual(fg.validate(findings(source))[0], ["record R1: unknown source S9"], source)

    def test_gedcom_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = os.path.join(d, "f.json"), os.path.join(d, "o.ged")
            with open(src, "w", encoding="utf-8") as f:
                json.dump(findings({"id": "S1", "page": "act 57"}), f)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(fg.main([src, "-o", out]), 0)
            with open(out, encoding="utf-8") as f:
                text = f.read()
        self.assertIn("1 NAME Jan /Kowalski/", text)
        self.assertIn("3 PAGE act 57", text)

    def test_workbook_row(self):
        def row(*a, **k):
            head, line = fx.build(findings(*a, **k))["Records"]
            return dict(zip(head, line))
        self.assertEqual(row("S1")["Source"], "Births 1877")
        r = row({"id": "S1", "page": "act 57"})
        self.assertEqual((r["Source"], r["Scan"]), ("Births 1877", "act 57"))
        self.assertEqual(row({"id": "S1", "page": "act 57"}, scan="15")["Scan"], "15")


class LongNoteTest(unittest.TestCase):
    def test_long_lines_never_split_at_a_space(self):
        """Readers trim CONC values, so a split next to a space glues two words together."""
        for shift in range(12):
            text = "x" * shift + " jeden dwa trzy cztery" * 40 + "\n\n" + "drugi akapit " * 30
            lines = []
            fg.emit_text(lines, 1, "NOTE", text)
            for n, line in enumerate(lines):
                self.assertLessEqual(len(line), 255)
                if " CONC " in line[:8]:
                    self.assertFalse(line[7:].startswith(" ") or lines[n - 1].endswith(" "), line)
            self.assertEqual(gp.unwrap(lines, 0), text.rstrip())


if __name__ == "__main__":
    unittest.main()
