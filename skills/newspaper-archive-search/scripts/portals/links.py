"""Portals the user opens by hand: one table, one link builder, no request ever sent.

Scripts are refused there (bot check, geoblock, robots.txt), and we do not try to get past that. The runner skips
these portals and prints the one-click link; a direct search() raises WallError with the same link. The link carries
the words only (phrases quoted, the first form of each name group); the other features are reported as unsupported
and left to the site's own form. Sites whose links carry more have their own class below the builder.

Fields: id, name, regions, status, url ({q} = the encoded words; no {q} = a page without a search address),
wall (reason in the WallError), and where they differ from the default:
  param         name of the words in compile_query()["params"] (None = nothing to send)
  safe          characters left unencoded in the link; None = quote_plus
  quote_forms   quote a name form of several words
  phrases       False: the words go unquoted, and phrases count as unsupported
  place_text    search() without a Query adds the place to the words
"""
import re
import unicodedata
import urllib.parse

from portal_common import FEATURES, WallError, date_bounds, query_features

ADAPTERS = []      # what portal_common.load_portals() reads


class Link:
    extra = {}

    def __init__(self, id, name, regions, status, url, wall, param="q", safe="/", quote_forms=False, phrases=True,
                 place_text=False, **facts):
        self.__name__ = f"portals.links.{id}"
        self.PORTAL = {"id": id, "name": name, "kinds": ["newspaper"], "regions": regions.split(), "needs": "manual",
                       "key_env": None, "status": status, "manual_url": url, **self.extra, **facts}
        self.wall, self.param, self.safe = wall, param, safe
        self.quote_forms, self.phrases, self.place_text = quote_forms, phrases, place_text
        ADAPTERS.append(self)

    def link(self, text):
        enc = urllib.parse.quote_plus(text) if self.safe is None else urllib.parse.quote(text, safe=self.safe)
        return self.PORTAL["manual_url"].replace("{q}", enc)

    def words(self, q):
        def quoted(t):
            return f'"{t}"' if self.phrases and " " in t else t
        return " ".join([quoted(t) for t in q.all] + [f'"{p}"' if self.phrases else p for p in q.phrases]
                        + [quoted(g[0]) if self.quote_forms else g[0] for g in q.any if g]
                        + [t for ts, _ in q.near for t in ts] + ([q.place] if q.place else []))

    def compile_query(self, q):
        text = q.raw or self.words(q)
        uns = query_features(q) - ({"phrase"} if self.phrases else set())
        return {"query": text, "params": {self.param: text} if self.param else {},
                "unsupported": sorted(uns, key=FEATURES.index), "url": self.link(text)}

    def plain_link(self, query, years, place):
        if self.place_text and place and place.lower() not in query.lower():
            query = f"{query} {place}"
        return self.link(query)

    def search(self, http, query, *, years=None, place=None, limit=20, q=None):
        raise WallError(self.compile_query(q)["url"] if q is not None else self.plain_link(query, years, place),
                        self.wall)


class Lehmann(Link):
    def words(self, q):
        """Lehmann lists persons by surname + first name: the name alone when there is one."""
        for terms, _ in q.near:
            if len(terms) >= 2:
                return " ".join(terms)
        return " ".join([f'"{t}"' if " " in t else t for t in q.all] + [f'"{p}"' for p in q.phrases]
                        + [g[0] for g in q.any if g])


