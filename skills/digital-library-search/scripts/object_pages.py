#!/usr/bin/env python3
"""Read one object of Polona, and save full-size page pictures from Polona and the dLibra libraries.

  polona_id(link)                          (object id, scan number of ?page= or None), or None: not a Polona link
  polona_item(http, oid)                   title, date, scans; the same keys as dlibra_client.item
  polona_text(http, oid, find=, pages=)    dlibra_client.Pages, from Polona's own text search
  polona_images(http, oid, pages)          pictures through the IIIF manifest
  dlibra_images(http, lib, eid, pages)     pictures from the file the library shows to readers (PDF, DjVu, JPG)

A "page" is the scan's number in the object, counted from 1; Polona's own ?page= counts from 0. Checked Dec 2026, see
references/dlibra-api.md. PDF needs pdftoppm (poppler), DjVu needs ddjvu (djvulibre).
Not run directly: use library_search.py page / text / item. `python3 object_pages.py --help` prints this text.
"""
import argparse
import glob
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dlibra_client as client  # noqa: E402
from portal_common import FetchError, WallError, clean_html  # noqa: E402

POLONA = "https://polona.pl/api/search-service"
LISTED = 1000           # pages per answer of Polona's text search (3.5 MB, 0.7 s)
LISTS = 5               # such answers per question
SMALL = 1000            # a page narrower than this is hard to read and usually a preview
DPI = 300
MAX_PIXELS = 100_000_000        # 3 bytes each when drawn; a broadsheet page at 300 dpi has 35 million
MAX_SHARED = 4          # shared files of a DjVu page; real ones name one
INSTALL = {"pdftoppm": "poppler", "ddjvu": "djvulibre"}


# ------------------------------------------------------------------ Polona

