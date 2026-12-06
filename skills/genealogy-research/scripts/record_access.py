#!/usr/bin/env python3
"""Is a civil record archival (open) or still at the civil registry, and where to ask for it?

Usage:
  python3 record_access.py --country PL --type D --year 1944
  python3 record_access.py --country FR --type B --year 1931
  python3 record_access.py --country DE --type M --year 1950 [--today 2026]
Types: B birth, M marriage, D death. Countries: PL, FR, DE.
Rules are simplified summaries — say so when you rely on them, and check the office's own page.
"""
import argparse
import sys
from datetime import date

RULES = {
    "PL": {"B": 100, "M": 80, "D": 80},
    "FR": {"B": 75, "M": 75, "D": 0},
    "DE": {"B": 110, "M": 80, "D": 30},
}
WHERE = {
    "PL": ("Polish State Archive for the area (szukajwarchiwach.gov.pl; many scans online)",
           "the civil registry (USC) that keeps the book; acts migrated to the electronic register (RSC) can be issued by any USC. "
           "Full copy (odpis zupełny) for the person, spouse, ascendants, descendants, siblings or anyone with a legal interest; apply via gov.pl/ePUAP or at a USC. "
           "Pre-war books from the former eastern territories: Warsaw civil registry (Archiwum Akt Zabużańskich)."),
    "FR": ("Archives départementales (état civil usually online for free)",
           "the mairie of the commune: birth and marriage acts under 75 years are issued in full only to the person, spouse, "
           "ascendants and descendants (others get an extract without filiation); death acts can be issued to anyone."),
    "DE": ("the Stadtarchiv / Kreisarchiv / Landesarchiv that took over the Standesamt registers",
           "the Standesamt (civil registry) that keeps the register; issued to the person, spouse, ascendants, descendants "
           "and anyone with a legal interest. Former eastern territories: Standesamt I in Berlin / Landesarchiv Berlin."),
}
NAMES = {"B": "birth", "M": "marriage", "D": "death"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--country", required=True, choices=sorted(RULES))
    ap.add_argument("--type", required=True, choices=["B", "M", "D"])
    ap.add_argument("--year", required=True, type=int)
    ap.add_argument("--today", type=int, default=date.today().year)
    a = ap.parse_args(argv)
    limit = RULES[a.country][a.type]
    age = a.today - a.year
    archival_from = a.year + limit
    if age > limit or (limit == 0):
        status = "archival / open"
        where = WHERE[a.country][0]
        if a.country == "FR" and a.type == "D":
            status = "communicable at once"
            where = WHERE["FR"][0] + "; or a copie intégrale from the mairie (usually names parents, birth date and place)"
    else:
        status = f"still restricted: {limit}-year rule, archival from about {archival_from + 1}"
        where = WHERE[a.country][1]
    print(f"{a.country} {NAMES[a.type]} {a.year}: record is {age} years old → {status}.")
    print(f"Where: {where}")
    if "restricted" in status:
        print("Who may order a full copy: the person, spouse, ascendants, descendants, siblings, or someone with a legal "
              "interest. Genealogy alone is usually not a legal interest, so a great-grandson can order his "
              "great-grandparents' acts but NOT those of a great-uncle/aunt: ask a descendant of that person instead.")
    if limit and abs(age - limit) <= 1:
        print("Borderline year: the cut-off is counted from the end of the year the book was closed — the book may "
              "not have been transferred yet. Ask both the archive and the registry office.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