class DocReader(Link):
    """Hemeroteca Digital Brasileira: one link searches ONE title and decade. Default: Correio da Manhã (Rio), ids
    089842_01 = 1901-1909, _03 = 1920-1929, _07 = 1960-1969 (titles read Dec 2026; the others follow the order)."""
    extra = {"capabilities": {"phrase"}}

    @staticmethod
    def _bib(year):
        part = 1 if not year or year < 1910 else min(7, (year - 1900) // 10 + 1)
        return f"089842_{part:02d}"

    @staticmethod
    def _latin1(text):
        """The DocReader reads latin-1: keep those letters, strip accents from the others (Kościuszko)."""
        out = []
        for c in text.replace("ł", "l").replace("Ł", "L"):
            if ord(c) > 255:
                c = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x))
            out.append(c)
        return "".join(out)

    def _url(self, text, year):
        enc = urllib.parse.quote(self._latin1(text), encoding="latin-1", errors="replace")
        return self.PORTAL["manual_url"].format(q=enc).replace("089842_01", self._bib(year))

    def compile_query(self, q):
        words = [q.raw] if q.raw else list(q.all) + [f'"{p}"' for p in q.phrases] + [g[0] for g in q.any if g]
        words += [] if q.raw else [f'"{" ".join(terms)}"' for terms, _ in q.near]
        if q.place:
            words.append(q.place)
        text = " ".join(f'"{w}"' if " " in w and not w.startswith('"') and not q.raw else w for w in words)
        uns = {f for f, v in (("boolean", any(len(g) > 1 for g in q.any)), ("not", q.exclude), ("near", q.near),
                              ("fuzzy", q.fuzzy), ("title", q.titles), ("language", q.language),
                              ("sort", q.sort not in ("", "relevance"))) if v}
        lo, hi = date_bounds(q)
        if (lo or hi) and not (lo and hi and self._bib(int(lo[:4])) == self._bib(int(hi[:4])) and lo[:4] >= "1901"):
            uns.add("date_year")          # one link = one decade
        return {"query": text, "params": {}, "unsupported": sorted(uns),
                "url": self._url(text, int(lo[:4]) if lo else None)}

    def plain_link(self, query, years, place):
        text = f"{query} {place}" if place and place.lower() not in query.lower() else query
        return self._url(text, years[0] if years else None)


class PapersPast(Link):
    """Parameters from the site's own advanced form (not proven live, the site is walled): query= (all words,
    "phrases"), start_date= / end_date= (DD-MM-YYYY), title=<paper code, e.g. NZH>. The rest has no parameter."""
    extra = {"capabilities": {"phrase", "boolean", "date_day", "date_year", "title"}, "proven_live": False}

    def compile_query(self, q):
        def term(t):
            t = t.strip().replace('"', "")
            return f'"{t}"' if " " in t else t
        words = [term(t) for t in q.all] + [f'"{p}"' for p in q.phrases] + [term(g[0]) for g in q.any if g]
        words += [term(t) for terms, _ in q.near for t in terms]
        if q.place and q.place.lower() not in " ".join(words).lower():
            words.append(term(q.place))
        text = q.raw or " ".join(words)
        params = [("query", text)]
        params += [(k, "-".join(reversed(d.split("-")))) for k, d in zip(("start_date", "end_date"), date_bounds(q)) if d]
        codes = [t.strip() for t in q.titles if re.fullmatch(r"[A-Z]{2,8}", t.strip())]
        if codes:
            params.append(("title", ",".join(codes)))
        uns = {f for f, v in (("group", any(len(g) > 1 for g in q.any)), ("near", q.near), ("not", q.exclude),
                              ("wildcard", any(re.search(r"[*?]", w) for w in words)),
                              ("title", len(codes) != len(q.titles)), ("fuzzy", q.fuzzy), ("language", q.language),
                              ("region", q.region), ("pub_place", q.pub_place),
                              ("sort", q.sort not in ("", "relevance"))) if v}
        return {"query": text, "params": params, "unsupported": sorted(uns),
                "url": "https://paperspast.natlib.govt.nz/newspapers?" + urllib.parse.urlencode(params)}

    def plain_link(self, query, years, place):
        return self.PORTAL["manual_url"].replace("{q}", query.replace(" ", "+"))


# ------------------------------------------------------------------ the table (statuses checked Dec 2026)

# The search URL has not been seen working from here.
Link("banq", "BAnQ numerique (Quebec)", "ca",
     "checked Dec 2026: Radware bot page for scripts; open in your own browser; manual URL not seen working",
     "https://numerique.banq.qc.ca/patrimoine/recherche?q={q}", "manual portal (Radware bot page)", quote_forms=True,
     about="Quebec press")

# robots.txt also closes /simple-search for `*`. Seen working in a browser: Kowalski, 51 results with issue date and
# title, sortable by issue date, up to 100 per page. Phrase and boolean syntax were not tested.
Link("bcucluj", "BCU Cluj digital library (Romania, Transylvania)", "ro",
     "checked Dec 2026: full-text search works in a browser only (scripts get HTTP 403)",
     "https://dspace.bcucluj.ro/simple-search?query={q}", "manual portal (scripts are refused)",
     param="query", safe=None, phrases=False,
     about="Romanian and Transylvanian press")

