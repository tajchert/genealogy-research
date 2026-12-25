#!/usr/bin/env python3
"""Shared plumbing for automated portal search (old-photo-search and newspaper-archive-search).

This file is copied identically into both skills (scripts/check-shared.sh enforces it).
Portal adapters live in scripts/portals/<id>.py and are auto-discovered by load_portals().

Contract (do not change without updating every adapter):
  Hit                     one search result (dataclass, see fields below)
  WallError(url)          bot wall / CAPTCHA detected: stop that portal, hand the URL to the user
  BrowserUnavailable      Playwright missing; portals with needs="browser" are skipped
  FetchError(url)         gave up after retries (attribute .slow=True when it was timeouts/5xx/429)
  BusyError(url)          a FetchError: another run on this computer kept asking the same site
  Http(...)               one per run: per-host pacing, retries/backoff, on-disk cache, wall detection,
                          offline fixture replay (tests) and fixture recording
  detect_wall(body, headers) -> bool
  load_portals(kind) -> {id: module}
  write_outputs(hits, json_path=None, md_path=None) -> markdown table
  append_findings(findings_path, log_entries, sources=None, records=None)
  match_spans(text, persons, places) -> (level, spans)   name relevance of a text (OCR tolerant)
  classify_kind(text, default) -> photo|postcard|other   map/document words demote "photo" to "other"
  http.note(msg)          adapter says "this run was partial" (shown in the status line and findings log)
  Query(...)              portal-neutral advanced query (terms, groups, phrases, near, dates, filters, sort)
  query_to_text(q)        human-readable form for logs
  compile_for(mod, q)     the adapter's compile_query(q), or a generic fallback for adapters without one
  post_filter(q, hits, text_of=None, features=None, strict=False)   MARK (pass|fail:<f>|unchecked) hits for features
                               the portal could not apply; strict drops the fails. recheck(hit, text) after a fetch

Adapter module:
  PORTAL = {"id", "name", "kinds": ["photo"|"newspaper"], "regions", "needs": "api"|"browser"|"key"|"manual",
            "key_env", "status", "manual_url": "...{q}...", optional "syntax": {"or": "OR"|None,
            "wildcard": "*"|None, "phrase": True, "max_terms": 6}}
  search(http, query, *, years=None, place=None, limit=20[, mode="photo"|"newspaper"][, q=None]) -> list[Hit]
      years is (start, end) with ints or None; mode and q are passed only if the signature accepts them.
      When q (a Query) is given, the adapter sends compile_query(q) and ignores query/years/place.
  fetch_text(http, hit) -> str            optional: OCR/full text of the hit page
  optional advanced search:
  PORTAL["capabilities"] = {"phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day",
                            "date_year", "title", "pub_place", "language", "region", "sort"}  (proved subset)
  compile_query(q[, mode]) -> {"query": native query text, "params": dict | [(k, v)], "body": json (POST),
                               "unsupported": [feature, ...], "url": manual URL for the user (optional)}
      pure function (no network); features in "unsupported" are applied by post_filter in the runner.
  A file can hold several portals: ADAPTERS = [objects with the PORTAL, search ... of an adapter module].

Standard library only. Playwright is optional:
  pip install playwright && python -m playwright install chromium
Not meant to be run directly; `python3 portal_common.py --help` prints this text.
"""
import argparse
import contextlib
import datetime as _dt
import gzip
import hashlib
import importlib.util
import inspect
import json
import os
import queue
import re
import socket
import ssl
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import zlib
from dataclasses import asdict, dataclass, field
from typing import Any

try:
    import fcntl
except ImportError:         # Windows: runs on the same computer don't take turns
    fcntl = None

HERE = os.path.dirname(os.path.abspath(__file__))
# robots.txt approach, chosen by the user (SKILL.md "Automation approach"; CLI --robots):
#   strict   honour every robots.txt rule that applies to us (incl. "User-agent: *" path rules and APIs)
#   explicit stop only where robots.txt names this tool / Claude's user agents, or closes the whole site (default)
#   ignore   don't read robots.txt at all (the user takes responsibility); bot walls / CAPTCHAs still stop a portal
ROBOTS_MODES = ("strict", "explicit", "ignore")
ROBOTS_MODE = "explicit"

