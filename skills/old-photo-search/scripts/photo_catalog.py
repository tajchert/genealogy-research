#!/usr/bin/env python3
"""Build a manifest of a folder of family-photo scans: file, size, pixel dimensions, EXIF date,
sha256, front/back pairing, and empty columns for the facts you fill in while describing them.

Never modifies or renames the originals. Writes photo_manifest.json and photo_manifest.csv
(or --out PREFIX). Re-running keeps notes you already typed into the JSON (matched by sha256).

Usage:
  python3 photo_catalog.py scans/                    # scan a folder recursively
  python3 photo_catalog.py scans/ --out work/album   # -> work/album.json, work/album.csv
  python3 photo_catalog.py scans/ --print            # also print a short table

Front/back pairing by file name stem: "foto12_front/foto12_back", "foto12_a/foto12_b",
"foto12_awers/foto12_rewers", "foto12_recto/foto12_verso", "foto12" + "foto12_tyl" / "foto12_back".
Dates: EXIF DateTimeOriginal of a scan is the scan date, NOT the photo date - the manifest labels it
"exif_scan_date". The date of the picture goes in the `date_estimate` column with the basis.
Standard library only; EXIF is read for JPEG, dimensions for JPEG/PNG/GIF/TIFF/BMP.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import struct
import sys

EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".gif", ".bmp", ".heic", ".webp", ".pdf"}
BACK = r"(back|b|rewers|tyl|tył|verso|rueckseite|rückseite|reverse)"
FRONT = r"(front|a|awers|recto|vorderseite)"
FIELDS = ["file", "pair_id", "side", "bytes", "width", "height", "exif_scan_date", "sha256",
          "provenance", "who_gave_it", "description_visible", "inscription_back", "studio_stamp",
          "format_process", "date_estimate", "date_basis", "place", "people_named", "id_basis",
          "confidence", "rights", "notes"]
KEEP = FIELDS[8:]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dims_and_exif(path):
    """Return (w, h, exif_datetime_original) using only struct; (None, None, "") when unknown."""
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, "rb") as f:
            head = f.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                w, h = struct.unpack(">II", head[16:24])
                return w, h, ""
            if head[:6] in (b"GIF87a", b"GIF89a"):
                w, h = struct.unpack("<HH", head[6:10])
                return w, h, ""
            if head[:2] == b"BM":
                w, h = struct.unpack("<ii", head[18:26])
                return w, abs(h), ""
            if head[:2] in (b"II", b"MM") and ext in (".tif", ".tiff"):
                return tiff_dims(path)
            if head[:2] == b"\xff\xd8":
                return jpeg_info(f)
    except (OSError, struct.error):
        pass
    return None, None, ""


def tiff_dims(path):
    with open(path, "rb") as f:
        d = f.read(1 << 16)
    end = "<" if d[:2] == b"II" else ">"
    off = struct.unpack(end + "I", d[4:8])[0]
    if off + 2 > len(d):
        return None, None, ""
    n = struct.unpack(end + "H", d[off:off + 2])[0]
    w = h = None
    dt = ""
    for i in range(n):
        e = d[off + 2 + 12 * i: off + 14 + 12 * i]
        if len(e) < 12:
            break
        tag, typ = struct.unpack(end + "HH", e[:4])
        val = struct.unpack(end + ("H" if typ == 3 else "I"), e[8:10] if typ == 3 else e[8:12])[0]
        if tag == 256:
            w = val
        elif tag == 257:
            h = val
    return w, h, dt


def jpeg_info(f):
    f.seek(2)
    w = h = None
    exif_dt = ""
    while True:
        b = f.read(1)
        if not b:
            break
        if b != b"\xff":
            continue
        m = f.read(1)
        while m == b"\xff":
            m = f.read(1)
        if not m or m in (b"\xd9", b"\xda"):
            break
        if m == b"\x00" or (b"\xd0" <= m <= b"\xd7") or m == b"\x01":
            continue
        ln = struct.unpack(">H", f.read(2))[0]
        seg = f.read(ln - 2)
        if m == b"\xe1" and seg[:6] == b"Exif\x00\x00" and not exif_dt:
            exif_dt = exif_date(seg[6:])
        if m in (b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7", b"\xc9", b"\xca", b"\xcb", b"\xcd", b"\xce", b"\xcf"):
            h, w = struct.unpack(">HH", seg[1:5])
            if w:
                break
    return w, h, exif_dt


def exif_date(t):
    """DateTimeOriginal (0x9003) or DateTime (0x0132) from a TIFF block; '' if absent."""
    if len(t) < 8 or t[:2] not in (b"II", b"MM"):
        return ""
    end = "<" if t[:2] == b"II" else ">"

    def ifd(off):
        out = {}
        if off + 2 > len(t):
            return out
        n = struct.unpack(end + "H", t[off:off + 2])[0]
        for i in range(n):
            e = t[off + 2 + 12 * i: off + 14 + 12 * i]
            if len(e) < 12:
                break
            tag, typ, cnt = struct.unpack(end + "HHI", e[:8])
            valoff = struct.unpack(end + "I", e[8:12])[0]
            out[tag] = (typ, cnt, valoff)
        return out

    def text(ent):
        typ, cnt, off = ent
        if typ != 2 or off + cnt > len(t):
            return ""
        return t[off:off + cnt].split(b"\x00")[0].decode("ascii", "replace")

    try:
        i0 = ifd(struct.unpack(end + "I", t[4:8])[0])
        if 0x8769 in i0:
            sub = ifd(i0[0x8769][2])
            for tag in (0x9003, 0x9004):
                if tag in sub and text(sub[tag]).strip("0: "):
                    return text(sub[tag])
        if 0x0132 in i0:
            return text(i0[0x0132])
    except struct.error:
        pass
    return ""


def pair_key(stem):
    """Return (base, side) with side in front|back|''."""
    m = re.match(r"^(.*?)[ _\-.]" + BACK + "$", stem, re.I)
    if m and m.group(1):
        return m.group(1), "back"
    m = re.match(r"^(.*?)[ _\-.]" + FRONT + "$", stem, re.I)
    if m and m.group(1):
        return m.group(1), "front"
    return stem, ""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="folder with scans (searched recursively)")
    ap.add_argument("--out", default="photo_manifest", help="output prefix (default photo_manifest)")
    ap.add_argument("--print", action="store_true", dest="show", help="print a short table")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.folder):
        ap.error("not a folder: %s" % a.folder)

    old = {}
    if os.path.exists(a.out + ".json"):
        try:
            with open(a.out + ".json", encoding="utf-8") as f:
                for r in json.load(f).get("photos", []):
                    old[r.get("sha256")] = r
        except (OSError, ValueError):
            pass

    files = []
    for root, _, names in os.walk(a.folder):
        for n in sorted(names):
            if os.path.splitext(n)[1].lower() in EXTS and not n.startswith("."):
                files.append(os.path.join(root, n))
    files.sort()

    rows = []
    for p in files:
        w, h, dt = dims_and_exif(p)
        stem = os.path.splitext(os.path.relpath(p, a.folder))[0]
        base, side = pair_key(stem)
        r = {k: "" for k in FIELDS}
        r.update(file=os.path.relpath(p, a.folder), pair_id=base, side=side, bytes=os.path.getsize(p),
                 width=w or "", height=h or "", exif_scan_date=dt, sha256=sha256(p))
        prev = old.get(r["sha256"])
        if prev:
            for k in KEEP:
                r[k] = prev.get(k, "")
        rows.append(r)

    # a file with no side marker pairs with "<stem>_back"-style sibling: mark it front
    sides = {}
    for r in rows:
        sides.setdefault(r["pair_id"], set()).add(r["side"])
    for r in rows:
        if not r["side"] and "back" in sides[r["pair_id"]]:
            r["side"] = "front"
    dup = {}
    for r in rows:
        dup.setdefault(r["sha256"], []).append(r["file"])

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out + ".json", "w", encoding="utf-8") as f:
        json.dump({"folder": a.folder, "note": "originals are never modified; fill the empty columns",
                   "photos": rows}, f, ensure_ascii=False, indent=1)
    with open(a.out + ".csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS)
        wr.writeheader()
        wr.writerows(rows)

    pairs = sum(1 for k, v in sides.items() if {"front", "back"} <= v)
    nob = [k for k, v in sides.items() if v == {"front"} or v == {""}]
    print("%d files, %d front/back pairs, %d without a scanned back" % (len(rows), pairs, len(nob)))
    for h, fl in dup.items():
        if len(fl) > 1:
            print("duplicate content: %s" % ", ".join(fl))
    print("wrote %s.json and %s.csv" % (a.out, a.out))
    if a.show:
        for r in rows:
            print("%-40s %-6s %sx%s %s" % (r["file"][:40], r["side"] or "-", r["width"] or "?", r["height"] or "?", r["exif_scan_date"] or "-"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