# The page fills its occurrence counter with JavaScript and ships a CAPTCHA add-on. Seen in a browser: pesq=Kosciuszko
# on bib 089842_01 showed the "Ocorrencias" counter (0/1).
DocReader("br_hemeroteca", "Hemeroteca Digital Brasileira (BN Brasil)", "br diaspora",
          "checked Dec 2026: browser only (counter filled by JavaScript, CAPTCHA add-on); one title per search",
          "https://memoria.bn.gov.br/DocReader/DocReader.aspx?bib=089842_01&pesq={q}&pagfis=1",
          "manual portal (browser only). The link searches Correio da Manhã for one decade; pick other titles "
          "(Jornal do Commercio, Gazeta de Notícias, state papers) on the site",
     about="Brazilian press")

# The search URL was not seen working.
Link("ch_enewspaperarchives", "e-newspaperarchives.ch (Switzerland)", "ch",
     "checked Dec 2026: Cloudflare check for scripts and the automated browser; open it yourself; manual URL not seen working",
     "https://www.e-newspaperarchives.ch/?a=q&txq={q}", "manual portal (Cloudflare security check)",
     safe="", quote_forms=True, place_text=True,
     about="Swiss press")

# Estonian, Baltic German and Russian periodicals from 1675. The advanced URL parameters could not be checked.
Link("digar", "DIGAR / dea.digar.ee (Estonia)", "ee lv ru",
     "checked Dec 2026: Cloudflare challenge for scripts and headless browsers; open in your own browser",
     "https://dea.digar.ee/?q={q}", "manual portal (Cloudflare challenge)",
     about="press of Estonia from 1675")

# robots.txt disallows / for every agent. In a browser the URL works without login (Kowalski: 7436 hits, filters by
# paper and place); newer pages need a library. Includes Der Nordschleswiger (German minority).
Link("dk_mediestream", "Mediestream newspapers (Denmark)", "dk de",
     "checked Dec 2026: robots.txt closes the site to scripts; the URL works in a browser without login",
     "https://www2.statsbiblioteket.dk/mediestream/avis/search/{q}", "manual portal (robots.txt disallows everything)",
     safe="", quote_forms=True, place_text=True,
     about="Danish press, Der Nordschleswiger included")

# Also inside Findmypast. The search URL was not seen working.
Link("gb_bna", "British Newspaper Archive (paid)", "gb ie",
     "checked Dec 2026: security check for scripts; reading pages needs a paid account",
     "https://www.britishnewspaperarchive.co.uk/search/results?basicsearch={q}",
     "manual portal (paid site with a security check)", safe="", quote_forms=True, place_text=True,
     about="British and Irish press")

# Papers to about 1919. The search URL was not seen working.
Link("gb_welsh", "Welsh Newspapers (National Library of Wales)", "gb",
     "checked Dec 2026: Cloudflare check for scripts and the automated browser; free in your own browser; "
     "manual URL not seen working",
     "https://newspapers.library.wales/search?query={q}", "manual portal (Cloudflare security check)",
     safe="", quote_forms=True, place_text=True,
     about="Welsh papers to about 1919")

# Award, loss and personnel records of 20th-century wars; contents not verified from here. The last_name= pattern is
# from the site's public form and could not be verified (the host does not answer).
Link("gwar", "GWAR / gwar.mil.ru (Ministry of Defence archive database)", "ru pl by ua",
     "checked Dec 2026: TLS handshake stalls from outside Russia (geoblock); open in your own browser",
     "https://gwar.mil.ru/heroes/?last_name={q}", "manual portal (geoblock: no TLS handshake)", param="last_name",
     about="Russian army award, loss and personnel records")

# Not verified in a browser; no full-text search is known.
Link("hemeroteca_lisboa", "Hemeroteca Digital de Lisboa (Portugal)", "pt",
     "checked Dec 2026: Cloudflare check for scripts; browse titles and years by hand",
     "https://hemerotecadigital.cm-lisboa.pt/", "manual portal (Cloudflare check); browse by title and year",
     about="Portuguese press")

