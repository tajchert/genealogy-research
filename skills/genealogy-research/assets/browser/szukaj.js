// szukaj.js — szukajwarchiwach.gov.pl helpers. Run on any www.szukajwarchiwach.gov.pl page (same origin).
// Needs viewer.js for display. Caches by UNIT id in localStorage (survives navigation within the site).
// Politeness: list units once per fonds, map each unit once, 300-500 ms between pages. On 'BLOCKED'
// stop and ask the user to tick the security check in the browser pane; then open a fresh tab.
window.SZ = window.SZ || {};
SZ.scans = (() => { try { return JSON.parse(localStorage.getItem('SZ.scans') || '{}'); } catch (e) { return {}; } })();
SZ.units = SZ.units || {};
SZ.blocked = h => /Incapsula|incident_id|Additional security check/i.test(h) && h.length < 8000;
SZ.sleep = ms => new Promise(r => setTimeout(r, ms));
SZ.save = () => { try { localStorage.setItem('SZ.scans', JSON.stringify(SZ.scans)); } catch (e) {} };
// All units of a fonds (zespół) with their descriptions: [{id, text}] — find the year/type you need here.
SZ.listUnits = async (zespol, maxPages = 10) => {
  const rows = [];
  for (let cur = 1; cur <= maxPages; cur++) {
    const h = await (await fetch(`/zespol/-/zespol/${zespol}?_Zespol_javax.portlet.action=zmienWidok&_Zespol_nameofjsp=jednostki&_Zespol_resetCur=false&_Zespol_delta=200&_Zespol_cur=${cur}`)).text();
    if (SZ.blocked(h)) return 'BLOCKED';
    const d = new DOMParser().parseFromString(h, 'text/html');
    const r = [...d.querySelectorAll('tr')].map(tr => {
      const a = tr.querySelector('a[href*="jednostka/-/jednostka/"]');
      const m = a && a.getAttribute('href').match(/jednostka\/(\d+)/);
      return m ? {id: m[1], text: [...tr.cells].map(c => c.innerText.trim().replace(/\s+/g, ' ')).join(' | ')} : null;
    }).filter(Boolean);
    const fresh = r.filter(x => !rows.some(y => y.id === x.id));
    if (!fresh.length) break;
    rows.push(...fresh);
    await SZ.sleep(500);
  }
  SZ.units[zespol] = rows;
  return rows;
};
// Map scan number -> image hash for one unit (jednostka). Returns {count} or 'BLOCKED'.
SZ.grab = async (unit, maxPages = 10) => {
  if (SZ.scans[unit] && Object.keys(SZ.scans[unit]).length) return {count: Object.keys(SZ.scans[unit]).length, cached: true};
  const map = {};
  for (let cur = 1; cur <= maxPages; cur++) {
    const h = await (await fetch(`/jednostka/-/jednostka/${unit}?_Jednostka_delta=200&_Jednostka_resetCur=false&_Jednostka_cur=${cur}&_Jednostka_id_jednostki=${unit}`)).text();
    if (SZ.blocked(h)) return 'BLOCKED';
    let added = 0;
    // 1) DOM: thumbnail img + .number-of-scan in the same tile
    const d = new DOMParser().parseFromString(h, 'text/html');
    d.querySelectorAll('img[src*="photos.szukajwarchiwach.gov.pl"]').forEach(img => {
      const hash = (img.getAttribute('src').match(/([0-9a-f]{64})_/) || [])[1];
      let el = img, num = null;
      for (let i = 0; i < 5 && el && !num; i++) { el = el.parentElement; const n = el && el.querySelector('.number-of-scan'); if (n) num = n.textContent.trim().match(/\d+/)?.[0]; }
      if (hash && num && !map[num]) { map[num] = hash; added++; }
    });
    // 2) regex fallback
    if (!added) {
      const re = /photos\.szukajwarchiwach\.gov\.pl\/([0-9a-f]{64})_mid[\s\S]{0,400}?class="number-of-scan">\s*(\d+)/g;
      let m; while ((m = re.exec(h))) { if (!map[m[2]]) { map[m[2]] = m[1]; added++; } }
    }
    if (!added) break;
    await SZ.sleep(400);
  }
  SZ.scans[unit] = map; SZ.save();
  return {count: Object.keys(map).length};
};
// One unit's title, signature and dates — for a unit id already in your notes. Never loop over sequential ids
// (that triggers the bot check); use SZ.listUnits(<fonds>) to discover units.
SZ.unitInfo = async unit => {
  const h = await (await fetch(`/jednostka/-/jednostka/${unit}`)).text();
  if (SZ.blocked(h)) return 'BLOCKED';
  const t = h.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  const m = t.match(/Sygnatura (\S+) Daty (\S+ - \S+)/);
  return {unit, title: (h.match(/og:title" content="([^"]*)"/) || [])[1], sygn: m && m[1], dates: m && m[2]};
};
// Another helper's or an earlier session's unit map is in localStorage ('SZ.scans') on this origin: after
// re-pasting szukaj.js, SZ.src(unit, n) works at once with no page loads — handy for quick re-reads by the main session.
SZ.src = (unit, n, size = '_max') => {
  const h = (SZ.scans[unit] || {})[n];
  return h ? `https://photos.szukajwarchiwach.gov.pl/${h}${size}` : null;  // size '_mid' = thumbnail
};
SZ.last = (unit, k = 10) => Object.keys(SZ.scans[unit] || {}).map(Number).sort((a, b) => a - b).slice(-k);
// Examples:
//   await SZ.listUnits(4146)                       -> pick the unit for the year
//   await SZ.grab(123456)                          -> {count: 61}
//   await V.crops(SZ.last(123456,10).map(n=>[n, SZ.src(123456,n,'_mid')]), {cw:170, ch:230})  // find the index
//   await V.view(SZ.src(123456,28), {w:2600, x:1400, y:1100})                                 // read an act
'szukaj ready';
