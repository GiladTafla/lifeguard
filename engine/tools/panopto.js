// LifeGuard, Panopto helper (runbook/browser.md, "Lecture recordings"). Run it with the browser's javascript
// tool in a tab on the university's Panopto site (any *.panopto.com / *.panopto.eu host), as:
//   const ARGS = {...};  followed by this file.
// ARGS.mode: "ping" {folder} | "list" {folders: [{course, folder}], since: "YYYY-MM-DD", skip: [ids]} | "text" {id, offset, size}
// It only reads what the signed in student can already see. It never signs in and never sends anything.
await (async () => {
  const A = (typeof ARGS !== 'undefined') ? ARGS : {};
  const sessions = async (folderID, page) => {
    const r = await fetch('/Panopto/Services/Data.svc/GetSessions', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({queryParameters: {sortColumn: 1, sortAscending: false, maxResults: 100, page, folderID, includeArchived: true}})});
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const j = await r.json();
    if (!j || !j.d) throw new Error('not signed in');
    return j.d;
  };
  if (A.mode === 'ping') {
    try { const d = await sessions(A.folder, 0); return {ok: true, total: d.TotalNumber}; }
    catch (e) { return {ok: false, error: String(e.message || e)}; }
  }
  if (A.mode === 'list') {
    const skip = new Set(A.skip || []);
    const since = Date.parse((A.since || '2000-01-01') + 'T00:00:00Z');
    const out = {pending: [], nocap: []};
    for (const c of (A.folders || [])) {
      let all = [];
      for (let p = 0; p < 5; p++) { const d = await sessions(c.folder, p); all = all.concat(d.Results); if (d.Results.length < 100) break; }
      for (const s of all) {
        const t = +String(s.StartTime).match(/\d+/)[0];
        if (t < since || skip.has(s.DeliveryID) || (s.Duration || 0) < 20 * 60) continue;
        const it = {id: s.DeliveryID, course: c.course, name: s.SessionName, local: new Date(t).toISOString().slice(0, 16),
                    minutes: Math.round((s.Duration || 0) / 60), url: location.origin + '/Panopto/Pages/Viewer.aspx?id=' + s.DeliveryID};
        (s.HasCaptions ? out.pending : out.nocap).push(it);
      }
    }
    for (const k in out) out[k].sort((a, b) => a.local < b.local ? -1 : 1);
    return out;
  }
  if (A.mode === 'text') {
    window.__lgT = window.__lgT || {};
    if (!window.__lgT[A.id]) {
      const r = await fetch('/Panopto/Pages/Transcription/GenerateSRT.ashx?id=' + encodeURIComponent(A.id) + '&language=0');
      if (!r.ok) return {error: 'HTTP ' + r.status};
      const raw = await r.text();
      const parts = []; let last = -999;
      for (const b of raw.split(/\r?\n\r?\n/)) {
        const ls = b.split(/\r?\n/), i = ls.findIndex(l => l.includes('-->'));
        if (i < 0) continue;
        const m = ls[i].match(/^(\d+):(\d+):(\d+)/); if (!m) continue;
        const sec = (+m[1]) * 3600 + (+m[2]) * 60 + (+m[3]);
        const txt = ls.slice(i + 1).join(' ').replace(/^\[Auto-generated[^\]]*\]\s*/, '').replace(/\s+/g, ' ').trim();
        if (txt.length < 2) continue;
        if (sec - last >= 300) { last = sec - sec % 60; parts.push('\n[' + Math.floor(sec / 60) + ':' + String(sec % 60).padStart(2, '0') + ']'); }
        parts.push(txt);
      }
      window.__lgT[A.id] = parts.join(' ').trim();
    }
    const T = window.__lgT[A.id], from = A.offset || 0;
    let to = Math.min(T.length, from + (A.size || 15000));
    if (to < T.length) { const sp = T.lastIndexOf(' ', to); if (sp > from) to = sp; }
    // some tools cut a long string, so the chunk comes back as an array of short pieces
    const chunk = T.slice(from, to), lines = []; let i = 0;
    while (i < chunk.length) { let j = Math.min(chunk.length, i + 800); if (j < chunk.length) { const sp = chunk.lastIndexOf(' ', j); if (sp > i) j = sp; } lines.push(chunk.slice(i, j)); i = j; }
    return {id: A.id, total: T.length, from, to, done: to >= T.length, lines};
  }
  return {error: 'unknown mode'};
})()
