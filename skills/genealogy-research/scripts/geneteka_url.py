#!/usr/bin/env python3
"""Build Geneteka search links for the USER to open in their own browser.

Geneteka (geneteka.genealodzy.pl) has no official API and serves scrambled decoy rows to automated
requests (WebFetch, curl, scripted browser fetches). Do not query it yourself: give the user these
links, ask for print-to-PDF of each result page, and parse them with parse_geneteka_pdf.py.

Examples:
  # a ready-to-paste markdown table: surnames x regions x record types
  python3 geneteka_url.py --surnames Hofman,Hoffman,Hoffmann --regions 03lb,07mz,10pl --types BSD --from 1840 --to 1920 --markdown
  # couple search (children of a couple): person 2 = mother's maiden surname
  python3 geneteka_url.py --surname Hofman --surname2 Zielińska --region 07mz --type B --from 1905 --to 1920 --human-only
  python3 geneteka_url.py --list-regions
"""
import argparse
import re
import sys
import unicodedata
from urllib.parse import urlencode

BASE = "https://geneteka.genealodzy.pl/"

REGIONS = {
    "01ds": "dolnośląskie", "02kp": "kujawsko-pomorskie", "03lb": "lubelskie",
    "04ls": "lubuskie", "05ld": "łódzkie", "06mp": "małopolskie", "07mz": "mazowieckie",
    "71wa": "Warszawa", "08op": "opolskie", "09pk": "podkarpackie", "10pl": "podlaskie",
    "11pm": "pomorskie", "12sl": "śląskie", "13sk": "świętokrzyskie",
    "14wm": "warmińsko-mazurskie", "15wp": "wielkopolskie", "16zp": "zachodniopomorskie",
    "21uk": "Ukraina", "22br": "Białoruś", "23lt": "Litwa", "25po": "Pozostałe",
}

# Extra aliases (English / German / historical) -> code
ALIASES = {
    "lower silesia": "01ds", "niederschlesien": "01ds",
    "kuyavia": "02kp", "lublin": "03lb", "lubusz": "04ls", "lodz": "05ld",
    "lesser poland": "06mp", "krakow": "06mp", "galicia west": "06mp",
    "masovia": "07mz", "warsaw": "71wa", "warszawa": "71wa",
    "opole": "08op", "subcarpathia": "09pk", "rzeszow": "09pk", "przemysl": "09pk",
    "podlasie": "10pl", "bialystok": "10pl", "lomza": "10pl", "suwalki": "10pl",
    "pomerania": "11pm", "gdansk": "11pm", "kashubia": "11pm",
    "silesia": "12sl", "katowice": "12sl", "kielce": "13sk", "radom": "13sk",
    "warmia": "14wm", "masuria": "14wm", "olsztyn": "14wm",
    "greater poland": "15wp", "posen": "15wp", "poznan": "15wp", "kalisz": "15wp",
    "west pomerania": "16zp", "szczecin": "16zp", "stettin": "16zp",
    "ukraine": "21uk", "belarus": "22br", "lithuania": "23lt", "other": "25po",
    # common Polish regional names
    "wielkopolska": "15wp", "mazowsze": "07mz", "malopolska": "06mp", "pomorze": "11pm",
    "slask": "12sl", "dolny slask": "01ds", "gorny slask": "12sl", "podlasie": "10pl",
    "kujawy": "02kp", "warmia i mazury": "14wm", "mazury": "14wm", "lubelszczyzna": "03lb",
    "kaszuby": "11pm", "kielecczyzna": "13sk", "podkarpacie": "09pk", "galicja": "06mp",
    "galicja wschodnia": "21uk", "kresy": "21uk", "ukraina": "21uk", "bialorus": "22br", "litwa": "23lt",
}

TYPES = {"B": "births/baptisms", "S": "marriages", "D": "deaths"}


def _fold(s: str) -> str:
    s = s.replace("ł", "l").replace("Ł", "L")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower().strip()


def region_code(value: str) -> str:
    v = value.strip()
    if v.lower() in REGIONS:
        return v.lower()
    f = _fold(v)
    for code, name in REGIONS.items():
        if _fold(name) == f:
            return code
    if f in ALIASES:
        return ALIASES[f]
    for code, name in REGIONS.items():  # prefix match, e.g. "wielkopol"
        if len(f) >= 4 and _fold(name).startswith(f):
            return code
    raise SystemExit(f"Unknown region '{value}'. Use --list-regions.")


