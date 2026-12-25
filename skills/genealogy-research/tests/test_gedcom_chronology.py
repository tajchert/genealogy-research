import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

import gedcom_patch as gp  # noqa: E402


def indi(x, events=(), links=()):
    out = [f"0 @{x}@ INDI", f"1 NAME Jan /{x}/"]
    for tg, date in events:
        out.append(f"1 {tg}")
        if date:
            out.append(f"2 DATE {date}")
    return out + list(links)


def tree(*records):
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.ged")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(["0 HEAD"] + [l for r in records for l in r] + ["0 TRLR"]) + "\n")
    return path


def family(husb=(), wife=(), marr=None, child=(), link=()):
    fam = ["0 @F@ FAM", "1 HUSB @H@", "1 WIFE @W@"] + (["1 CHIL @C@"] if child else [])
    if marr:
        fam += ["1 MARR", f"2 DATE {marr}"]
    records = [indi("H", husb, ["1 FAMS @F@"]), indi("W", wife, ["1 FAMS @F@"]), fam]
    if child:
        records.append(indi("C", child, ["1 FAMC @F@", *link]))
    return tree(*records)


def chronology(path):
    return gp.Ged(path).chronology()


class ChronologyTest(unittest.TestCase):
    def test_a_free_form_event_may_follow_the_death(self):
        dates = [("BIRT", "1850"), ("DEAT", "3 MAR 1900")]
        self.assertEqual(chronology(tree(indi("A", dates + [("EVEN", "1968")]))), [])  # memorial, estate notice
        self.assertEqual(len(chronology(tree(indi("A", dates + [("OCCU", "1968")])))), 1)

    def assert_one(self, path, *words):
        out = chronology(path)
        self.assertEqual(len(out), 1, out)
        for w in words:
            self.assertIn(w, out[0])

    def person(self, *events):
        return tree(indi("P", events))

    def test_events_after_death_and_before_birth(self):
        self.assert_one(self.person(("BIRT", "1850"), ("DEAT", "1900"), ("OCCU", "1910")), "OCCU 1910 is after death")
        self.assert_one(self.person(("BIRT", "1850"), ("BURI", "3 MAR 1900"), ("RESI", "1902")), "after death")
        self.assert_one(self.person(("BIRT", "1850"), ("RESI", "1840")), "RESI 1840 is before birth")
        self.assert_one(self.person(("BIRT", "1850"), ("DEAT", "1849")), "DEAT 1849 is before birth")
        self.assert_one(self.person(("DEAT", "5 MAY 1900"), ("BURI", "1 MAY 1900")), "before death")
        self.assert_one(self.person(("BIRT", "1800"), ("DEAT", "1910")), "more than 105")

    def test_vague_dates_raise_nothing(self):
        for events in (
            [("BIRT", "1850"), ("CHR", "2 JAN 1850"), ("DEAT", "1900"), ("OCCU", "12 MAY 1900"), ("BURI", "1900")],
            [("BIRT", "ABT 1850"), ("RESI", "1847"), ("DEAT", "ABT 1900"), ("OCCU", "1903")],
            [("BIRT", "BEF 1850"), ("DEAT", "AFT 1900"), ("RESI", "1960")],
            [("BIRT", "BET 1845 AND 1855"), ("RESI", "1846"), ("DEAT", "BET 1900 AND 1910"), ("OCCU", "1909")],
            [("BIRT", "1850"), ("OCCU", "FROM 1880 TO 1910"), ("DEAT", "1900"), ("WILL", "1901"), ("PROB", "1902")],
            [("BIRT", "1850"), ("BIRT", "1840"), ("RESI", "1845")],          # alternative birth facts
            [("BIRT", "(spring)"), ("DEAT", "@#DHEBREW@ 1 TSH 5600"), ("RESI", "31 APR 1800")],
            [("CHR", "1850"), ("RESI", "1849"), ("DEAT", "1900")],
        ):
            self.assertEqual(chronology(self.person(*events)), [], events)

    def test_parent_ages(self):
        born = [("BIRT", "1900")]
        self.assert_one(family(wife=[("BIRT", "1890")], child=born), "mother", "under 14")
        self.assert_one(family(wife=[("BIRT", "1845")], child=born), "mother", "over 50")
        self.assert_one(family(husb=[("BIRT", "1890")], child=born), "father", "under 14")
        self.assert_one(family(husb=[("BIRT", "1820")], child=born), "father", "over 75")
        self.assertEqual(chronology(family(husb=[("BIRT", "1830")], wife=[("BIRT", "1852")], child=born)), [])
        self.assertEqual(chronology(family(wife=[("BIRT", "ABT 1888")], child=born)), [])

    def test_child_after_a_parents_death(self):
        born = [("BIRT", "20 DEC 1900")]
        self.assert_one(family(wife=[("DEAT", "1 DEC 1900")], child=born), "after the death of mother")
        self.assert_one(family(husb=[("DEAT", "1 JAN 1900")], child=born), "more than 10 months", "father")
        self.assertEqual(chronology(family(husb=[("DEAT", "1 JUN 1900")], wife=[("DEAT", "20 DEC 1900")],
                                           child=born)), [])

    def test_adopted_children_skip_parent_checks(self):
        path = family(wife=[("BIRT", "1895")], child=[("BIRT", "1900")], link=["2 PEDI adopted"])
        self.assertEqual(chronology(path), [])

    def test_marriage(self):
        self.assert_one(family(wife=[("BIRT", "1890")], marr="1900"), "married under 14")
        self.assert_one(family(husb=[("DEAT", "1899")], marr="1900"), "MARR 1900", "after death")
        self.assertEqual(chronology(family(wife=[("BIRT", "1886")], marr="1900")), [])

    def test_dual_and_julian_dates(self):
        for died, event in (("11 FEB 1731/32", "1 MAR 1731"), ("1699/00", "1700"), ("@#DJULIAN@ 20 DEC 1900",
                            "1 JAN 1901"), ("@#DJULIAN@ 1 MAR 1750", "11 MAR 1750")):
            self.assertEqual(chronology(self.person(("DEAT", died), ("RESI", event))), [], died)
        self.assert_one(self.person(("DEAT", "@#DJULIAN@ 1 MAR 1750"), ("RESI", "20 MAR 1750")), "after death")

    def test_property_after_death(self):
        self.assertEqual(chronology(self.person(("DEAT", "1900"), ("PROP", "1910"))), [])

    def test_reversed_bounds(self):
        self.assertEqual(chronology(self.person(("DEAT", "BET 1910 AND 1900"), ("RESI", "1905"))), [])

    def test_other_ways_of_marking_a_non_birth_child(self):
        parent, born = [("BIRT", "1895")], [("BIRT", "1900")]
        for link in (["2 _MREL step"], ["1 ADOP"], ["1 ADOP", "2 FAMC @F@", "3 ADOP BOTH"]):
            self.assertEqual(chronology(family(wife=parent, child=born, link=link)), [], link)
        path = family(wife=parent, child=born, link=["2 PEDI adopted"])
        with open(path, encoding="utf-8") as f:
            text = f.read().replace("1 FAMC @F@\n", "1 FAMC @F@ \n")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        self.assertEqual(chronology(path), [])
        self.assert_one(family(wife=parent, child=born, link=["1 ADOP", "2 FAMC @OTHER@"]), "under 14")
        self.assert_one(family(wife=parent, child=born, link=["2 PEDI birth", "1 ADOP"]), "under 14")

    def test_child_listed_twice_warns_once(self):
        path = tree(indi("W", [("BIRT", "1895")], ["1 FAMS @F@"]),
                    ["0 @F@ FAM", "1 WIFE @W@", "1 CHIL @C@", "1 CHIL @C@"],
                    indi("C", [("BIRT", "1900")], ["1 FAMC @F@"]))
        self.assert_one(path, "under 14")

    def test_sex_beats_the_family_slot(self):
        born = [("BIRT", "1900")]
        old = [("BIRT", "1840")]                  # 60: too old for a mother, not for a father
        self.assertEqual(chronology(tree(indi("W", old, ["1 SEX M", "1 FAMS @F@"]),
                                         ["0 @F@ FAM", "1 WIFE @W@", "1 CHIL @C@"],
                                         indi("C", born, ["1 FAMC @F@"]))), [])
        self.assert_one(tree(indi("H", old, ["1 SEX F", "1 FAMS @F@"]),
                             ["0 @F@ FAM", "1 HUSB @H@", "1 CHIL @C@"],
                             indi("C", born, ["1 FAMC @F@"])), "mother", "over 50")

    def test_validate_prints_fifty_warnings_unless_asked(self):
        path = self.person(("DEAT", "1900"), *[("RESI", "1910")] * 53)
        for argv, shown in (([], 50), (["--all-warnings"], 53)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                gp.main([path, "--validate", *argv])
            self.assertEqual(out.getvalue().count("warning: "), shown)
            self.assertEqual("... and 3 more (--all-warnings shows them)" in out.getvalue(), shown == 50)

    def test_warnings_do_not_block_or_change_the_tree(self):
        path = self.person(("BIRT", "1850"), ("DEAT", "1900"), ("OCCU", "1910"))
        findings = path + ".json"
        with open(findings, "w", encoding="utf-8") as f:
            json.dump({}, f)
        for argv in (["--validate"], ["--apply", findings, "-o", path + ".out"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(gp.main([path, *argv]), 0)
            self.assertIn("warning: @P@ Jan P: OCCU 1910 is after death (1900)", out.getvalue())
        with open(path, encoding="utf-8") as a, open(path + ".out", encoding="utf-8") as b:
            self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main()
