// viewer.js — generic scan viewer for any site (szukajwarchiwach, metryki, FamilySearch).
// Paste into the browser's javascript tool. Draws into a fixed overlay so the site's page survives;
// V.close() removes it. Helpers vanish on navigation: re-paste after every navigate/new tab.
window.V = window.V || {};
V.ov = () => {
  let o = document.getElementById('gen-ovl');
  if (!o) { o = document.createElement('div'); o.id = 'gen-ovl'; document.body.appendChild(o); }
  o.style.cssText = 'position:fixed;inset:0;z-index:2147483647;background:#111;overflow:hidden';
  return o;
};
V.load = img => new Promise(r => {
  if (img.complete && img.naturalWidth) return r(img.naturalWidth + 'x' + img.naturalHeight);
  img.onload = () => r(img.naturalWidth + 'x' + img.naturalHeight);
  img.onerror = () => r('error');
  setTimeout(() => r('timeout'), 30000);
});
// One image with pan/zoom. w = rendered width in CSS px (viewport ~1700): 2500-4000 for normal text,
// up to 10000 for faint text. x/y = offsets in rendered px. rotate 90/-90 for vertical margin notes.
V.view = (src, {w = 1700, x = 0, y = 0, filter = 'contrast(1.5)', rotate = 0} = {}) => {
  const o = V.ov();
  o.innerHTML = `<img src="${src}" style="position:absolute;width:${w}px;left:${-x}px;top:${-y}px;` +
    `filter:${filter};transform-origin:0 0;${rotate ? `transform:rotate(${rotate}deg)` : ''}">`;
  return V.load(o.querySelector('img'));
};
// The same fractional region (x,y,w,h in 0..1) of many images as a labelled grid.
// items = [[label, src], ...]. Use for finding indexes (last ~10 scans), section ends, margins.
// Keep to <= 60 thumbnails per sheet on szukajwarchiwach.
V.crops = async (items, {x = 0, y = 0, w = 1, h = 1, cw = 200, ch = 150, filter = 'contrast(1.4)'} = {}) => {
  const o = V.ov(); o.innerHTML = '';
  const d = document.createElement('div'); d.style.cssText = 'display:flex;flex-wrap:wrap;gap:2px'; o.appendChild(d);
  const res = await Promise.all(items.map(([label, src]) => {
    const c = document.createElement('div');
    c.style.cssText = `width:${cw}px;height:${ch}px;overflow:hidden;position:relative;border:1px solid #c00;box-sizing:border-box;background:#fff`;
    const img = new Image(); const iw = cw / w;
    img.style.cssText = `position:absolute;width:${iw}px;left:${-x * iw}px;filter:${filter}`;
    img.src = src; c.appendChild(img);
    c.insertAdjacentHTML('beforeend', `<b style="position:absolute;top:0;right:0;background:yellow;font:10px sans-serif;padding:1px 3px">${label}</b>`);
    d.appendChild(c);
    return V.load(img).then(s => { if (img.naturalWidth) img.style.top = (-y * iw * img.naturalHeight / img.naturalWidth) + 'px'; return s; });
  }));
  return res.filter(s => s === 'error' || s === 'timeout').length + ' failed of ' + items.length;
};
V.close = () => { document.getElementById('gen-ovl')?.remove(); return 'closed'; };
'viewer ready';