# The URL form follows the site's search page and could not be tested; if it fails, use the search box on the start
# page. Austro-Hungarian loss lists 1914-1919 are also in ANNO (--portals anno --title Verlustliste).
Link("hungaricana", "Hungaricana Library (Hungary)", "hu sk ro rs ua at",
     "checked Dec 2026: HTTP 403 for scripts, even the start page; open in your own browser",
     "https://library.hungaricana.hu/hu/search/results/?query={q}", "manual portal (HTTP 403 for scripts)",
     param="query",
     about="Hungarian press, yearbooks, address books")

# The search URL was not seen working.
Link("is_timarit", "Timarit.is (Iceland, Faroes, Greenland)", "is",
     "checked Dec 2026: Cloudflare security check for scripts and the automated browser; open it yourself; "
     "manual URL not seen working",
     "https://timarit.is/?q={q}", "manual portal (Cloudflare security check)",
     safe="", quote_forms=True, place_text=True,
     about="Icelandic, Faroese and Greenlandic press")

# Polish, Yiddish, Hebrew and German titles. The search-form parameters are undocumented and were not verified.
Link("jpress", "JPress (National Library of Israel)", "il pl ua by lt",
     "checked Dec 2026: Cloudflare block for scripts; open in your own browser",
     "https://www.nli.org.il/en/newspapers/jpress?query={q}", "manual portal (Cloudflare block)", param="query",
     about="Jewish press in Polish, Yiddish, Hebrew, German")

# The URL is the Visual Library's usual quick search, not testable behind the wall: if it opens the start page, type
# the name into the box and pick "Lehmann" under the periodicals. One line per person: name, occupation, address.
Lehmann("lehmann", "Lehmann Vienna address books (Wienbibliothek Digital)", "at cz hu pl",
        "checked Dec 2026: proof-of-work 'Verifying your browser' page for scripts; open in your own browser; "
        "manual URL untested",
        "https://digital.wienbibliothek.at/search/quick?query={q}", "manual portal (proof-of-work challenge)",
        param="query",
     about="Vienna address books 1859-1942")

# The older "Stare hrvatske novine" (dnc.nsk.hr) did not connect at all. The address of a search was NOT seen.
# Scripted substitutes with Croatian material: pretraziva (Serbia) and dlib_si (Slovenia).
Link("nsk_hr", "NSK Zagreb digital library (Croatia)", "hr ba",
     "checked Dec 2026: Cloudflare bot check; open in your own browser and type the search",
     "https://digitalna.nsk.hr/", "manual portal (Cloudflare bot check); type the words in the site's search box",
     param=None, phrases=False,
     about="Croatian press")

# Scripted substitute: nz_digitalnz has the same articles to 1945.
PapersPast("paperspast", "Papers Past (NLNZ)", "nz world",
           "checked Dec 2026: Incapsula challenge for scripts and headless browser -> manual link only",
           "https://paperspast.natlib.govt.nz/newspapers?query={q}", "bot wall (Incapsula); open manually",
     about="New Zealand press 1839-1950")

# Every /search is redirected to /challenge-ru.html; the home page loads. The key= pattern is from the site's form.
Link("prlib", "Presidential Library (prlib.ru)", "ru by ua pl",
     "checked Dec 2026: search sits behind a JS 'security check' page (challenge-ru.html); open in your own browser",
     "https://www.prlib.ru/search?key={q}", "manual portal (browser security check)", param="key",
     about="Russian official and regional prints")

# /search/?q= is the site's documented search URL; its filters could not be checked behind the geoblock.
Link("rusneb", "NEB / rusneb.ru (National Electronic Library)", "ru by ua pl",
     "checked Dec 2026: 403 'turn off your VPN' geoblock page for scripts; open in your own browser",
     "https://rusneb.ru/search/?q={q}", "manual portal (geoblock: 403 VPN page)",
     about="Russian national digital library")

# Bunny Shield check (403). The search page address comes from a web search and was not opened.
Link("tessmann", "Tessmann digital (South Tyrol newspapers)", "it at",
     "checked Dec 2026: robots.txt bars Claude-SearchBot and scripts get a bot check; user opens it by hand; "
     "address not opened",
     "https://digital.tessmann.it/tessmannDigital/Zeitungsarchiv/Suche",
     "manual portal (bot check); type the query on the page",
     about="South Tyrol press")