USER_AGENT = "Mozilla/5.0 (compatible; genealogy-research-skill/1.0; polite research tool)"
# answers and host locks live outside the user's project, shared by every run on this computer
CACHE_ROOT = os.environ.get("GENEALOGY_CACHE_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "genealogy-research")
CACHE_DIR = os.path.join(CACHE_ROOT, "portals")
PATIENT_TIMEOUT = 300   # --patient: seconds per request / grace for slow sub-portals
LOCK_WAIT, LOCK_SAY = 180, 10     # seconds to wait for another run's request to the same site; say so after
CERT_HINT = ("Several sites failed on certificates: this Python probably has no list of trusted authorities. Run the script "
             "with another python3, or set SSL_CERT_FILE=/path/to/cacert.pem. Never switch the check off.")
PLAYWRIGHT_HINT = "pip install playwright && python -m playwright install chromium"


# ----------------------------------------------------------------------------- data

@dataclass
class Hit:
    portal: str
    query: str
    title: str
    url: str
    date: str = ""            # as given by the portal
    kind: str = "other"       # photo | postcard | newspaper-page | issue | article | other
    snippet: str = ""         # OCR context around the hit, or description
    image_url: str = ""
    iiif_manifest: str = ""
    holder: str = ""
    signature: str = ""
    rights: str = ""
    page: str = ""            # page/issue reference for newspapers
    extra: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


@dataclass
class BrowserResult:
    html: str
    text: str
    json_responses: list = field(default_factory=list)   # [(url, parsed_json), ...]
    url: str = ""                                        # final URL after redirects
    extra: Any = None                                    # return value of on_page(page), if given


class WallError(Exception):
    """Bot wall / challenge page. Never try to get past it: stop the portal and give the user `url`."""

    def __init__(self, url, msg="bot wall / challenge detected"):
        super().__init__(f"{msg}: {url}")
        self.url = url


class BrowserUnavailable(Exception):
    """Playwright (or its Chromium) is not installed."""


class FetchError(Exception):
    """Request failed for good. `slow` is True when the failures were timeouts / 5xx / 429."""

    def __init__(self, url, msg, slow=False, status=None, tries=1):
        super().__init__(f"{msg}: {url}")
        self.url, self.slow, self.status, self.tries = url, slow, status, tries
        self.body = ""          # start of the error reply, when there was one


class BusyError(FetchError):
    """Another run on this computer held this site for longer than LOCK_WAIT."""

    def __init__(self, url):
        super().__init__(url, "busy: another run on this computer is asking this site, try again when it is done", slow=True)


def _is_cert_error(e):
    e = getattr(e, "reason", e)
    return isinstance(e, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e)


class OfflineMiss(FetchError):
    """Offline mode and no fixture for this request."""


# ----------------------------------------------------------------------------- wall detection

_WALL_BODY = [
    r"_Incapsula_Resource", r"Incapsula incident ID", r"Request unsuccessful\. Incapsula",
    r"<title>\s*Just a moment\.\.\.\s*</title>", r"cf-browser-verification", r"challenge-platform/(?!(?:h/\w+/)?scripts/jsd)",
    # (Cloudflare adds challenge-platform/scripts/jsd to normal pages too: not a wall)
    r"cf_chl_opt", r"Attention Required! \| Cloudflare", r"cf-error-details",
    r"<title>\s*Access denied", r"<title>\s*Access Denied", r"<title>[^<]*captcha", r"datadome",
    r"geo\.captcha-delivery\.com", r"hcaptcha\.com/1/api\.js", r"Please verify you are a human",
    r"Pardon Our Interruption", r"/_sec/cp_challenge", r"perimeterx", r"px-captcha",
    r"Making sure you(?:&#39;|')re not a bot", r"anubis_challenge", r"within\.website/x/cmd/anubis",  # Anubis PoW
    r"<title>\s*High Load - Verifying Browser",     # FBC proof of work, served with 200
]
_WALL_RE = re.compile("|".join(_WALL_BODY), re.I)
_RECAPTCHA_RE = re.compile(r"g-recaptcha|recaptcha/api\.js|recaptcha/enterprise\.js", re.I)


def detect_wall(body, headers=None):
    """True if the response looks like a bot wall / CAPTCHA / challenge rather than content."""
    headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
    if headers.get("cf-mitigated", "").lower() == "challenge":
        return True
    if not body:
        return False
    head = body[:60000] if isinstance(body, str) else ""
    if _WALL_RE.search(head):
        return True
    # reCAPTCHA on a small page with little else = a challenge page (big pages may embed it in a form)
    if _RECAPTCHA_RE.search(head) and len(re.sub(r"<[^>]+>|\s+", "", head)) < 3000:
        return True
    return False


# ----------------------------------------------------------------------------- HTTP

def _canon_url(url, params):
    if params:
        items = sorted((k, str(v)) for k, v in (params.items() if isinstance(params, dict) else params)
                       if v is not None)
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(items)
    return url


def request_key(method, url, body=None):
    """Hash used for the cache and for offline fixtures. url must already include params."""
    if body is not None and not isinstance(body, (bytes, str)):
        body = json.dumps(body, sort_keys=True, ensure_ascii=False)
    if isinstance(body, bytes):
        body = body.decode("utf-8", "replace")
    raw = f"{method.upper()} {url}\n{body or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


ROBOTS_REFUSED = object()


def robots_allows(rp, url, agents, mode="explicit"):
    """robots.txt policy (see ROBOTS_MODES and Http._robots_ok). rp: a parsed RobotFileParser, None (no rules)
    or ROBOTS_REFUSED (robots.txt is behind a bot wall or answered 401/403: "strict" reads that as "no")."""
    if rp is ROBOTS_REFUSED:
        return mode != "strict"
    if rp is None or mode == "ignore":
        return True
    if mode == "strict":
        return all(rp.can_fetch(a, url) for a in agents)
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(parts.path or "/") + ("?" + parts.query if parts.query else "")
    for entry in list(rp.entries) + ([rp.default_entry] if rp.default_entry else []):
        names = {ua.lower().split("/")[0].strip() for ua in entry.useragents}
        if names & set(agents) and not entry.allowance(path):
            return False
        if "*" in names and not entry.allowance("/") and not entry.allowance(path):
            return False                                   # whole site closed to every agent
    return True


def _check_scheme(url):
    """Only web addresses are ever requested: no file:, ftp: or data: from a library's answer or a redirect."""
    if urllib.parse.urlsplit(url).scheme.lower() not in ("http", "https"):
        raise FetchError(url, "refused: only http and https addresses are requested")


class _Redirects(urllib.request.HTTPRedirectHandler):
    """A redirect to another host is checked against that host's robots.txt and paced before it is fetched."""

    def __init__(self, http):
        self.http = http

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            _check_scheme(newurl)
            if urllib.parse.urlsplit(newurl).netloc.lower() != urllib.parse.urlsplit(req.full_url).netloc.lower():
                self.http._robots_check(newurl)
                self.http._pace(newurl)
        except Exception:
            fp.close()
            raise
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Http:
    """One per run. Thread-safe; pacing is per host.

    lock_dir     folder of per-host lock files: runs on this computer then ask a host one after the other, with the
                 pause between them (None, or no fcntl = this run only). The system frees the lock of a run that dies
    cache_dir    on-disk response cache (None = no cache); entries expire after cache_ttl seconds
    offline      replay fixtures only (no network): files <fixtures_dir>/*/<key>.json
    record_dir   also save every live response as a fixture: <record_dir>/<portal>/<key>.json
    backoff      sleeps between retries (seconds); tests pass (0, 0, 0)
    """

    def __init__(self, cache_dir=None, min_interval=1.0, timeout=90, retries=3, offline=False,
                 fixtures_dir=None, record_dir=None, backoff=(10, 30, 60), cache_ttl=7 * 86400,
                 user_agent=USER_AGENT, verbose=False, patient=False, robots=None, lock_dir=None):
        self.cache_dir, self.min_interval, self.timeout, self.retries = cache_dir, min_interval, timeout, retries
        self.offline, self.fixtures_dir, self.record_dir = offline, fixtures_dir, record_dir
        self.backoff, self.cache_ttl, self.user_agent, self.verbose = tuple(backoff), cache_ttl, user_agent, verbose
        self._host_lock = threading.Lock()
        self._host_locks = {}
        self.lock_dir = lock_dir if fcntl else None
        self._lock_fds = {}             # host -> open lock file, while this run holds it
        self.busy = set()               # hosts another run is asking while we wait
        self._last = {}
        self._local = threading.local()
        self.patient = patient          # --patient: adapters may wait longer for slow portals
        self.notes = {}                 # portal id -> [partial-run notes] (see note())
        self._notes_lock = threading.Lock()
        self._browser = None
        self.robots = robots or ROBOTS_MODE      # robots.txt approach for live requests (see ROBOTS_MODES)
        self._robots = {}
        self._crawl_delay = {}                   # host -> robots.txt Crawl-delay for us, capped at 10 s
        self.stats = {"requests": 0, "cache_hits": 0, "retries": 0}
        self._opener = urllib.request.build_opener(_Redirects(self))
        if offline and not fixtures_dir:
            raise ValueError("offline=True needs fixtures_dir")

    # -- portal context (used for fixture recording paths and log lines)
    def set_portal(self, portal_id):
        self._local.portal = portal_id

    @property
    def portal(self):
        return getattr(self._local, "portal", None)

    def note(self, msg):
        """Record that the current portal's answer is partial (e.g. slow libraries left out)."""
        with self._notes_lock:
            self.notes.setdefault(self.portal, []).append(msg)

    def take_notes(self, portal_id=None):
        with self._notes_lock:
            return self.notes.pop(portal_id or self.portal, [])

    # -- public API
    def get_text(self, url, params=None, headers=None):
        return self._request("GET", _canon_url(url, params), None, headers)["body"]

    def get_json(self, url, params=None, headers=None):
        h = {"Accept": "application/json"}
        h.update(headers or {})
        return self._json("GET", _canon_url(url, params), None, h, url)

    def post_json(self, url, json_body=None, params=None, headers=None):
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        h.update(headers or {})
        return self._json("POST", _canon_url(url, params), json_body, h, url)

    def _json(self, method, full_url, body, headers, url):
        resp = self._request(method, full_url, body, headers)
        try:
            return _parse_json(resp, url)
        except FetchError:
            self.forget(full_url, body=body, method=method)
            raise

    def get_bytes(self, url, params=None, headers=None, max_bytes=60_000_000):
        """GET a binary file (PDF, DjVu, image, zip) -> (bytes, content_type). Paced, robots-checked, retried,
        never cached; not recorded as a fixture (offline raises OfflineMiss). HTML answers are wall-checked."""
        url = _canon_url(url, params)
        _check_scheme(url)
        if self.offline:
            raise OfflineMiss(url, "binary downloads have no fixtures")
        self._robots_check(url)
        hdrs = {"User-Agent": self.user_agent, "Accept": "*/*", **(headers or {})}
        err, status = "failed", None
        for attempt in range(self.retries + 1):
            if attempt:
                self.stats["retries"] += 1
                time.sleep(self.backoff[min(attempt - 1, len(self.backoff) - 1)] if self.backoff else 0)
            try:
                with self._turn(url), self._opener.open(urllib.request.Request(url, headers=hdrs),
                                                        timeout=self.timeout) as r:
                    raw, ctype = r.read(max_bytes + 1), r.headers.get("Content-Type", "")
                    rh = dict(r.headers.items())
            except urllib.error.HTTPError as e:
                err, status = f"HTTP {e.code}", e.code
                eh = dict(e.headers.items()) if e.headers else {}
                try:
                    page = e.read(200_000)
                except Exception:
                    page = b""
                finally:
                    e.close()
                if detect_wall(_decode(page, eh), eh):     # a challenge is not a slow server: no retries
                    raise WallError(url)
                if status != 429 and status < 500:
                    raise FetchError(url, err, status=status, tries=attempt + 1)
                continue
            except (urllib.error.URLError, OSError) as e:
                if _is_cert_error(e):
                    raise FetchError(url, f"certificate error: {getattr(e, 'reason', e)}", tries=attempt + 1)
                err, status = f"network error: {e}", None
                continue
            if len(raw) > max_bytes:
                raise FetchError(url, f"file larger than {max_bytes // 1_000_000} MB, open it in a browser")
            if "html" in ctype and detect_wall(_decode(raw, rh), rh):
                raise WallError(url)
            return raw, ctype
        raise FetchError(url, f"{err} (slow - retried {self.retries}x)", slow=True, status=status, tries=self.retries + 1)

    def forget(self, url, params=None, body=None, method="GET"):
        """Drop the cached reply of a request, so a broken 200 answer isn't replayed for a week."""
        if self.cache_dir:
            try:
                os.remove(self._cache_path(request_key(method, _canon_url(url, params), body)))
            except OSError:
                pass

    def post_form(self, url, data, params=None, headers=None):
        """POST application/x-www-form-urlencoded; returns text. (Optional extra, not in the brief.)"""
        h = {"Content-Type": "application/x-www-form-urlencoded"}
        h.update(headers or {})
        return self._request("POST", _canon_url(url, params), urllib.parse.urlencode(data), h)["body"]

    def browser(self, url, wait="networkidle", timeout=120_000, capture_json=True, on_page=None):
        """Render url in headless Chromium. Returns BrowserResult(html, text, json_responses, url, extra).

        on_page(page) (optional) runs after load in the browser thread (click, scroll, read DOM);
        its return value is BrowserResult.extra (must be JSON-serialisable for fixtures).
        Raises BrowserUnavailable or WallError. One browser per Http, closed by close().
        """
        key = request_key("BROWSER", url, {"wait": wait, "on_page": bool(on_page)})
        if self.offline:
            fx = self._fixture_read(key, url)
            return BrowserResult(fx["html"], fx["text"], [tuple(x) for x in fx.get("json_responses", [])],
                                 fx.get("url", url), fx.get("extra"))
        _check_scheme(url)
        self._robots_check(url)
        if self._browser is None:
            with self._host_lock:
                if self._browser is None:
                    self._browser = _BrowserWorker()
        with self._turn(url):
            res = self._browser.call(_render, url, wait, timeout, capture_json, on_page)
        if detect_wall(res.html, {}):
            raise WallError(url)
        if self.record_dir:
            self._fixture_write(key, {"request": {"method": "BROWSER", "url": url}, "html": res.html,
                                      "text": res.text, "json_responses": res.json_responses,
                                      "url": res.url, "extra": res.extra})
        return res

    def close(self):
        if self._browser is not None:
            self._browser.stop()
            self._browser = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # -- internals
    @contextlib.contextmanager
    def _hold(self, url):
        """Keep the host for this thread and, with lock_dir, for this run. Yields the open lock file or None."""
        host = urllib.parse.urlsplit(url).netloc.lower()
        with self._host_lock:
            lock = self._host_locks.setdefault(host, threading.RLock())
        end = time.monotonic() + LOCK_WAIT
        if not lock.acquire(timeout=LOCK_WAIT if self.lock_dir else -1):
            raise BusyError(url)
        try:
            if not self.lock_dir or host in self._lock_fds:
                yield self._lock_fds.get(host)
                return
            fd = self._lock_host(host, url, end)
            self._lock_fds[host] = fd
            try:
                yield fd
            finally:
                del self._lock_fds[host]
                if fd is not None:
                    os.close(fd)            # frees the lock
        finally:
            lock.release()

    def _lock_host(self, host, url, end):
        """The locked file of the host; None when the folder can't be used (then only this run is paced)."""
        fd = None
        try:
            os.makedirs(self.lock_dir, exist_ok=True)
            fd = os.open(os.path.join(self.lock_dir, re.sub(r"[^a-z0-9.-]", "_", host)), os.O_RDWR | os.O_CREAT, 0o600)
            say = time.monotonic() + LOCK_SAY
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    return fd
                except BlockingIOError:
                    self.busy.add(host)
                if time.monotonic() >= end:
                    raise BusyError(url)
                if time.monotonic() >= say:
                    say = end + 1
                    print(f"  {host}: waiting for another run on this computer that is asking this site "
                          f"(at most {LOCK_WAIT} s)", file=sys.stderr)
                time.sleep(0.1)
        except (OSError, BusyError) as e:
            if fd is not None:
                os.close(fd)
            if isinstance(e, BusyError):
                raise
            return None
        finally:
            if time.monotonic() < end:
                self.busy.discard(host)

    def _pace(self, url):
        host = urllib.parse.urlsplit(url).netloc
        with self._hold(url) as fd:
            gap = max(self.min_interval, self._crawl_delay.get(host, 0))
            wait = self._last.get(host, 0) + gap - time.monotonic()
            if fd is not None:              # the file says when any run last asked (by the clock, which can jump)
                try:
                    wait = max(wait, min(gap, float(os.pread(fd, 40, 0) or 0) + gap - time.time()))
                except ValueError:
                    pass
            if wait > 0:
                time.sleep(wait)
            self._last[host] = time.monotonic()
            if fd is not None:
                os.pwrite(fd, b"%017.6f" % time.time(), 0)

    @contextlib.contextmanager
    def _turn(self, url):
        """Pause, then one request. With lock_dir the host stays ours until the answer is read."""
        with self._hold(url) if self.lock_dir else contextlib.nullcontext():
            self._pace(url)
            self.stats["requests"] += 1
            yield

    # -- robots.txt (mode "explicit"): the site disallows the path for our agent or Claude's agents by
    #    name, or disallows the whole site for every agent ("User-agent: *" + "Disallow: /"). Such a site is
    #    treated like a wall (one-click link for the user). Path-level rules for "*" alone don't stop us.
    #    Mode "strict" honours every applicable rule; mode "ignore" skips robots.txt.
    #    Agents = this tool and Claude's user-initiated agents; training-crawler tokens (ClaudeBot,
    #    anthropic-ai, Claude-Web) are about bulk collection, which this tool doesn't do.
    ROBOTS_AGENTS = ("genealogy-research-skill", "claude-user", "claude-code", "claude-searchbot")

    def _robots_check(self, url):
        if self.robots != "ignore" and not self.offline and not self._robots_ok(url):
            raise WallError(url, f"robots.txt blocks this path for automated clients (--robots {self.robots})")

    def _robots_ok(self, url):
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        with self._host_lock:
            rp = self._robots.get(origin, False)
        if rp is False:
            rp = urllib.robotparser.RobotFileParser()
            try:
                req = urllib.request.Request(origin + "/robots.txt",      # honest UA: Anubis challenges "Mozilla"
                                             headers={"User-Agent": "genealogy-research-skill/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    raw = r.read(500_000)
                    if r.headers.get("Content-Encoding") == "gzip":
                        raw = gzip.decompress(raw)
                    rp.parse(raw.decode("utf-8", "replace").splitlines())
                    page = raw.decode("utf-8", "replace")
                    if detect_wall(page, dict(r.headers.items())):
                        rp = ROBOTS_REFUSED
            except urllib.error.HTTPError as e:
                try:
                    page = e.read(200_000).decode("utf-8", "replace")
                except Exception:
                    page = ""
                refused = e.code in (401, 403) or detect_wall(page, dict(e.headers.items()) if e.headers else {})
                rp = ROBOTS_REFUSED if refused else None
                e.close()
            except Exception:
                rp = None        # no robots.txt or unreachable: no rules (the request reports it)
            delay = (rp.crawl_delay(self.ROBOTS_AGENTS[0]) or 0) if rp and rp is not ROBOTS_REFUSED else 0
            with self._host_lock:
                self._robots[origin] = rp
                self._crawl_delay[parts.netloc] = min(delay, 10)
        return robots_allows(rp, url, self.ROBOTS_AGENTS, self.robots)

    def _request(self, method, url, body, headers):
        _check_scheme(url)
        key = request_key(method, url, body)
        if self.offline:
            fx = self._fixture_read(key, url)
            return {"status": fx.get("status", 200), "headers": fx.get("headers", {}), "body": fx["body"]}
        cached = None if self.record_dir else self._cache_read(key)
        if cached is not None:
            self.stats["cache_hits"] += 1
            return cached
        self._robots_check(url)
        data = None
        if body is not None:
            data = body if isinstance(body, (bytes, str)) else json.dumps(body, ensure_ascii=False)
            data = data.encode("utf-8") if isinstance(data, str) else data
        hdrs = {"User-Agent": self.user_agent, "Accept-Encoding": "gzip, deflate", "Accept": "*/*"}
        hdrs.update(headers or {})
        last_err, slow = "failed", False
        for attempt in range(self.retries + 1):
            if attempt:
                self.stats["retries"] += 1
                delay = self.backoff[min(attempt - 1, len(self.backoff) - 1)] if self.backoff else 0
                if isinstance(last_err, _RetryAfter):
                    delay = max(delay, last_err.seconds)
                if self.verbose:
                    print(f"  [{self.portal or '?'}] retry {attempt}/{self.retries} in {delay}s: {last_err}",
                          file=sys.stderr)
                time.sleep(delay)
            req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
            try:
                with self._turn(url), self._opener.open(req, timeout=self.timeout) as r:
                    status, rh, raw = r.status, dict(r.headers.items()), r.read()
            except urllib.error.HTTPError as e:
                status, rh = e.code, dict(e.headers.items()) if e.headers else {}
                try:
                    raw = e.read()
                except Exception:
                    raw = b""
                finally:
                    e.close()
            except (TimeoutError, socket.timeout) as e:
                last_err, slow = f"timeout after {self.timeout}s ({e})", True
                continue
            except urllib.error.URLError as e:
                if _is_cert_error(e):       # asking again changes nothing
                    raise FetchError(url, f"certificate error: {e.reason}", tries=attempt + 1)
                if isinstance(e.reason, (TimeoutError, socket.timeout)):
                    last_err, slow = f"timeout after {self.timeout}s", True
                else:
                    last_err, slow = f"network error: {e.reason}", True
                continue
            except (ConnectionError, OSError) as e:
                last_err, slow = f"connection error: {e}", True
                continue
            text = _decode(raw, rh)
            if detect_wall(text, rh):
                raise WallError(url)
            if status == 429 or status >= 500:
                ra = _retry_after(rh)
                last_err = _RetryAfter(f"HTTP {status}", ra) if ra else f"HTTP {status}"
                slow = True
                continue
            if status >= 300:           # also a redirect that was not followed: never cache it as an answer
                err = FetchError(url, f"HTTP {status}", status=status, tries=attempt + 1)
                err.body = text[:2000]
                raise err
            resp = {"status": status, "headers": {k: v for k, v in rh.items()
                                                  if k.lower() in ("content-type", "last-modified")},
                    "body": text}
            self._cache_write(key, resp)
            if self.record_dir:
                self._fixture_write(key, dict(resp, request={"method": method, "url": url, "body": body}))
            return resp
        raise FetchError(url, f"{last_err} (slow - retried {self.retries}x)", slow=slow,
                         tries=self.retries + 1)

    def _cache_path(self, key):
        return os.path.join(self.cache_dir, key[:2], key + ".json")

    def _cache_read(self, key):
        if not self.cache_dir:
            return None
        p = self._cache_path(key)
        try:
            if time.time() - os.path.getmtime(p) > self.cache_ttl:
                return None
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _cache_write(self, key, resp):
        if not self.cache_dir:
            return
        p = self._cache_path(key)
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(resp, f, ensure_ascii=False)
        except OSError:
            pass

    def _fixture_read(self, key, url):
        for root, _dirs, files in os.walk(self.fixtures_dir):
            if key + ".json" in files:
                with open(os.path.join(root, key + ".json"), encoding="utf-8") as f:
                    return json.load(f)
        raise OfflineMiss(url, f"no fixture {key}.json under {self.fixtures_dir}")

    def _fixture_write(self, key, payload):
        d = os.path.join(self.record_dir, self.portal or "misc")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, key + ".json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=1)


class _RetryAfter(str):
    def __new__(cls, text, seconds):
        s = super().__new__(cls, text)
        s.seconds = seconds
        return s


def _retry_after(headers):
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return min(int(float(v)), 120)
            except ValueError:
                return 30
    return 0


def _decode(raw, headers):
    enc = ""
    for k, v in headers.items():
        kl = k.lower()
        if kl == "content-encoding":
            enc = v.lower()
    try:
        if "gzip" in enc:
            raw = gzip.decompress(raw)
        elif "deflate" in enc:
            raw = zlib.decompress(raw, -zlib.MAX_WBITS) if raw[:1] != b"\x78" else zlib.decompress(raw)
    except (OSError, zlib.error):
        pass
    ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    for cs in ([m.group(1)] if m else []) + ["utf-8"]:
        try:
            return raw.decode(cs)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def _parse_json(resp, url):
    try:
        return json.loads(resp["body"])
    except ValueError:
        raise FetchError(url, "response is not JSON (HTML error page?)", status=resp.get("status"))


# ----------------------------------------------------------------------------- browser (optional)

class _BrowserWorker:
    """Owns Playwright in one thread (sync Playwright objects are not thread-safe)."""

    def __init__(self):
        try:
            import playwright.sync_api  # noqa: F401
        except ImportError:
            raise BrowserUnavailable(f"Playwright not installed ({PLAYWRIGHT_HINT})")
        self.q = queue.Queue()
        self.ready = queue.Queue()
        self.t = threading.Thread(target=self._run, daemon=True)
        self.t.start()
        err = self.ready.get()
        if err:
            raise BrowserUnavailable(err)

    def _run(self):
        from playwright.sync_api import sync_playwright
        try:
            pw = sync_playwright().start()
            self.browser = pw.chromium.launch(headless=True)
        except Exception as e:  # missing Chromium binary etc.
            self.ready.put(f"Chromium could not start ({e}); run: {PLAYWRIGHT_HINT}")
            return
        self.ready.put(None)
        while True:
            item = self.q.get()
            if item is None:
                break
            fn, args, out = item
            try:
                out.put((True, fn(self.browser, *args)))
            except Exception as e:
                out.put((False, e))
        try:
            self.browser.close()
            pw.stop()
        except Exception:
            pass

    def call(self, fn, *args):
        out = queue.Queue()
        self.q.put((fn, args, out))
        ok, val = out.get()
        if not ok:
            raise val
        return val

    def stop(self):
        self.q.put(None)
        self.t.join(timeout=30)


def _render(browser, url, wait, timeout, capture_json, on_page):
    ctx = browser.new_context(locale="pl-PL")
    page = ctx.new_page()
    captured = []
    if capture_json:
        def on_resp(r):
            try:
                if r.request.resource_type in ("xhr", "fetch") and "json" in (r.headers.get("content-type") or ""):
                    captured.append((r.url, r.json()))
            except Exception:
                pass
        page.on("response", on_resp)
    try:
        page.goto(url, wait_until=wait, timeout=timeout)
        extra = on_page(page) if on_page else None
        return BrowserResult(page.content(), page.inner_text("body"), captured, page.url, extra)
    finally:
        ctx.close()


# ----------------------------------------------------------------------------- portals

def load_portals(kind=None, portals_dir=None):
    """Import every scripts/portals/*.py (not starting with _) whose PORTAL['kinds'] includes kind."""
    portals_dir = portals_dir or os.path.join(HERE, "portals")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    out = {}
    for fn in sorted(os.listdir(portals_dir)) if os.path.isdir(portals_dir) else []:
        if not fn.endswith(".py") or fn.startswith("_"):
            continue
        name = fn[:-3]
        try:
            spec = importlib.util.spec_from_file_location(f"portals.{name}", os.path.join(portals_dir, fn))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception as e:  # a broken adapter must not break the run
            print(f"warning: portal {name} failed to import: {e}", file=sys.stderr)
            continue
        for m in getattr(mod, "ADAPTERS", None) or [mod]:
            meta = getattr(m, "PORTAL", None)
            if not meta or not hasattr(m, "search"):
                continue
            if kind and kind not in meta.get("kinds", []):
                continue
            out[meta.get("id", name)] = m
    return dict(sorted(out.items()))


def _accepts(fn, name):
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return name in params or any(p.kind == p.VAR_KEYWORD for p in params.values())


def call_search(mod, http, query, *, years=None, place=None, limit=20, mode=None, q=None):
    """Call mod.search, passing mode / q (a Query) only if the adapter accepts them."""
    kw = {"years": years, "place": place, "limit": limit}
    if mode and _accepts(mod.search, "mode"):
        kw["mode"] = mode
    if q is not None and hasattr(mod, "compile_query") and _accepts(mod.search, "q"):
        kw["q"] = q
    return mod.search(http, query, **kw)


def manual_url(mod, query):
    tpl = getattr(mod, "PORTAL", {}).get("manual_url") or ""
    return tpl.replace("{q}", urllib.parse.quote(query)) if tpl else ""


def parse_years(s):
    """'1900-1939' -> (1900, 1939); '1905' -> (1905, 1905); '-1939' -> (None, 1939); None -> None."""
    if not s:
        return None
    m = re.fullmatch(r"\s*(\d{3,4})?\s*[-–]?\s*(\d{3,4})?\s*", s)
    if not m or not (m.group(1) or m.group(2)):
        raise ValueError(f"bad --years {s!r}; use 1900-1939")
    a = int(m.group(1)) if m.group(1) else None
    b = int(m.group(2)) if m.group(2) else (a if "-" not in s and "–" not in s else None)
    return (a, b)


def playwright_available():
    return importlib.util.find_spec("playwright") is not None


def skip_reason(mod):
    """Why a portal cannot run here (None = can run)."""
    meta = mod.PORTAL
    needs = meta.get("needs", "api")
    if needs == "manual":
        return "manual only"
    if meta.get("robots") == "closed" and ROBOTS_MODE != "ignore":
        return "robots.txt closes the site: manual (runs with --robots ignore)"
    if needs == "browser" and not playwright_available():
        return "needs browser"
    if needs == "key" and meta.get("key_env") and not os.environ.get(meta["key_env"]):
        return f"needs key {meta['key_env']}"
    return None


def run_portals(http, portals, queries_for, *, years=None, place=None, limit=20, mode=None, log=print,
                strict=False):
    """Run each portal in its own thread over its queries. Returns (merged_hits, statuses).

    queries_for(mod) -> list of query strings or Query objects for that portal. A Query is compiled with
    compile_for() (the adapter's compile_query, else a generic fallback); features the portal could not
    apply are checked by post_filter() and named in the status line. A WallError or FetchError stops that portal.
    statuses: {id: {"state": ok|none|wall|error|skipped, "n", "msg", "url", "queries": [(q, result)],
                    "partial": [notes], "sent": {q: compiled}, "post": [features], "ignored": [features],
                    "dropped": n (--strict only), "pf": {"pass": n, "unchecked": n, "fail": n}}
    Features the portal could not apply are MARKED on each hit (extra["post_filter"], see post_filter) and the hits
    ordered pass > unchecked > fail; strict=True drops the fails instead.
    """
    statuses, per_portal = {}, {}

    def work(pid, mod):
        http.set_portal(pid)
        st = statuses[pid]
        hits, seen = [], set()
        for item in queries_for(mod):
            comp = None
            if isinstance(item, Query):
                comp = compile_for(mod, item, mode)
                q = comp["query"] or query_to_text(item)
                st["sent"][q] = comp
                y, pl = query_years(item), item.place or None
            else:
                q, y, pl = item, years, place

            def link():
                return comp.get("url") if comp is not None else manual_url(mod, q)
            try:
                res = call_search(mod, http, q, years=y, place=pl, limit=limit, mode=mode,
                                  q=item if comp is not None else None)
                if comp is not None and comp["unsupported"]:
                    feats = comp["unsupported"]
                    kept = post_filter(item, res, features=feats, strict=strict)
                    st["dropped"] += len(res) - len(kept)
                    for k, v in pf_counts(kept).items():
                        st["pf"][k] += v
                    res = kept
                    for f in feats:
                        lst = st["post"] if f in POST_FILTERABLE else st["ignored"]
                        if f not in lst:
                            lst.append(f)
            except WallError as e:
                st.update(state="wall", url=e.url, msg=f"WALL → open {link() or e.url}")
                st["queries"].append((q, "wall"))
                break
            except BrowserUnavailable as e:
                st.update(state="skipped", msg=f"skipped (needs browser: {e})")
                break
            except FetchError as e:
                tail = f"error after {e.tries} tries (slow)" if e.slow and not isinstance(e, BusyError) else f"error ({e})"
                st["cert"] = "certificate error" in str(e)
                st.update(state="error", url=e.url, msg=f"{tail} → {link() or e.url}")
                st["queries"].append((q, "error"))
                break
            except Exception as e:  # adapter bug or changed site: report, don't crash the run
                st.update(state="error", msg=f"error ({type(e).__name__}: {e}) → {link()}")
                st["queries"].append((q, "error"))
                break
            partial = http.take_notes(pid)
            if partial:
                note = "; ".join(partial)
                st["partial"].extend(partial)
                st["queries"].append((q, f"partial: {note}; {len(res)} hits"))
            else:
                st["queries"].append((q, f"{len(res)} hits" if res else "none"))
            for h in res:
                if h.url not in seen:
                    seen.add(h.url)
                    hits.append(h)
        per_portal[pid] = hits
        if st["state"] == "pending":
            st.update(state="ok" if hits else "none", msg=f"{len(hits)} hits" if hits else "none")
        if st["partial"] and st["state"] in ("ok", "none"):
            notes = "; ".join(dict.fromkeys(st["partial"]))
            st["msg"] += f" (partial: {notes}" + (
                "; rerun with --patient to wait longer)" if re.search(r"slow|time", notes, re.I) else ")")
        if st["post"]:
            pf = st["pf"]
            parts = [f"{pf[k]} {k}" for k in ("pass", "fail", "unchecked") if pf[k] or k != "unchecked"]
            st["msg"] += f" · {', '.join(st['post'])} post-checked: {', '.join(parts)}" + (
                f" ({st['dropped']} dropped by --strict)" if st["dropped"] else "")
        if st["ignored"]:
            st["msg"] += f" · {', '.join(st['ignored'])} not applied"
        st["n"] = len(hits)

    threads = []
    for pid, mod in portals.items():
        statuses[pid] = {"state": "pending", "n": 0, "msg": "", "url": "", "queries": [], "partial": [],
                         "sent": {}, "post": [], "ignored": [], "dropped": 0,
                         "pf": {"pass": 0, "unchecked": 0, "fail": 0}}
        why = skip_reason(mod)
        if why:
            first = (queries_for(mod) or [""])[0]
            link = compile_for(mod, first, mode)["url"] if isinstance(first, Query) else manual_url(mod, first)
            statuses[pid].update(state="skipped", msg=f"skipped ({why})" + (f" → {link}" if link else ""))
            continue
        t = threading.Thread(target=work, args=(pid, mod), daemon=True)
        t.start()
        threads.append(t)
    for t in threads:
        t.join()
    for pid in portals:
        log(f"{pid}: {statuses[pid]['msg']}")
    if sum(bool(st.get("cert")) for st in statuses.values()) > 1:
        log(CERT_HINT)
    # round-robin merge so one big portal does not bury the others; dedupe by URL
    merged, seen = [], set()
    lists = [per_portal.get(pid, []) for pid in portals]
    for i in range(max((len(x) for x in lists), default=0)):
        for lst in lists:
            if i < len(lst) and lst[i].url not in seen:
                seen.add(lst[i].url)
                merged.append(lst[i])
    return merged, statuses


def _set_robots_mode(value):
    """argparse type for --robots: also sets the module default, so --list/--explain show the right skips."""
    global ROBOTS_MODE
    if value in ROBOTS_MODES:
        ROBOTS_MODE = value
    return value


OFFLINE_HELP = ("for developers: replay saved answers, no network. Needs the test fixtures of the repo (default: the skill's "
                "tests/fixtures), which an installed skill does not have")


def add_cache_args(ap):
    ap.add_argument("--cache", metavar="DIR", default=CACHE_DIR,
                    help="folder of saved answers, kept 7 days: don't delete it between calls (default "
                         "~/.cache/genealogy-research/portals)")
    ap.add_argument("--no-cache", action="store_true", help="ask again, save nothing")


def add_common_args(ap):
    """CLI options shared by photo_search.py and newspaper_search.py."""
    ap.add_argument("--years", help="date range, e.g. 1900-1939")
    ap.add_argument("--portals", default="all", help="comma list of portal ids, or all (default)")
    ap.add_argument("--limit", type=int, default=20, help="max hits per portal query (default 20)")
    ap.add_argument("--json", metavar="OUT.jsonl", help="write hits as JSON lines")
    ap.add_argument("--md", metavar="OUT.md", help="write the numbered hit table as markdown")
    ap.add_argument("--findings", metavar="findings.json", help="append one log entry per portal query")
    ap.add_argument("--list", action="store_true", help="list portals (needs, status) and exit")
    ap.add_argument("--offline", nargs="?", const="", metavar="FIXTURES",
                    help=OFFLINE_HELP)
    ap.add_argument("--robots", choices=ROBOTS_MODES, default="explicit", type=_set_robots_mode,
                    help="robots.txt approach the user chose: strict (honour every rule; mostly links), explicit "
                         "(default: stop where our/Claude's agents are named or the whole site is closed), "
                         "ignore (user's responsibility; bot walls still stop)")
    ap.add_argument("--record", metavar="DIR", help="save live responses as test fixtures under DIR/<portal>/")
    add_cache_args(ap)
    ap.add_argument("--min-interval", type=float, default=1.0, help="seconds between requests per host")
    ap.add_argument("--timeout", type=int, default=90, help="seconds per request (default 90)")
    ap.add_argument("--retries", type=int, default=3, help="retries on timeout/5xx/429 (default 3)")
    ap.add_argument("--patient", action="store_true",
                    help=f"wait longer for slow portals: per-request timeout {PATIENT_TIMEOUT} s and slow "
                         f"libraries get {PATIENT_TIMEOUT} s instead of 75 s")
    ap.add_argument("-v", "--verbose", action="store_true")


def make_http(args):
    global ROBOTS_MODE
    ROBOTS_MODE = getattr(args, "robots", None) or ROBOTS_MODE
    fixtures = None
    if args.offline is not None:
        fixtures = args.offline or os.path.join(os.path.dirname(HERE), "tests", "fixtures")
        if not os.path.isdir(fixtures):
            raise SystemExit(f"--offline: no test fixtures at {fixtures}. They come only with the repo "
                             "(github.com/tajchert/genealogy-research), not with an installed skill: run without --offline, "
                             "or give the folder, --offline FIXTURES")
    return Http(cache_dir=None if (args.no_cache or args.offline is not None or args.record) else args.cache,
                min_interval=args.min_interval, retries=args.retries,
                timeout=max(args.timeout, PATIENT_TIMEOUT) if args.patient else args.timeout,
                patient=bool(args.patient), offline=args.offline is not None, fixtures_dir=fixtures, record_dir=args.record,
                verbose=args.verbose, robots=ROBOTS_MODE,
                lock_dir=None if args.offline is not None else os.path.join(CACHE_ROOT, "locks"))


def select_portals(kind, spec):
    allp = load_portals(kind)
    if not spec or spec == "all":
        return allp
    want = [x.strip() for x in spec.split(",") if x.strip()]
    missing = [w for w in want if w not in allp]
    if missing:
        raise SystemExit(f"unknown portal(s): {', '.join(missing)}; available: {', '.join(allp)}")
    return {w: allp[w] for w in want}


def print_portal_list(portals):
    for pid, mod in portals.items():
        m = mod.PORTAL
        why = skip_reason(mod)
        print(f"{pid:16} needs={m.get('needs', 'api'):8} {'[' + why + '] ' if why else ''}{m.get('status', '')}")


def findings_log_entries(statuses, params, by, person=None, question=""):
    out = []
    for pid, st in statuses.items():
        for q, res in st["queries"]:
            p = f"automated: query {q!r}; {params}"
            comp = st.get("sent", {}).get(q)
            if comp:      # the native request actually sent, so the search can be repeated by hand
                native = {k: comp[k] for k in ("params", "body") if comp.get(k)}
                p += f"; sent {json.dumps(native, ensure_ascii=False)}"
                if comp.get("unsupported"):
                    p += f"; post-filtered/not applied: {', '.join(comp['unsupported'])}"
                if comp.get("url"):
                    p += f"; manual {comp['url']}"
            out.append(log_entry(pid, q, p, res, by,
                                 question=question, person=person,
                                 next_step=f"open {st['url']}" if res in ("wall", "error") and st["url"] else (
                                     "rerun with --patient (waits longer for slow libraries)"
                                     if res.startswith("partial") else "")))
    return out


# ----------------------------------------------------------------------------- advanced query

FEATURES = ("phrase", "boolean", "group", "not", "wildcard", "fuzzy", "near", "date_day", "date_year",
            "title", "pub_place", "language", "region", "sort")
# features post_filter can check on the hit's title/snippet/date (the rest are reported as "not applied")
POST_FILTERABLE = {"phrase", "boolean", "group", "not", "wildcard", "near", "date_day", "date_year", "title",
                   "sort"}
SORTS = ("relevance", "date_asc", "date_desc")
# ISO 639-1 -> ISO 639-2/B (MARC) codes, used by most library indexes
LANG3 = {"pl": "pol", "de": "ger", "en": "eng", "fr": "fre", "ru": "rus", "uk": "ukr", "be": "bel", "lt": "lit",
         "lv": "lav", "et": "est", "cs": "cze", "sk": "slo", "hu": "hun", "yi": "yid", "he": "heb", "la": "lat",
         "it": "ita", "es": "spa", "nl": "dut", "pt": "por", "sv": "swe", "da": "dan", "ro": "rum", "sl": "slv",
         "hr": "hrv", "sr": "srp", "fi": "fin", "el": "gre"}


@dataclass
class Query:
    """Portal-neutral advanced query. Adapters compile it to their native syntax with compile_query(q).

    all      every term must occur (terms may contain * or ?)
    any      groups; at least one term from each group (name-form groups go here)
    phrases  exact phrases;  exclude  terms that must not occur
    near     [(terms, max word distance)]: distance = words allowed in between, like Lucene slop ("a b"~N)
    fuzzy    tolerant matching where the engine has it
    date_from / date_to  ISO "1925", "1925-03" or "1925-03-10"
    titles   newspaper titles or portal-native title IDs;  pub_place, language (ISO 639-1), region (country/state)
    sort     relevance | date_asc | date_desc
    raw      portal-native query text: replaces the compiled text for that portal (filters still apply)
    place    context term (--place), ANDed like an `all` term
    """
    all: list = field(default_factory=list)
    any: list = field(default_factory=list)
    phrases: list = field(default_factory=list)
    exclude: list = field(default_factory=list)
    near: list = field(default_factory=list)
    fuzzy: bool = False
    date_from: str = ""
    date_to: str = ""
    titles: list = field(default_factory=list)
    pub_place: str = ""
    language: str = ""
    region: str = ""
    sort: str = "relevance"
    raw: str = ""
    place: str = ""


def _q(s):
    return f'"{s}"' if " " in s else s


def query_to_text(q):
    """Human-readable, engine-neutral form, e.g. `Kowalski AND (Jan OR Jana) NEAR/3("Jan Kowalski") [1925-03..]`."""
    if q.raw:
        parts = [f"raw:{q.raw}"]
    else:
        parts = [_q(t) for t in q.all] + [f'"{p}"' for p in q.phrases]
        parts += ["(" + " OR ".join(_q(t) for t in g) + ")" if len(g) > 1 else _q(g[0]) for g in q.any if g]
        parts += [f"NEAR/{d}({' '.join(t)})" for t, d in q.near]
        if q.place:
            parts.append(_q(q.place))
        parts += [f"NOT {_q(t)}" for t in q.exclude]
    text = " AND ".join(p for p in parts if not p.startswith("NOT ")) + "".join(
        f" {p}" for p in parts if p.startswith("NOT "))
    extra = []
    if q.fuzzy:
        extra.append("fuzzy")
    if q.date_from or q.date_to:
        extra.append(f"{q.date_from}..{q.date_to}")
    for label, v in (("title", "; ".join(q.titles)), ("pub", q.pub_place), ("lang", q.language),
                     ("region", q.region)):
        if v:
            extra.append(f"{label}={v}")
    if q.sort and q.sort != "relevance":
        extra.append(f"sort={q.sort}")
    return text.strip() + (f" [{', '.join(extra)}]" if extra else "")


def date_precision(s):
    """'1925' -> 'year', '1925-03' -> 'month', '1925-03-10' -> 'day', '' -> ''."""
    n = len(re.findall(r"\d+", s or ""))
    return {0: "", 1: "year", 2: "month"}.get(n, "day")


def date_bounds(q):
    """(from, to) as full ISO days ('' when open): 1925 -> 1925-01-01 / 1925-12-31; 1925-02 -> ...-02-28."""
    import calendar

    def one(s, end):
        nums = [int(x) for x in re.findall(r"\d+", s or "")]
        if not nums:
            return ""
        y, m = nums[0], (nums[1] if len(nums) > 1 else (12 if end else 1))
        d = nums[2] if len(nums) > 2 else (calendar.monthrange(y, m)[1] if end else 1)
        return f"{y:04d}-{m:02d}-{d:02d}"
    return one(q.date_from, False), one(q.date_to, True)


def query_years(q):
    """(start_year, end_year) for adapters that only take years; None when q has no dates."""
    a, b = date_bounds(q)
    if not (a or b):
        return None
    return (int(a[:4]) if a else None, int(b[:4]) if b else None)


def query_features(q):
    """Set of FEATURES this query uses (what an adapter must support to apply it on the server)."""
    f = set()
    terms = list(q.all) + [t for g in q.any for t in g] + [t for ts, _ in q.near for t in ts] + list(q.exclude)
    if q.phrases or any(" " in t for t in terms):
        f.add("phrase")
    if any(len(g) > 1 for g in q.any):
        f.add("boolean")
        if q.all or q.phrases or q.near or q.place or len(q.any) > 1:
            f.add("group")
    if q.exclude:
        f.add("not")
    if any("*" in t or "?" in t for t in terms):
        f.add("wildcard")
    if q.fuzzy:
        f.add("fuzzy")
    if q.near:
        f.add("near")
    if q.date_from or q.date_to:
        precise = {date_precision(q.date_from), date_precision(q.date_to)} - {"", "year"}
        f.add("date_day" if precise else "date_year")
    for feat, v in (("title", q.titles), ("pub_place", q.pub_place), ("language", q.language),
                    ("region", q.region)):
        if v:
            f.add(feat)
    if q.sort and q.sort != "relevance":
        f.add("sort")
    return f


def common_stem(terms, min_len=4):
    """'Wróbel', 'Wróbla', 'Wróblowa' -> 'Wrób*' (shared prefix + *), or '' if shorter than min_len.
    For engines without OR: one wildcard covers a name-form group, post_filter removes the extra matches."""
    terms = [t.rstrip("*?") for t in terms if t]
    if not terms:
        return ""
    if len(terms) == 1:
        return terms[0]
    low = [t.lower() for t in terms]
    n = 0
    while n < min(map(len, low)) and all(t[n] == low[0][n] for t in low):
        n += 1
    return terms[0][:n] + "*" if n >= min_len else ""


def compile_fallback(mod, q):
    """Generic compile for adapters without compile_query: one plain query string in the adapter's
    PORTAL["syntax"] (phrases, OR, wildcard), years via the years argument, the rest post-filtered."""
    syn = getattr(mod, "PORTAL", {}).get("syntax") or {}
    quote = (lambda s: f'"{s}"') if syn.get("phrase", True) else (lambda s: s)
    wild = syn.get("wildcard")
    uns = set(query_features(q)) - {"date_year"}
    if q.raw:
        text = q.raw
        uns -= {"phrase", "boolean", "group", "not", "wildcard", "near"}
    else:
        def term(t):
            if "*" in t or "?" in t:
                return t.replace("*", wild) if wild else t.rstrip("*?")
            return quote(t) if " " in t else t
        words = [term(t) for t in q.all] + [quote(p) for p in q.phrases]
        words += [term(t) for ts, _ in q.near for t in ts]
        groups = [g for g in q.any if g]
        if len(groups) == 1 and len(groups[0]) > 1 and not words and syn.get("or"):
            words = [f" {syn['or']} ".join(term(t) for t in groups[0][: syn.get("max_terms", 6)])]
            uns -= {"boolean"}
        else:
            for g in groups:
                stem = common_stem(g) if wild else ""
                words.append(term(g[0]) if len(g) == 1 else term(stem) if stem else term(g[0]))
        text = " ".join(dict.fromkeys(w for w in words if w))
        if wild:
            uns.discard("wildcard")
        if syn.get("phrase", True):
            uns.discard("phrase")
    # years go to the adapter (date_year); finer dates stay in uns and are checked on hit.date
    return {"query": text, "params": {"query": text, "years": query_years(q), "place": q.place or None},
            "unsupported": sorted(uns, key=FEATURES.index), "url": manual_url(mod, text)}


def compile_for(mod, q, mode=None):
    """Native request for q on this adapter: its compile_query(q[, mode]) or compile_fallback()."""
    if hasattr(mod, "compile_query"):
        c = dict(mod.compile_query(q, mode=mode) if mode and _accepts(mod.compile_query, "mode")
                 else mod.compile_query(q))
    else:
        c = compile_fallback(mod, q)
    c.setdefault("query", "")
    c["unsupported"] = list(c.get("unsupported") or [])
    c["url"] = c.get("url") or manual_url(mod, c["query"] or query_to_text(q))
    return c


def _term_rx(term):
    """Regex for a search term or phrase on fold()ed text: * and ? are wildcards, OCR-tolerant letters,
    any punctuation/highlight markup between the words of a phrase."""
    f = re.sub(r"\s+", " ", fold(term)).strip()
    body = "".join(r"\w*" if c == "*" else r"\w" if c == "?" else r"\W+" if c == " "
                   else _OCR_CLASS.get(c, re.escape(c)) for c in f)
    return re.compile(r"(?<!\w)" + body + r"(?!\w)") if f.strip("*? ") else None


def _has(folded, term):
    rx = _term_rx(term)
    return bool(rx and rx.search(folded))


def _near_ok(folded, terms, dist):
    words = [m.group(0) for m in re.finditer(r"\w+", folded)]
    pos = []
    for t in terms:
        rx = _term_rx(t)
        idx = [i for i, w in enumerate(words) if rx and rx.fullmatch(w)] if " " not in t else []
        if not idx:
            return False
        pos.append(idx)
    # distance = words allowed in between (Lucene slop: "a b"~0 is the phrase, ~1 allows "a x b")
    return any(all(any(abs(j - i) <= dist + len(terms) - 1 for j in other) for other in pos[1:]) for i in pos[0])


def _hit_date(s):
    """('1925-03-10', 'day'|'month'|'year') from a portal date string, or ('', '')."""
    m = re.search(r"\b(1[5-9]\d\d|20\d\d)(?:-(\d\d)(?:-(\d\d))?)?", s or "")
    if not m:
        return "", ""
    y, mo, d = m.groups()
    return "-".join(x for x in (y, mo, d) if x), "day" if d else "month" if mo else "year"


PF_RANK = {"pass": 0, "unchecked": 1, "fail": 2}


def pf_state(h):
    """'pass' | 'unchecked' | 'fail' from hit.extra['post_filter'] ('' when the portal applied everything)."""
    return str(h.extra.get("post_filter") or "").split(":")[0]


def sort_by_post_filter(hits):
    """Stable sort: pass (and hits the portal fully applied) > unchecked > fail."""
    return sorted(hits, key=lambda h: PF_RANK.get(pf_state(h), 0))


def _judge(q, h, feats, text, lo, hi):
    """(failed_features, n_judged, n_unjudged) for hit h; each requested check is True / False / None."""
    folded = fold(text or "")
    can_text = bool(folded.strip()) and not q.raw
    failed, judged, unjudged = [], 0, 0

    def verdict(feat, ok):
        nonlocal judged, unjudged
        if ok is None:
            unjudged += 1
        else:
            judged += 1
            if not ok and feat not in failed:
                failed.append(feat)

    def textual(feat, fn):
        verdict(feat, fn() if can_text else None)
    if "phrase" in feats and q.phrases:
        textual("phrase", lambda: all(_has(folded, p) for p in q.phrases))
    grp = "group" if "group" in feats else "boolean"
    if feats & {"boolean", "group"} and any(q.any):
        textual(grp, lambda: all(any(_has(folded, t) for t in g) for g in q.any if g))
    wild = [t for t in q.all if "*" in t or "?" in t]
    if "wildcard" in feats and wild:
        textual("wildcard", lambda: all(_has(folded, t) for t in wild))
    if "not" in feats and q.exclude:
        textual("not", lambda: not any(_has(folded, t) for t in q.exclude))
    if "near" in feats and q.near:
        textual("near", lambda: all(_near_ok(folded, ts, d) for ts, d in q.near))
    if feats & {"date_day", "date_year"} and (lo or hi):
        feat = "date_day" if "date_day" in feats else "date_year"
        d, prec = _hit_date(h.date)
        if not d:
            verdict(feat, None)
        else:
            n = {"year": 4, "month": 7, "day": 10}[prec]
            ok = (not lo or d >= lo[:n]) and (not hi or d <= hi[:n])
            verdict(feat, None if ok and feat == "date_day" and prec != "day" else ok)   # coarse date: can't confirm
    if "title" in feats and q.titles:
        verdict("title", any(fold(t) in fold(h.title) for t in q.titles) if h.title else None)
    return failed, judged, unjudged


def post_filter(q, hits, text_of=None, features=None, strict=False):
    """Check the parts of q the portal could not apply, and MARK each hit instead of dropping it.

    features: the compile result's "unsupported" list (default: every feature q uses). Checked on
    text_of(hit) (default title + snippet; accent-folded, OCR-tolerant): phrases, any-groups, exclusions, near
    distance; on hit.date: the date range; on hit.title: titles; "sort" orders by hit.date. Snippets are partial,
    so a failed check is not proof: hit.extra["post_filter"] = "pass" (every check judged true), "fail:<features>"
    (a check judged false) or "unchecked" (no text / no parseable date to judge). The result is ordered
    pass > unchecked > fail (stable); strict=True drops the fails. Never touches the network.
    """
    feats = set(query_features(q) if features is None else features) & POST_FILTERABLE
    if not feats:
        return list(hits)
    text_of = text_of or (lambda h: f"{h.title} {h.snippet}" if h.snippet else "")
    lo, hi = date_bounds(q)
    out = []
    for h in hits:
        failed, judged, unjudged = _judge(q, h, feats, text_of(h) or "", lo, hi)
        if failed:
            h.extra["post_filter"] = "fail:" + ",".join(sorted(failed, key=FEATURES.index))
        else:
            h.extra["post_filter"] = "pass" if judged and not unjudged else "unchecked"
        h._pf = (q, sorted(feats, key=FEATURES.index))     # for recheck() after the full text is fetched
        if not (strict and failed):
            out.append(h)
    if "sort" in feats and q.sort in ("date_asc", "date_desc"):
        dated = sorted((h for h in out if _hit_date(h.date)[0]), key=lambda h: _hit_date(h.date)[0],
                       reverse=q.sort == "date_desc")
        out = dated + [h for h in out if not _hit_date(h.date)[0]]
    return sort_by_post_filter(out)


def recheck(h, text):
    """Re-judge a post-filtered hit against its fetched full text; updates and returns the mark ('' if none)."""
    pf = getattr(h, "_pf", None)
    if not pf or not text:
        return h.extra.get("post_filter", "")
    post_filter(pf[0], [h], text_of=lambda _h: text, features=pf[1])
    return h.extra["post_filter"]


def pf_counts(hits):
    """{'pass': n, 'unchecked': n, 'fail': n} over the hits that carry a mark."""
    c = {"pass": 0, "unchecked": 0, "fail": 0}
    for h in hits:
        s = pf_state(h)
        if s in c:
            c[s] += 1
    return c


# ----------------------------------------------------------------------------- relevance

_FOLD_EXTRA = {"ł": "l", "ß": "ss", "ſ": "s", "æ": "ae", "œ": "oe", "đ": "d", "ø": "o", "ı": "i"}
# letters OCR commonly confuses (Fraktur/Antiqua, long s, 1/l/I, rn/m ...): each class matches any member
_OCR_CLASS = {"l": "[li1|!]", "i": "[li1|!]", "1": "[li1|!]", "o": "[o0]", "0": "[o0]", "e": "[ec]",
              "c": "[ec]", "u": "[un]", "n": "[un]", "s": "[sf]", "f": "[sf]", "h": "[hb]", "b": "[hb]",
              "m": "(?:m|rn)", "w": "(?:w|vv)"}


def _fold_char(ch):
    ch = ch.lower()
    if ch in _FOLD_EXTRA:
        return _FOLD_EXTRA[ch]
    return "".join(c for c in unicodedata.normalize("NFKD", ch) if not unicodedata.combining(c))


def fold_map(s):
    """Lower-case, accent-folded copy of s plus, for every folded char, its index in s."""
    out, idx = [], []
    for i, ch in enumerate(s or ""):
        f = _fold_char(ch)
        out.append(f)
        idx.extend([i] * len(f))
    return "".join(out), idx


def fold(s):
    return fold_map(s)[0]


def form_regex(form):
    """Regex for one name form on accent-folded text, tolerant to common OCR confusions.

    "Siedlc*" matches the word plus up to 3 more letters (declension endings); an initial ("S.") needs
    its period, so "S-ka" does not count.
    """
    stem = form.endswith("*")
    f = re.sub(r"\s+", " ", fold(form.rstrip("*").rstrip("."))).strip()
    if not f:
        return None
    body = "".join(_OCR_CLASS.get(c, re.escape(c)) if c != " " else r"\s+" for c in f)
    if len(f) == 1:
        return re.compile(r"(?<!\w)" + body + r"\.")
    return re.compile(r"(?<!\w)" + body + (r"\w{0,3}" if stem else "") + r"(?!\w)")


def find_forms(folded, forms):
    """Sorted (start, end) spans in folded text of any of the name forms."""
    spans = []
    for f in dict.fromkeys(forms):
        rx = form_regex(f)
        if rx:
            spans.extend(m.span() for m in rx.finditer(folded))
    return sorted(set(spans))


def match_spans(text, persons, places=(), window=45):
    """How well a text matches a person: (level, [spans in text]).

    persons: [(surname_forms, given_forms), ...]; a form ending in * matches the word plus up to 3 letters.
    level: "name" (surname with a given name/initial within `window` chars), "surname only",
    "place only" (a place form, no surname) or "unknown". Spans are positions in the ORIGINAL text of the
    strongest evidence, so callers can centre a context excerpt on the person rather than the place.
    """
    folded, idx = fold_map(text)
    name_sp, sur_sp = [], []
    for surs, givens in persons:
        ss = find_forms(folded, surs)
        gs = find_forms(folded, givens) if givens else []
        for a, b in ss:
            sur_sp.append((a, b))
            if not givens or any(ga < b + window and gb > a - window for ga, gb in gs):
                name_sp.append((a, b))
    place_sp = find_forms(folded, places) if places else []

    def orig(spans):
        return [(idx[a], idx[min(b, len(idx)) - 1] + 1) for a, b in spans]
    if name_sp:
        return "name", orig(name_sp)
    if sur_sp:
        return "surname only", orig(sur_sp)
    if place_sp:
        return "place only", orig(place_sp)
    return "unknown", []


MATCH_RANK = {"name": 0, "surname only": 1, "place only": 2, "unknown": 3}


def match_rank(hit):
    return MATCH_RANK.get(hit.extra.get("match"), 3)


def sort_by_match(hits):
    """Stable sort: name matches first, then surname only, place only, unknown."""
    return sorted(hits, key=match_rank)


_MAP_WORDS = re.compile(r"\b(map[ayęe]?|mapa|plan(?:u|y|ie|em)?|karte|atlas|kartograf\w*|cartograph\w*|"
                        r"plans?|taktyczn\w*|topograf\w*|szkic|situationsplan)\b", re.I)
_DOC_WORDS = re.compile(r"(\bakta\b|\bakt\b|ksi[eę]g[aię]|ksi[aą]g|protok[oó]|rejestr|wykaz|kataster|grunt|"
                        r"nieruchomo|dokument|korespondencj|sprawozdan|bud[zż]et|rachun|umow|wniosek|uchwa[lł]|"
                        r"\bspis\b|repertori|inwentarz|hipotecz|wieczyst|r[eę]kopis|manuscript|register|ledger|"
                        r"\bdeed|sygn\.|zarz[aą]d|magistrat|urz[aą]d)", re.I)
_POSTCARD_WORDS = re.compile(r"(poc[zź]t[oó]wk|carte postale|postcard|ansichtskarte|korrespondenzkarte|"
                             r"post card)", re.I)
_PHOTO_WORDS = re.compile(r"(fotograf|photograph|zdj[eę]ci|\bfoto\b|\bfot\.|negatyw|negative|\balbum|"
                          r"portret|portrait|\bwidok\b|view of|vue de|aufnahme|lichtbild|daguerreo)", re.I)


def classify_kind(text, default="photo"):
    """photo | postcard | other from catalogue words. Maps/plans and archival documents are "other".

    Postcard and photo words win over map/document words (a photograph OF a plan is still a photograph).
    """
    t = text or ""
    if _POSTCARD_WORDS.search(t):
        return "postcard"
    if _PHOTO_WORDS.search(t):
        return "photo"
    if _MAP_WORDS.search(t) or _DOC_WORDS.search(t):
        return "other"
    return default


KIND_RANK = {"photo": 0, "postcard": 0}


def sort_photos_first(hits):
    """Stable sort: photo/postcard kinds first, then everything else (maps, documents ...)."""
    return sorted(hits, key=lambda h: KIND_RANK.get(h.kind, 1))


# ----------------------------------------------------------------------------- outputs

def _cell(s, n=None):
    s = re.sub(r"\s+", " ", str(s or "")).strip().replace("|", "\\|")
    return s if not n or len(s) <= n else s[: n - 1] + "…"


def write_outputs(hits, json_path=None, md_path=None):
    """Numbered markdown table of hits (returned and optionally written); JSONL with one hit per line."""
    has_match = any(h.extra.get("match") for h in hits)
    has_pf = any(h.extra.get("post_filter") for h in hits)
    lines = ["| # | portal | date | kind |" + (" match |" if has_match else "") + (" check |" if has_pf else "")
             + " title | snippet | holder / signature | link |",
             "|---|---|---|---|" + ("---|" if has_match else "") + ("---|" if has_pf else "") + "---|---|---|---|"]
    for i, h in enumerate(hits, 1):
        hold = " / ".join(x for x in (h.holder, h.signature) if x)
        page = f" p. {h.page}" if h.page else ""
        mcell = (f" {h.extra.get('match', '')} |" if has_match else "") + (
            f" {_cell(h.extra.get('post_filter', ''))} |" if has_pf else "")
        lines.append(f"| {i} | {h.portal} | {_cell(h.date, 20)} | {h.kind} |{mcell} {_cell(h.title, 90)}{page} | "
                     f"{_cell(h.snippet, 160)} | {_cell(hold, 50)} | [open]({h.url}) |")
    md = "\n".join(lines) + "\n"
    if md_path:
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md)
    if json_path:
        with open(json_path, "w", encoding="utf-8") as f:
            for h in hits:
                f.write(json.dumps(h.to_dict(), ensure_ascii=False) + "\n")
    return md


def append_findings(findings_path, log_entries, sources=None, records=None):
    """Append to findings.json log/sources/records. Never rewrites other keys; creates lists if missing.

    Skips sources/records whose id is already present. Writes atomically (temp file + rename).
    """
    data = {}
    if os.path.exists(findings_path):
        with open(findings_path, encoding="utf-8") as f:
            data = json.load(f)
    for key, items in (("log", log_entries), ("sources", sources), ("records", records)):
        if not items:
            continue
        lst = data.setdefault(key, [])
        ids = {x.get("id") for x in lst if isinstance(x, dict) and x.get("id")}
        for it in items:
            if key != "log" and it.get("id") and it["id"] in ids:
                continue
            lst.append(it)
    tmp = findings_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, findings_path)


def log_entry(portal_id, query, params, result, by, question="", person=None, next_step=""):
    """One findings.json log entry for a portal query (coverage_checked is always false for automation)."""
    e = {"date": _dt.date.today().isoformat(), "question": question or query, "source": portal_id,
         "params": params, "result": result, "coverage_checked": False, "by": by}
    if person:
        e["person"] = person
    if next_step:
        e["next"] = next_step
    return e


def clean_html(s):
    """Strip tags; <em>/<b> highlight markers become **…**."""
    s = re.sub(r"</?(em|b|strong|mark)>", "**", s or "", flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    import html as _html
    return re.sub(r"\s+", " ", _html.unescape(s)).strip()


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    print(__doc__)
