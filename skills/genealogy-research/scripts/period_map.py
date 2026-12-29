#!/usr/bin/env python3
"""Mark ancestors' places on a real map of their time instead of a drawn sketch (Poland and neighbours).

Usage:
  python3 period_map.py --layers [--at 52.25,20.31]
  python3 period_map.py --layer chrzanowski --out map.svg --place "*Brochów=52.319,20.270" --place "Sochaczew=52.229,20.238"
  python3 period_map.py --layer wig500 --out map.svg --places places.tsv --width 160
places.tsv: name, latitude, longitude (tab-separated). "*" before a name marks the main place.

Writes an SVG (sheet embedded, size in mm) and map.svg.json with the source of the sheet.
Look at the result: on sheets before c. 1900 a village can lie some kilometres from its modern coordinates.
Then read its printed symbol off the SVG in mm and pin it: --pin "Brochów=61.5,40.2".
Sheets: "Mapy z przeszłością", Institute of History PAN, served by CENAGIS (Warsaw University of Technology), non-commercial use.
"""
import argparse
import base64
import hashlib
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
import zlib
from datetime import date
from html import escape

WMS = "https://pastmaps.cenagis.edu.pl/geoserver/ihpan/wms"
CREDIT = "Mapy z przeszłością, Instytut Historii PAN / CENAGIS, CC BY-NC 4.0"
# id: WMS layer, title, years, scale, extent (west, south, east, north) from GetCapabilities, Dec 2026.
# The extent is a rectangle around the series: single sheets inside it may be missing.
LAYERS = {
    "schroetter": ("schroetter_3857", "Schroetter, East and New East Prussia", "1796-1802", 150000, (15.1, 52.3, 23.0, 56.1)),
    "gilly": ("gilly_3857", "Gilly, South Prussia", "1802-1803", 150000, (14.9, 50.1, 21.9, 53.7)),
    "textor": ("textor_3857", "Textor-Sotzmann, New East Prussia", "1806-1808", 150000, (18.6, 52.2, 24.3, 55.5)),
    "gaul": ("gaul_3857", "Gaul/Raczyński, Greater Poland", "1807-1812", 125000, (15.1, 51.5, 17.4, 53.0)),
    "tkkp": ("TKKP_126k_3857", "Topograficzna Karta Królestwa Polskiego", "1839-1843", 126000, (17.3, 49.8, 24.9, 55.3)),
    "kummersberg": ("kummersberg_4326", "Kummersberg, Galicia", "1855", 115200, (18.6, 48.9, 24.0, 50.7)),
    "chrzanowski": ("chrzanowski_3857", "Chrzanowski, Karta dawnej Polski", "1859", 300000, (11.9, 45.8, 38.3, 58.2)),
    "reymann": ("reymann_3857", "Reymann's Special-Karte", "1850-1900", 200000, (12.9, 49.2, 25.6, 55.0)),
    "kdr": ("kdr_4326", "Karte des Deutschen Reiches", "c. 1900", 100000, (5.8, 47.2, 23.3, 56.0)),
    "ukvme": ("ukvme_4326", "Übersichtskarte von Mitteleuropa", "c. 1900", 300000, (12.3, 46.0, 34.3, 59.0)),
    "kdwr": ("kdwr_4326", "Karte des Westlichen Russlands", "1914-1921", 100000, (17.3, 50.0, 27.3, 57.7)),
    "wig100": ("wig100k_4326", "WIG tactical map", "1918-1939", 100000, (12.8, 47.8, 28.8, 56.0)),
    "wig300": ("wig300k_4326", "WIG operational map", "1918-1939", 300000, (14.3, 49.0, 24.3, 55.0)),
    "wig500-1939": ("wig500k1939_3857", "WIG map of Poland", "1939", 500000, (14.4, 47.9, 25.0, 56.1)),
    "wig500": ("wig500k_4326", "WIG map of Poland, even colours", "1947", 500000, (13.5, 49.0, 25.5, 55.0)),
    "warsaw": ("warszawa_4326", "Plan of Warsaw", "1944", 25000, (20.9, 52.2, 21.1, 52.3)),
}
MAX_PIXELS = 50_000_000  # about A3 at 500 dpi; the server draws the whole picture in memory
KM = 111.2  # kilometres in one degree of latitude
SIDES = [(1, -.6), (-1, -.6), (1, .6), (-1, .6), (0, -1), (0, 1), (1, 0), (-1, 0)]