def build(args):
    w = region_code(args.region)
    t = args.type.upper()
    if t not in TYPES:
        raise SystemExit("--type must be B (births), S (marriages) or D (deaths)")
    params = {
        "op": "gt", "lang": args.lang, "bdm": t, "w": w, "rid": t,
        "search_lastname": args.surname or "", "search_name": args.given or "",
        "search_lastname2": args.surname2 or "", "search_name2": args.given2 or "",
        "from_date": args.from_year or "", "to_date": args.to_year or "",
    }
    if args.exact:
        params["exac"] = "1"
    page = BASE + "index.php?" + urlencode(params)
    api_params = {"draw": 1, "start": args.start, "length": args.length}
    api_params.update(params)
    api = BASE + "api/getAct.php?" + urlencode(api_params)
    return w, t, page, api


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--surname", help="person 1 surname")
    p.add_argument("--given", help="person 1 given name")
    p.add_argument("--surname2", help="person 2 surname (spouse / other parent)")
    p.add_argument("--given2", help="person 2 given name")
    p.add_argument("--region", help="voivodeship name or code, e.g. wielkopolskie or 15wp")
    p.add_argument("--type", default="B", help="B births, S marriages, D deaths (default B)")
    p.add_argument("--from", dest="from_year", type=int)
    p.add_argument("--to", dest="to_year", type=int)
    p.add_argument("--exact", action="store_true", help="exact spelling (default fuzzy)")
    p.add_argument("--lang", default="pol", choices=["pol", "eng"])
    p.add_argument("--start", type=int, default=0, help="paging offset for the JSON endpoint")
    p.add_argument("--length", type=int, default=50, help="page size for the JSON endpoint")
    p.add_argument("--all-types", action="store_true", help="print URLs for B, S and D")
    p.add_argument("--surnames", help="comma-separated surnames (matrix mode)")
    p.add_argument("--regions", help="comma-separated regions (matrix mode)")
    p.add_argument("--types", default="BSD", help="record types for matrix mode, e.g. BSD")
    p.add_argument("--markdown", action="store_true", help="matrix mode: print a markdown table of links")
    p.add_argument("--human-only", action="store_true", help="print only the human search URL(s)")
    p.add_argument("--list-regions", action="store_true")
    p.add_argument("--batch", help="TSV/pipe file, one search per line: label|surname|given|surname2|given2|region|type|from|to "
                                   "(empty fields allowed, # comments). Prints a numbered markdown table for the user.")
    p.add_argument("--start-no", type=int, default=1, help="first link number in --batch mode (continue numbering across rounds)")
    a = p.parse_args(argv)

    if a.batch:
        print("Open each link in your own browser (click 'Szukaj' if the table stays empty). Before printing, set "
              "'Pokaż 100 pozycji' (or print every page). Print → Save as PDF, file name = link number "
              "(e.g. 07.pdf). No hits? Tell me the number — a zero is a result too.\n")
        print("| # | What we look for | Type | Region | Years | Link |")
        print("|---|---|---|---|---|---|")
        n = a.start_no
        for line in open(a.batch, encoding="utf-8"):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            f = [x.strip() for x in re.split(r"\t|\|", line.rstrip("\n"))] + [""] * 9
            label, a.surname, a.given, a.surname2, a.given2, a.region, a.type = f[:7]
            a.type = a.type or "B"
            a.from_year = int(f[7]) if f[7] else None
            a.to_year = int(f[8]) if f[8] else None
            w, t, page, _ = build(a)
            print(f"| {n:02d} | {label} | {t} | {w} | {f[7]}–{f[8]} | [open]({page}) |")
            n += 1
        return 0
    if a.list_regions:
        for code, name in REGIONS.items():
            print(f"{code}\t{name}")
        return 0
    if a.surnames or a.regions or a.markdown:
        surnames = [x.strip() for x in (a.surnames or a.surname or "").split(",") if x.strip()]
        regions = [x.strip() for x in (a.regions or a.region or "").split(",") if x.strip()]
        if not surnames or not regions:
            p.error("matrix mode needs --surnames and --regions")
        types = [t for t in a.types.upper() if t in TYPES]
        label = {"B": "Births", "S": "Marriages", "D": "Deaths"}
        yrs = f"{a.from_year or ''}–{a.to_year or ''}"
        print(f"Geneteka searches ({'exact' if a.exact else 'fuzzy'}, years {yrs}). Open each link; if the table "
              f"stays empty click 'Szukaj'. Please send each result page as print-to-PDF.\n")
        print("| Surname | Region | " + " | ".join(label[t] for t in types) + " |")
        print("|---|---|" + "---|" * len(types))
        for sn in surnames:
            for rg in regions:
                cells = []
                for t in types:
                    a.surname, a.region, a.type = sn, rg, t
                    w, _, page, _ = build(a)
                    cells.append(f"[{label[t]}]({page})")
                print(f"| {sn} | {REGIONS[region_code(rg)]} | " + " | ".join(cells) + " |")
        print("\nCheck the parish coverage list (ladder icon) for each region: an absence only counts for indexed parishes/years.")
        return 0
    if not a.region or not (a.surname or a.surname2):
        p.error("--region and --surname (or --surname2) are required")

    types = ["B", "S", "D"] if a.all_types else [a.type]
    for t in types:
        a.type = t
        w, t, page, api = build(a)
        if a.human_only:
            print(page)
            continue
        print(f"# {TYPES[t]} – {REGIONS[w]} ({w}){' – exact' if a.exact else ' – fuzzy'}")
        print(f"page: {page}")
        print(f"json (unreliable - decoy rows for automated requests): {api}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
