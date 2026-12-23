# Newspapers by country: where to search and what to type

Checked Dec 2026. Portal ids in backticks or lower case run with `newspaper_search.py --portals <id>` (or `--country <code>`);
"by hand" means the site refuses scripts and the user opens the link. Words are the local terms for death and marriage
notices. Poland and its neighbours: `sources-poland-east.md`. Austria, Germany, France, Benelux, Australia: `sources-west-diaspora.md`.

Contents: United States and Canada · Nordic countries, Britain, Luxembourg, Switzerland, New Zealand · Italy, Iberia, Greece, Cyprus · Central and south-eastern Europe · Latin America, Caribbean, South Africa · Polish-American papers

## United States and Canada

- US, connected: Nebraska, North Carolina, Georgia, South Carolina (open_oni); Texas, Oklahoma (unt_newspapers);
  Utah (udn); Ohio (contentdm_news). Elsewhere use chronam and internet_archive.
  Death notice: "obituary", "died", "funeral"; Polish papers: "zmarł", "śp.", "nekrolog", "pogrzeb".
  Wedding: "marriage", "wedding", "marriage licenses"; Polish: "ślub", "wesele".
- US, walled for scripts: Michigan (Digital Michigan), Illinois (IDNC), New York (NYS Historic Newspapers, HRVH),
  California (CDNC), Colorado, Virginia, Washington, Wyoming, Oregon, Montana site gone. Links rows only.
- US, not reachable or nothing found: Pennsylvania News Archive (connection reset), Wisconsin (no free statewide
  site found), New Jersey, Connecticut, Maryland (no own search site found). Minnesota Hub (JS app) and
  Massachusetts Digital Commonwealth (mostly clippings) not tested as searches.
- US, not tested: Missouri sites beyond shsmo CONTENTdm, Arizona, Kentucky, Indiana (walled earlier), Iowa and
  other states not named above.
- Canada: Canadiana (script), BAnQ for Quebec (browser). Ontario (OurOntario, INK) and UBC BC newspapers are walled;
  SFU is closed to robots; Manitobia is gone and its domain now serves casino spam: never link it.
  Peel's Prairie Provinces content is on Internet Archive (collection:peel); not tested with the adapter.
  French: "décès", "nécrologie", "funérailles", "mariage".

## Nordic countries, Britain, Luxembourg, Switzerland, New Zealand

- Norway: `no_nb` first; all Norwegian papers, many Norwegian-American ones absent except a few (Norgesposten).
  Death notice "dødsannonse", wedding "bryllup", "vielse". Kowalski appears in Polish news and residents.
- Sweden: `se_kb` for papers before 1920 (open). Later: tidningar.kb.se, mostly on site at libraries.
  Its search page showed no hits at all when tried (Dec 2026). "dödsannons", "vigsel", "bröllop".
- Denmark: `dk_mediestream` in the browser (35 million pages; newer ones on site). Includes Der Nordschleswiger.
  "dødsannonce", "bryllup".
- Finland: `fi_digi` first; Finnish and Swedish press, plus Finnish-American papers (New Yorkin Uutiset, Raivaaja).
  "kuolinilmoitus", "häät", "vihitty". Russian-era news names Poles often, spelled Kovalski too.
- Iceland, Faroes, Greenland: `is_timarit` by hand. "andlát", "brúðkaup".
- Luxembourg: `lu_bnl` first (German and French). Words "Todesanzeige", "Zivilstand", "mariage", "décès".
  Polish miners and farm workers show up in "Zivilstand" columns.
- Switzerland: `ch_enewspaperarchives` by hand; e-periodica.ch for journals and the trade gazette;
  scriptorium.ch for Vaud; letempsarchives.ch for Geneva/Lausanne dailies. "Todesanzeige", "avis de décès".
- New Zealand: `nz_digitalnz` covers Papers Past to 1945. "death notice", "marriage", "obituary".
- Britain: `gb_gazette` for naturalisations and deceased estates; Wales `gb_welsh` by hand (free, to ~1919);
  general papers only in `gb_bna` (paid; some pages free with an account). Libraries often give free access.
- Ireland: no free national full-text site found. Irish Newspaper Archives is paid (free in many libraries).

## Italy, Iberia, Greece, Cyprus

- Italy: La Stampa (Turin, 1867-2006, Italian, full text) first. South Tyrol (German): Tessmann, by hand. National:
  Emeroteca Digitale (internetculturale.it) and BNCR digiteca, title and year browsing, no full text seen.
  digiteca.bsmc.it timed out. Words: necrologio, annunci funebri; nozze, matrimonio.
- Spain: digibis first (Galicia, Castile and Leon, Aragon, Andalusia). Madrid's regional library by hand. National
  Prensa Histórica and BNE Hemeroteca refuse scripts (403). Catalonia ARCA timed out. Words: esquela, necrológica,
  defunción; boda, enlace matrimonial.
- Portugal: no full-text newspaper search found. Hemeroteca Digital de Lisboa shows a Cloudflare check even in
  the shared browser; BNP digital library shows its own verification page. Casa Comum (Fundação Mário Soares)
  searches catalogue descriptions of clippings and papers (title, subject), not the printed text.
  Words: necrologia, falecimento; casamento.