def pair(text):
    name, sep, nums = text.rpartition("=")
    a, comma, b = nums.partition(",")
    try:
        if not (sep and comma and name.strip("* ")):
            raise ValueError
        a, b = float(a), float(b)
        if not (math.isfinite(a) and math.isfinite(b)):
            raise ValueError
        return name.strip(), a, b
    except ValueError:
        raise argparse.ArgumentTypeError(f'{text!r}: write "Name=number,number"') from None


def point(text):
    try:
        return pair("at=" + text)[1:]
    except argparse.ArgumentTypeError:
        raise argparse.ArgumentTypeError(f"{text!r}: write LAT,LON") from None


def read_places(path):
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for n, line in enumerate(f, 1):
            if not line.strip() or line.startswith("#"):
                continue
            cells = [c.strip() for c in line.rstrip("\n").split("\t")]
            try:
                lat, lon = float(cells[1]), float(cells[2])
                if not (cells[0].strip("* ") and math.isfinite(lat) and math.isfinite(lon)):
                    raise ValueError
                out.append((cells[0], lat, lon))
            except (IndexError, ValueError):
                raise SystemExit(f"{path}, line {n}: expected name, latitude, longitude separated by tabs")
    return out


def frame(places, width, height=None, margin=.16):
    """(west, south, east, north), height in mm: every place with a margin, true proportions at the middle latitude."""
    lats, lons = [p[1] for p in places], [p[2] for p in places]
    lat, lon = (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2
    k = math.cos(math.radians(lat))
    # At least 6 km across, so that one village still gets its surroundings.
    wide = max((max(lons) - min(lons)) * k, 6 / KM) / (1 - 2 * margin)
    high = max((max(lats) - min(lats)), 4 / KM) / (1 - 2 * margin)
    if height is None:
        height = round(min(max(width * high / wide, width * .55), width * 1.3), 1)
    if high / wide > height / width:
        wide = high * width / height
    else:
        high = wide * height / width
    return (lon - wide / k / 2, lat - high / 2, lon + wide / k / 2, lat + high / 2), height


def request_url(layer, box, width, height, dpi):
    # EPSG:4326 in WMS 1.1.1 is longitude first; latitude and longitude are then linear on the picture.
    return WMS + "?" + urllib.parse.urlencode({
        "service": "WMS", "version": "1.1.1", "request": "GetMap", "layers": LAYERS[layer][0], "styles": "", "srs": "EPSG:4326",
        "bbox": ",".join(f"{v:.6f}" for v in box), "width": round(width / 25.4 * dpi), "height": round(height / 25.4 * dpi),
        "format": "image/jpeg"})


def print_scale(box, height):
    return round((box[3] - box[1]) * KM * 1e6 / height)


def warnings(layer, box, height):
    _, title, _, scale, (w, s, e, n) = LAYERS[layer]
    out, ratio = [], print_scale(box, height) / scale
    if box[0] < w or box[1] < s or box[2] > e or box[3] > n:
        out.append(f"the frame goes beyond {layer} ({title}): part of the map will be blank")
    if ratio > 2.5:
        out.append(f"the sheet is shrunk {ratio:.1f} times, so its place names can't be read: take a layer of a smaller scale "
                   "or fewer places, or accept it as a background")
    if ratio < .4:
        out.append(f"the sheet is enlarged {1 / ratio:.1f} times and will look coarse: take a more detailed layer")
    return out


def misplaced(layer, places):
    """Why these coordinates can't be right for the series, or None."""
    w, s, e, n = LAYERS[layer][4]

    def inside(lat, lon):
        return s <= lat <= n and w <= lon <= e
    for name, lat, lon in places:
        if not inside(lat, lon) and inside(lon, lat):
            return f"{name}: latitude and longitude look swapped, write NAME=LAT,LON"
        if abs(lat) > 85 or abs(lon) > 180:
            return f"{name}: {lat:g},{lon:g} is not a latitude and longitude"
    if not any(inside(lat, lon) for _, lat, lon in places):
        return f"no place lies on {layer}: --layers --at LAT,LON lists the series that reach a point"
    return None


def is_blank(jpeg):
    """True for a picture of one colour: its image data repeats and packs to almost nothing, a real sheet does not."""
    _, found, data = jpeg.partition(b"\xff\xda")  # the first scan: the server sends progressive JPEG
    return bool(found) and len(zlib.compress(data)) < len(data) * .35


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def render(places, box, width, height, jpeg, pins=None, size=4.0):
    """SVG in mm. A ring keeps the printed name visible; the label stands beside it on a small plate."""
    pins = pins or {}
    west, south, east, north = box
    marks = []
    for name, lat, lon in places:
        main, name = name.startswith("*"), name.lstrip("* ")
        x, y = pins.get(name) or ((lon - west) / (east - west) * width, (north - lat) / (north - south) * height)
        if not (0 <= x <= width and 0 <= y <= height):
            raise ValueError(f"{name} lies outside the map")
        marks.append((name, main, x, y))
    taken = [(x - 2.4, y - 2.4, x + 2.4, y + 2.4) for _, _, x, y in marks]
    lines, rings, plates = [], [], []
    for name, main, x, y in marks:
        # No font metrics in the standard library: .56 em a letter is a little wide for common text faces.
        half, high = len(name) * size * .28 + 1.6, size * 1.4
        best = None
        for step in (6, 10, 15, 21):
            for sx, sy in SIDES:
                cx, cy = x + sx * (half + step * .6), y + sy * (high / 2 + step)
                plate = (cx - half, cy - high / 2, cx + half, cy + high / 2)
                if plate[0] < 1 or plate[1] < 1 or plate[2] > width - 1 or plate[3] > height - 1:
                    continue
                hits = sum(overlaps(plate, t) for t in taken)
                if best is None or hits < best[0]:
                    best = (hits, cx, cy, plate)
            if best and best[0] == 0:
                break
        if best is None:
            raise ValueError(f"no room for the label {name}: use a wider map")
        _, cx, cy, plate = best
        taken.append(plate)
        color, far = ("#a93a16" if main else "#164643"), math.hypot(cx - x, cy - y)
        start = (x + (cx - x) / far * 1.8, y + (cy - y) / far * 1.8)
        for stroke, thick in (("#fffaf0", 1.5), (color, .5)):
            lines.append(f'<path d="M{start[0]:.2f} {start[1]:.2f}L{cx:.2f} {cy:.2f}" stroke="{stroke}" stroke-width="{thick}"/>')
            rings.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.8" fill="none" stroke="{stroke}" stroke-width="{thick + .25}"/>')
        plates.append(f'<rect x="{plate[0]:.2f}" y="{plate[1]:.2f}" width="{2 * half:.2f}" height="{high:.2f}" rx=".7" '
                      f'fill="#fffaf0" stroke="{color}" stroke-width=".3"/>'
                      f'<text x="{cx:.2f}" y="{cy + size * .33:.2f}" font-size="{size}" text-anchor="middle" fill="{color}">{escape(name)}</text>')
    data = base64.b64encode(jpeg).decode("ascii")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" viewBox="0 0 {width} {height}" '
            f'font-family="Palatino Linotype, Palatino, Georgia, serif">'
            f'<image width="{width}" height="{height}" preserveAspectRatio="none" href="data:image/jpeg;base64,{data}"/>'
            + "".join(lines + rings + plates)
            + f'<rect x=".25" y=".25" width="{width - .5}" height="{height - .5}" fill="none" stroke="#8a7350" stroke-width=".5"/></svg>\n')


