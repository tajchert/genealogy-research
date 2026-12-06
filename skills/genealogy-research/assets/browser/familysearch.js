// familysearch.js — FamilySearch film images. Run in a tab on www.familysearch.org AFTER the user has
// signed in themselves (never type their password). Needs viewer.js. Padlocked films return no images.
window.FS = window.FS || {films: {}};
FS.B = 'https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/';
// List the image ARKs of a film by its DGS number (e.g. '004431036'). Returns the image count.
FS.film = async dgs => {
  const r = await fetch('/search/filmdatainfo/image-data', {
    method: 'POST', credentials: 'include',
    headers: {'content-type': 'application/json', accept: 'application/json'},
    body: JSON.stringify({type: 'film-data', args: {dgsNum: String(dgs), state: {i: '0', viewMode: 'i', selectedImageIndex: 0}, locale: 'en'}})
  });
  if (!r.ok) return 'HTTP ' + r.status + ' (signed in? padlocked film?)';
  const j = await r.json();
  FS.films[dgs] = (j.images || []).map(u => (String(u).match(/3:1:[0-9A-Z-]+/) || [String(u)])[0]);
  return FS.films[dgs].length;
};
FS.src = (dgs, i) => FS.B + FS.films[dgs][i - 1] + '/$dist';                    // full size, 1-based image no.
FS.thumb = (dgs, i, level = 9) => FS.B + FS.films[dgs][i - 1] + `/image_files/${level}/0_0.jpg`;
// Example: await FS.film('004431036'); await V.view(FS.src('004431036', 44), {w:3000});
//          await V.crops([40,41,42,43,44,45].map(i=>[i, FS.thumb('004431036', i)]), {cw:220, ch:300})
'familysearch ready';