def polona_id(link):
    u = urllib.parse.urlsplit(str(link).strip())
    if not re.fullmatch(r"(www\.)?polona\.pl", (u.hostname or "").lower()):
        return None
    m = re.search(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", u.path, re.I)
    if not m:
        raise ValueError(f"no object id in {link}: use the link https://polona.pl/item-view/<id>?page=N")
    page = (urllib.parse.parse_qs(u.query).get("page") or [""])[0]
    return m.group(0).lower(), int(page) + 1 if page.isdigit() else None


def polona_url(oid, page=1):
    return f"https://polona.pl/item-view/{oid}?page={page - 1}"


def _words(value):
    """IIIF 3 {"pl": ["x"]}, IIIF 2 "x" or [{"@value": "x"}] -> "x"."""
    if isinstance(value, dict):
        value = value["@value"] if "@value" in value else next((v for v in value.values() if v), "")
    if isinstance(value, list):
        return "; ".join(x for x in map(_words, value) if x)
    return clean_html(str(value or ""))


def _picture(node):
    """Full-size address of an IIIF 3 body or IIIF 2 resource."""
    here = str(node.get("id") or node.get("@id") or "")
    if re.search(r"/full/(max|full)/0/", here):
        return here
    service = node.get("service") or {}
    service = (service[0] if service else {}) if isinstance(service, list) else service
    base = service.get("id") or service.get("@id") or ""
    return base.rstrip("/") + "/full/max/0/default.jpg" if base else here


def polona_manifest(http, oid):
    """{"title", "meta": {label: value}, "pages": [{"label", "image", "width"}]}; reads IIIF 3 and IIIF 2."""
    url = f"{POLONA}/search/iiif/{oid}/manifest.json"
    d = http.get_json(url)
    pages = []
    try:
        canvases = d["items"] if "items" in d else d["sequences"][0]["canvases"]
        for c in canvases:
            node = c["items"][0]["items"][0]["body"] if "items" in c else c["images"][0]["resource"]
            pages.append({"label": _words(c.get("label")), "image": _picture(node), "width": node.get("width") or c.get("width")})
    except (KeyError, IndexError, TypeError, AttributeError):
        http.forget(url)
        raise FetchError(url, "Polona's page list has an unknown form")
    if not pages:
        raise FetchError(polona_url(oid), "Polona lists no pages of this object")
    return {"title": _words(d.get("label")), "pages": pages,
            "meta": {_words(m.get("label")): _words(m.get("value")) for m in d.get("metadata") or []}}


def polona_item(http, oid):
    m = polona_manifest(http, oid)
    meta = m["meta"]
    return {"title": m["title"], "date": meta.get("Data powstania", ""), "description": meta.get("Adres wydawniczy", ""),
            "creator": meta.get("Autor") or meta.get("Autor korporatywny", ""), "type": meta.get("Gatunek", ""),
            "rights": meta.get("Prawa autorskie", ""), "pages": len(m["pages"]), "url": polona_url(oid), "edition_id": oid,
            "files": [{"url": p["image"], "label": f"scan {n}" + (f", p. {p['label']}" if p["label"] else ""),
                       "mime": "image/jpeg"} for n, p in enumerate(m["pages"], 1)], "metadata": meta}


def _polona_hits(http, oid, title, query, enough=None):
    """({scan number: (content id, highlights)}, all read?) of one object. The text search can't be limited to an object,
    only to a title; the hits of other objects are dropped."""
    body = {"searchOperator": "AND", "filters": {"keywordFilters": {"copyright": ["false"]}, "temporalFilters": None},
            "fieldQueries": {"title": [{"mode": "AND", "query": title}]}}
    out = {}
    for n in range(LISTS):
        d = http.post_json(f"{POLONA}/fulltext/polona/fulltext/{n}/{LISTED}", body, params={"query": query, "sort": "RELEVANCE"})
        for h in d.get("hits") or []:
            if h.get("objectId") == oid:
                out[int(h.get("pageNumber") or 0) + 1] = (h.get("contentId"), [clean_html(x) for x in h.get("highlights") or []])
        if (n + 1) * LISTED >= (d.get("totalElements") or 0) or (enough and enough <= set(out)):
            return out, True
    return out, False


def _polona_queries(find):
    """Polona knows no OR next to other words, so every alternative is a question of its own."""
    text = client.find_query(find)
    if re.search(r"\([^)]*\sOR\s[^)]*\)\s*\S|\S\s*(?<!OR)\s\([^)]*\sOR\s", text):
        raise ValueError("Polona can't combine (a OR b) with other words: give each combination its own --find")
    return [q for q in (re.sub(r"~\d+|[()]|\bAND\b", " ", p).strip() for p in re.split(r"\s+OR\s+", text)) if q]


def polona_text(http, oid, *, find=None, pages=None, max_pages=client.MAX_PAGE_FILES):
    want, m = client._pages_arg(pages), polona_manifest(http, oid)
    title, total, whole, hits = m["title"], len(m["pages"]), True, {}
    if want:
        want = {n for n in want if n <= total}
        if not want:                    # an empty set would mean "every page" below
            out = client.Pages()
            out.total = total
            return out
    if find:
        for q in _polona_queries(find):
            got, done = _polona_hits(http, oid, title, q)
            whole = whole and done
            for n, (cid, marks) in got.items():
                hits.setdefault(n, (cid, []))[1].extend(marks)
    done = True
    if not hits or not find:        # is there any text at all? No hits in an object without text is no answer
        listed, done = _polona_hits(http, oid, title, "*", None if find else want)
        if not find:
            hits = listed
        if not listed:
            if not done:
                raise FetchError(polona_url(oid), "too many objects share this title: open the page")
            raise FetchError(polona_url(oid), "Polona's text search does not have this object (no text, or in copyright)")
    nums = [n for n in sorted(hits) if not want or n in want]
    out, down = client.Pages(), 0
    out.total, out.limit, out.unread, out.failed = total, max_pages, nums[max_pages:], []
    read, first = [], None
    for i, n in enumerate(nums[:max_pages]):
        cid, marks = hits[n]
        text = " … ".join(dict.fromkeys(marks))
        try:
            page = client._tidy(http.get_text(f"{POLONA}/fulltext/polona/fulltext/content/single/{oid}/{cid}"))
            down = 0
            # a page the library found through another word form is still shown, with the library's own passage
            text = next((t for _n, t in client.find_passages({n: page}, find)), text or page[:400]) if find else page
            read.append(n)
        except (FetchError, WallError) as e:
            first, down = first or e, down + 1
            out.failed.append(n)
            if down == 2 or isinstance(e, WallError):
                out.unread = nums[i + 1:max_pages] + out.unread
                break
            if not text:
                continue
        if text:
            out.append({"page": n, "text": text, "url": polona_url(oid, n)})
    if first and not out:
        raise first
    out.searched = read
    if find and (out.unread or out.failed):     # Polona searched the whole object, only the reading is partial
        out.message = f"The words are on pages {client.spans(nums)}; read here: {client.spans(read) or 'none'}."
        if out.failed:
            out.message += f" Could not be read: {client.spans(out.failed)}."
        if out.unread:
            out.message += f" Next: --pages {client.spans(out.unread[:max_pages])}"
    if not whole or not done:
        out.message = (out.gap() + " Polona has more pages under this title than were listed, so this is NOT a negative: "
                       "narrow the words or open the page.").strip()
    elif not find and want and want - set(hits):
        out.message = f"{out.gap()} No text on scan(s) {client.spans(want - set(hits))}.".strip()
    return out


# ------------------------------------------------------------------ pictures

def image_size(data):
    """(width, height) of a PNG, JPEG or TIFF, else None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                return None
            kind = data[i + 1]
            if kind == 0xFF or kind == 1 or 0xD0 <= kind <= 0xD8:
                i += 1 if kind == 0xFF else 2
                continue
            if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    if data[:4] in (b"II*\0", b"MM\0*"):
        e = "<" if data[:2] == b"II" else ">"
        try:
            at, tags = struct.unpack(e + "I", data[4:8])[0], {}
            for k in range(struct.unpack(e + "H", data[at:at + 2])[0]):
                p = at + 2 + 12 * k
                tag, typ = struct.unpack(e + "HH", data[p:p + 4])
                tags[tag] = struct.unpack(e + ("H" if typ == 3 else "I"), data[p + 8:p + (10 if typ == 3 else 12)])[0]
            return tags[256], tags[257]
        except (struct.error, KeyError):
            return None
    return None


def ppm_to_png(data):
    """PNG of a binary PPM (what ddjvu writes); grey pages become grey."""
    m = re.match(rb"P6\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+255\s", data)
    if not m:
        raise ValueError("not a binary PPM")
    w, h, pix, depth = int(m.group(1)), int(m.group(2)), data[m.end():], 3
    if pix[0::3] == pix[1::3] == pix[2::3]:
        pix, depth = pix[0::3], 1
    step = w * depth
    rows = b"".join(b"\0" + pix[i * step:(i + 1) * step] for i in range(h))

    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if depth == 3 else 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def _need(tool, url):
    if not shutil.which(tool):
        raise client.ToolMissing(url, f"page pictures need {tool}: install {INSTALL[tool]}, or open the file by hand")


def _call(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, timeout=180).stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError):
        return ""


def _drawable(url, w, h, hint=""):
    if w * h > MAX_PIXELS:
        raise FetchError(url, f"the page would be {int(w)} x {int(h)} px, too large to draw{hint}")


def _drawn(url, path, limit=MAX_PIXELS * 3 + 1000):
    if os.path.getsize(path) > limit:
        raise FetchError(url, "the drawn page is too large to read")
    with open(path, "rb") as f:
        return f.read()


def pdf_picture(path, n, url, dpi=DPI):
    """(PNG, pixels across the page that the scan inside really has, or None)."""
    _need("pdftoppm", url)
    size = re.search(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+)", _call(["pdfinfo", "-f", str(n), "-l", str(n), path]), re.M) \
        if shutil.which("pdfinfo") else None
    if size:
        _drawable(url, *(float(x) * dpi / 72 for x in size.groups()), ": try a lower --dpi")
    with tempfile.TemporaryDirectory() as tmp:
        _call(["pdftoppm", "-r", str(dpi), "-f", str(n), "-l", str(n), "-png", path, os.path.join(tmp, "p")])
        made = glob.glob(os.path.join(tmp, "p*.png"))
        if not made:
            raise FetchError(url, f"pdftoppm could not draw page {n}")
        data = _drawn(url, made[0])
    # a page often has a poor colour layer and a sharp mask: the widest layer says how good the scan is
    rows = [r.split() for r in _call(["pdfimages", "-list", "-f", str(n), "-l", str(n), path]).splitlines()[2:]] \
        if shutil.which("pdfimages") else []
    widths = [int(r[3]) for r in rows if len(r) > 4 and r[3].isdigit()]
    return data, max(widths) if len(widths) in (1, 2, 3) else None      # many strips or tiles: no single width


def _page_total(path):
    m = re.search(r"^Pages:\s+(\d+)", _call(["pdfinfo", path]), re.M) if shutil.which("pdfinfo") else None
    return int(m.group(1)) if m else None


def _djvu_total(data):
    """Pages of a DjVu file: 1, or the pages listed in a bundled one; None when it can't be told."""
    if data[12:16] == b"DJVU":
        return 1
    if not shutil.which("djvudump"):
        return None
    out = client._with_file(data, ".djvu", lambda p: _call(["djvudump", p]))
    m = re.search(r"(\d+) pages?\)", out)
    return int(m.group(1)) if m else None


def _shared_parts(data):
    """Names of the shared files a one-page DjVu refers to (INCL chunks)."""
    out, i = [], 16
    while data[:8] == b"AT&TFORM" and data[12:16] == b"DJVU" and i + 8 <= len(data):
        n = struct.unpack(">I", data[i + 4:i + 8])[0]
        if data[i:i + 4] == b"INCL":
            out.append(data[i + 8:i + 8 + n].decode("utf-8", "replace").strip("\0 \n"))
        i += 8 + n + (n & 1)
    out = dict.fromkeys(x for x in out if x and x not in (".", "..") and not re.search(r"[/\\\0]", x))
    return list(out)[:MAX_SHARED]


def djvu_picture(http, data, n, url, max_mb=client.MAX_MB, own_file=False):
    """PNG of page n. own_file: a one-page file of a set; the shared files it names are fetched next to it."""
    _need("ddjvu", url)
    sizes = [struct.unpack(">HH", x) for x in re.findall(rb"INFO\0\0\0\x0a(.{4})", data, re.S)]       # one per page
    if sizes:
        _drawable(url, *(sizes[n - 1] if n <= len(sizes) else max(sizes)))
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as drawn:
        for name in _shared_parts(data) if own_file else []:
            try:
                part = client._download(http, client._page_urls(url, [name])[0], max_mb)
            except FetchError:
                continue                    # ddjvu says below whether it can do without
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(part)
        src, out = os.path.join(tmp, "page-to-draw.djvu"), os.path.join(drawn, "page.ppm")    # apart from the fetched files
        with open(src, "wb") as f:
            f.write(data)
        _call(["ddjvu", "-format=ppm", f"-page={n}", src, out])
        try:
            return ppm_to_png(_drawn(url, out))
        except (OSError, ValueError):
            raise FetchError(url, f"ddjvu could not draw page {n}")


def _result(n, data, url, label="", scan_width=None):
    kind = "png" if data[:4] == b"\x89PNG" else "jpg" if data[:2] == b"\xff\xd8" else \
        "tif" if data[:4] in (b"II*\0", b"MM\0*") else None
    if not kind:
        raise FetchError(url, "the answer is not a picture")
    return {"page": n, "data": data, "ext": kind, "size": image_size(data), "scan_width": scan_width, "label": label, "url": url}


def polona_images(http, oid, pages, max_mb=client.MAX_MB):
    """A dict per page (see _result), or {"page", "error"}."""
    m = polona_manifest(http, oid)

    def draw(n):
        if n > len(m["pages"]):
            return {"page": n, "error": f"the object has {len(m['pages'])} scans"}
        p = m["pages"][n - 1]
        if not re.match(r"https://polona\.pl/", p["image"]):
            return {"page": n, "error": f"the picture is on another site: {p['image'][:120]}"}
        return _result(n, client._download(http, p["image"], max_mb), polona_url(oid, n), p["label"])
    return _each(pages, draw)


def _each(pages, draw):
    """[draw(page), ...]. A page that fails becomes {"page", "error"}; two in a row, or a wall, end the run."""
    out, first, down = [], None, 0
    for i, n in enumerate(pages):
        try:
            out.append(draw(n))
            down = 0
        except client.ToolMissing:
            raise
        except (FetchError, WallError) as e:
            first, down = first or e, down + 1
            out.append({"page": n, "error": re.sub(r": https?://\S+$", "", str(e))})
            if down == 2 or isinstance(e, WallError):
                out += [{"page": x, "error": "not asked, the site stopped answering"} for x in pages[i + 1:]]
                break
    if first and not any("data" in x for x in out):
        raise first
    return out


def dlibra_images(http, lib, eid, pages, max_mb=client.MAX_MB, dpi=DPI):
    link, err = client.item_url(lib, eid), None
    for source in client._text_files(http, lib, eid, set(pages), images=True):
        try:
            return _source_images(http, source, pages, link, max_mb, dpi)
        except FetchError as e:             # a DjVu that can't be drawn: the PDF may work
            err = err or e
    raise err or FetchError(link, "no file to read")


def _source_images(http, source, pages, link, max_mb, dpi):
    if isinstance(source, str):
        tool = {"pdf": "pdftoppm", "djvu": "ddjvu"}.get(client._ext(source))
        if tool:
            _need(tool, source)             # before a large download
        data = client._download(http, source, max_mb)
        parts = [f for _n, f in client._unzip(data, source, max_mb)] if data[:4] == b"PK\x03\x04" else [data]
        names = client.djvu_index(data) if data[:4] == b"AT&T" else None
        if names is None:
            return _each(pages, lambda n: _from_file(http, parts, n, source, link, max_mb, dpi))
        source = client._page_urls(source, names)

    def draw(n):
        if n > len(source):
            return {"page": n, "error": f"the object has {len(source)} scans"}
        u = source[n - 1]
        data = client._download(http, u, max_mb)
        return _result(n, djvu_picture(http, data, 1, u, max_mb, own_file=True) if data[:4] == b"AT&T" else data, link)
    return _each(pages, draw)


def _from_file(http, parts, n, url, link, max_mb, dpi):
    left = n
    for data in parts:
        if b"%PDF-" in data[:1024]:
            fd, path = tempfile.mkstemp(suffix=".pdf")
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(data)
                total = _page_total(path)
                if total is None or left <= total:
                    picture, width = pdf_picture(path, left, url, dpi)
                    return _result(n, picture, link, scan_width=width)
            finally:
                os.unlink(path)
        elif data[:4] == b"AT&T":
            total = _djvu_total(data)
            if total is None or left <= total:
                return _result(n, djvu_picture(http, data, left, url, max_mb), link)
        elif image_size(data):
            total = 1
            if left == 1:
                return _result(n, data, link)
        else:
            raise FetchError(url, "neither PDF, DjVu nor a picture")
        left -= total
    return {"page": n, "error": f"the object has {n - left} scans"}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