def download(url, robots):
    from record_sources import robots_ok  # the same robots.txt policy as every other request
    if not robots_ok(url, robots):
        raise SystemExit("robots.txt does not allow this request in the chosen mode")
    req = urllib.request.Request(url, headers={"User-Agent": "genealogy-research-skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = r.read()
    except OSError as e:
        raise SystemExit(f"The map server did not answer: {e}")
    if not data.startswith(b"\xff\xd8"):
        found = re.search(rb"<ServiceException[^>]*>\s*(.*?)\s*<", data, re.S)
        raise SystemExit("The server sent no map: " + (found.group(1) if found else data[:200]).decode("utf-8", "replace"))
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--layers", action="store_true", help="list the map series")
    ap.add_argument("--at", metavar="LAT,LON", type=point, help="with --layers: only series that reach this point")
    ap.add_argument("--layer", choices=LAYERS, metavar="ID", help="map series, see --layers")
    ap.add_argument("--place", action="append", type=pair, default=[], metavar="NAME=LAT,LON")
    ap.add_argument("--places", metavar="TSV", help="name, latitude, longitude")
    ap.add_argument("--pin", action="append", type=pair, default=[], metavar="NAME=X,Y", help="marker position in mm on this map")
    ap.add_argument("--width", type=float, default=160, help="printed width in mm (default 160)")
    ap.add_argument("--height", type=float, help="printed height in mm (default: fits the places)")
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--out", metavar="SVG")
    ap.add_argument("--robots", choices=("strict", "explicit", "ignore"), default="explicit")
    a = ap.parse_args(argv)
    if a.layers:
        for key, (_, title, years, scale, (w, s, e, n)) in LAYERS.items():
            if a.at is None or (s <= a.at[0] <= n and w <= a.at[1] <= e):
                print(f"{key:12} {years:10} 1:{scale:<7} {title}  [{s}-{n} N, {w}-{e} E]")
        print("The ranges are rectangles around each series: single sheets inside them may be missing.")
        return 0
    try:
        places = a.place + (read_places(a.places) if a.places else [])
    except (OSError, UnicodeDecodeError) as e:
        ap.error(f"can't read {a.places}: {e}")
    if not (a.layer and a.out and places):
        ap.error("give --layer, --out and at least one --place (or --places); --layers lists the series")
    names = [p[0].lstrip("* ") for p in places]
    pins = {n.lstrip("* "): (x, y) for n, x, y in a.pin}
    if len(set(names)) < len(names):
        ap.error("two places have the same name: tell them apart, e.g. by parish")
    if set(pins) - set(names):
        ap.error("--pin for an unknown place: " + ", ".join(sorted(set(pins) - set(names))))
    if not (40 <= a.width < math.inf and (a.height is None or 30 <= a.height < math.inf) and 72 <= a.dpi <= 600):
        ap.error("the map must be at least 40 x 30 mm, --dpi 72 to 600")
    problem = misplaced(a.layer, places)
    if problem:
        ap.error(problem)
    if not os.path.isdir(os.path.dirname(a.out) or "."):
        ap.error("no such folder: " + os.path.dirname(a.out))
    box, height = frame(places, a.width, a.height)
    if a.width * height * (a.dpi / 25.4) ** 2 > MAX_PIXELS:
        ap.error(f"{a.width:g} x {height:g} mm at {a.dpi} dpi is too large a picture: lower --dpi or the size")
    try:
        render(places, box, a.width, height, b"", pins)  # labels and pins must fit before the server is asked
    except ValueError as e:
        raise SystemExit(str(e))
    for w in warnings(a.layer, box, height):
        print("Warning:", w, file=sys.stderr)
    url = request_url(a.layer, box, a.width, height, a.dpi)
    # The sheet is kept beside the SVG: moving a pin does not ask the server again.
    note, jpeg = a.out + ".json", None
    if os.path.exists(note) or os.path.exists(a.out):
        try:
            with open(note, encoding="utf-8") as f:
                old = json.load(f)
            ours = isinstance(old, dict) and str(old.get("url")).startswith(WMS)
        except (OSError, ValueError):
            ours = False
        kept = None
        if ours and os.path.exists(a.out):
            with open(a.out, encoding="utf-8", errors="replace") as f:
                kept = re.search(r"data:image/jpeg;base64,([A-Za-z0-9+/=]+)\"", f.read())
            ours = kept is not None
        if not ours:
            raise SystemExit(f"{a.out} or its .json note exists and was not made by this script: choose another --out")
        if kept and old.get("url") == url:
            try:
                jpeg = base64.b64decode(kept.group(1))
            except ValueError:
                pass
            if jpeg and hashlib.sha256(jpeg).hexdigest() != old.get("sha256"):
                jpeg = None  # changed by hand or damaged: ask for the sheet again
    fresh = jpeg is None
    if fresh:
        jpeg = download(url, a.robots)
        if is_blank(jpeg):
            raise SystemExit(f"{a.layer} has no sheet here, the server sent an empty picture: take another layer "
                             "(--layers --at LAT,LON)")
    svg = render(places, box, a.width, height, jpeg, pins)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)
    _, title, years, scale, _ = LAYERS[a.layer]
    if fresh:
        with open(note, "w", encoding="utf-8", newline="\n") as f:
            json.dump({"title": title, "years": years, "scale": scale, "bbox": [round(v, 6) for v in box], "url": url,
                       "sha256": hashlib.sha256(jpeg).hexdigest(), "accessed": date.today().isoformat(), "credit": CREDIT},
                      f, ensure_ascii=False, indent=1)
    print(f"{a.out}: {a.width:g} x {height:g} mm, {title} ({years}), about 1:{print_scale(box, height)} in print")
    print("Credit:", CREDIT)
    print("Check every marker against the printed names; move it with --pin NAME=X,Y (mm).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