- Greece: efimeris_nlg (Athens and Thessaloniki dailies 1883-1983), surname in Greek letters. Words: κηδεία,
  πένθος; γάμοι.
- Cyprus: hephaestus (about 1880-1955). Words: κηδεία, θάνατος; γάμοι.
- Malta: nothing usable found quickly. Findmypast (paid) has the Daily Malta Chronicle (not checked here).

## Central and south-eastern Europe

- Slovakia: dikda first. Much is in copyright (on-site or registered). Also Hungarian and German titles.
  Words: úmrtné oznámenie, parte; sobáš.
- Slovenia: dlib_si first; also German papers (Laibacher Zeitung) and US Slovene papers (Amerikanski Slovenec).
  Words: osmrtnica; poroka.
- Croatia: nsk_hr by hand; dnc.nsk.hr did not connect. dlib_si and pretraziva hold some Croatian material.
  Istarske novine online (ino.com.hr) is browse by issue only. Words: osmrtnica; vjenčanje.
- Serbia: pretraziva first. Words: читуља / čitulja, умрли; венчање / venčanje.
- Bosnia and Herzegovina: nothing usable (digitalna.nub.ba did not connect); try pretraziva. Words: osmrtnica.
- North Macedonia: nothing usable (dlib.mk shows a server default page); try pretraziva.
- Romania: bcucluj by hand (Transylvania, Bukovina). documente.bcucluj.ro not explored; Arcanum is paid.
  digibuc.ro is a DigiTool menu, not explored. Words: necrolog; căsătorie, cununie.
- Moldova: moldavica. Latin script; a Cyrillic name (Попов) found nothing. Words: necrolog; cununie.
- Belarus: nothing usable for newspaper full text. elib.nlb.by did not connect (script or browser).
  kamunikat.org has a catalogue search and Belarusian periodicals. Words: некралог; вяселле.
- Bulgaria: plovdiv first; includes the State Gazette (Държавен вестник) with court and name notices.
  Words: некролог, възпоменание; венчавка, сватба. digital.nationallibrary.bg did not connect.
- Polish-language papers (Wilno, Minsk, Czernowitz): none found on these sites. Try polona, epaveldas, anno
  (not checked for those titles here).

## Latin America, Caribbean, South Africa

- Argentina: nothing full-text and scriptable found. AHIRA (ahira.com.ar) searches magazine issue titles only.
  Some issues of Polish papers (Głos Polski, 1927 and 1932) are in pbc.uw.edu.pl. Boletín Oficial is the
  government gazette (not tested). Words: fallecimiento, q.e.p.d., enlace, casamiento.
- Uruguay: Anaforas (anaforas.fic.edu.uy) refuses scripted search; use it by hand. Biblioteca Nacional site
  did not answer. Words: fallecimiento, enlace.
- Chile: Biblioteca Nacional Digital answered 403 to the search page; browse by hand. Memoria Chilena has
  articles about papers. Words: defunción, matrimonio.
- Mexico: hndm first. Words: falleció, defunción, esquela, matrimonio, enlace.
- South Africa: eggsa_newspapers first (notices). NLSA digital site did not answer; SA Media (Sabinet) is
  paid. Words: died, married; Afrikaans oorlede, getroud.
- Brazil: br_hemeroteca by hand (exact phrase, per title). Polish press (Lud, Gazeta Polska w Brazylii):
  browse the CEPOL/UFPR collection (no text layer); some Lud issues are in pbc.uw.edu.pl. Santa Catarina and
  Paraná state sites did not answer from here. Words: falecimento, nota de falecimento, casamento.
- Cuba, Caribbean, Panama: dloc first. Words: fallecimiento, enlace, died, wedding.
- Peru and Paraguay: national library sites did not answer. Colombia: biblioteca digital up, not tested.
- Namibia: not checked.

## Polish-American papers

| Title | Place | Years | Where digitised | How to search |
|---|---|---|---|---|
| Gwiazda Zachodu / Western Star | Omaha NE | 1900-1945 | Nebraska Newspapers (free, OCR) | open_oni, --titles sn83045201 (430 Kowalski hits) |
| Dziennik Chicagoski | Chicago IL | 1890-1971 | Chronicling America; Ancestry 1890-1922 (paid) | chronam in browser, LCCN sn83045747 |
| Ameryka-Echo | Toledo OH | 1902-1971 | Chronicling America | chronam in browser, LCCN sn83045274 |
| Zgoda | Chicago IL | run not checked (1902 issue seen) | Chronicling America | chronam in browser, LCCN 2017218621 |
| Dziennik Związkowy | Chicago IL | 1908- | CRL 1908-1917 (restricted); Jagiellonian JBC 1936-1999 (access not checked) | https://jbc.bj.uj.edu.pl/dlibra/publication/680028 |
| Dziennik Polski | Detroit MI | 1904- | no free digital copy confirmed (microfilm), LCCN sn81002233 | library microfilm |
| Kuryer Polski | Milwaukee WI | 1888-1962 | not confirmed | not checked |
| Gwiazda Polarna | Stevens Point WI | 1908- | not confirmed | not checked |
| Dziennik dla Wszystkich | Buffalo NY | not checked | not confirmed | not checked |
| Nowiny Minnesockie, Rolnik, Nowy Świat, Naród Polski, Straż | MN, WI, NY, IL, PA | not checked | not confirmed | not checked |
