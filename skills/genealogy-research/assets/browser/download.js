// download.js — save files from a (signed-in) browser tab to the user's Downloads folder (desktop app).
// Then: device_request_folder_access(['~/Downloads']) → device_bash mv into a named folder →
// device_stage_files([...]) → the files appear under /mnt/user-data/uploads/<folder>/ in the container.
// Use for photos/scans the user is entitled to (e.g. their own MyHeritage photos), not for bulk scraping.
window.DL = window.DL || {log: []};
DL.sleep = ms => new Promise(r => setTimeout(r, ms));
DL.save = async (url, name) => {
  const r = await fetch(url, {credentials: 'include'});
  if (!r.ok) return name + ': HTTP ' + r.status;
  const b = await r.blob(), a = document.createElement('a');
  a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  return name + ': ' + b.size;
};
// Browsers silently drop rapid automatic downloads (24 of 134 lost at 350 ms): keep the gap >= 2500 ms.
// Start without await (DL.batch(items)); poll DL.log.length; then list the folder and retry the missing ones.
DL.batch = async (items, gap = 2500) => {
  for (const [u, n] of items) {
    try { DL.log.push(await DL.save(u, n)); } catch (e) { DL.log.push(n + ': ERR ' + e); }
    await DL.sleep(gap);
  }
  return DL.log.slice(-items.length);
};
'download ready';
