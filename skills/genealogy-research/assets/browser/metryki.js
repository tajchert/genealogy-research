// metryki.js — metryki.genealodzy.pl helpers. Run on a metryki.genealodzy.pl page (same origin).
// Collection id N (e.g. 2135); kt 1 = births (index files SkU-NN), 2 = marriages (SkM-NN), 3 = deaths (SkZ-NN).
// Act files are named by act range ("077-078.jpg"). Images come from metbox3 (browser only). Needs viewer.js.
window.MG = window.MG || {};
MG.files = async (id, y, kt) => {
  const h = await (await fetch(`/id${id}-sy${y}-kt${kt}`)).text();
  return [...new Set([...h.matchAll(/plik=([^"&']+\.jpe?g)/gi)].map(m => decodeURIComponent(m[1])))];
};
MG.actFile = async (id, y, kt, n) => (await MG.files(id, y, kt)).filter(f => {
  const m = f.match(/^0*(\d+)(?:-0*(\d+))?\.jpe?g$/i);
  return m && +m[1] <= n && n <= +(m[2] || m[1]);
});
MG.indexFiles = async (id, y, kt) => (await MG.files(id, y, kt)).filter(f => /^Sk[UMZ]/i.test(f));
MG.src = async (id, y, kt, file) => {
  const pg = await (await fetch(`/index.php?op=pg&id=${id}&sy=${y}&kt=${kt}&plik=${encodeURIComponent(file)}`)).text();
  const m = pg.match(/https?:\/\/metbox\d*[^"' ]+metryka_get\.php\?[^"' ]+/);
  return m ? m[0].replace(/&amp;/g, '&') : null;
};
// Example: const f = (await MG.actFile(2135,1906,2,77))[0]; await V.view(await MG.src(2135,1906,2,f), {w:2600});
'metryki ready';
