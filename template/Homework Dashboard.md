---
cssclasses:
  - hw-dashboard
---

```dataviewjs
// The link to the settings page, and the onboarding banner until both stages of onboarding are done.
const SBC0 = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const ob = SBC0.onboarding ?? {};
if (!ob.form) {
  const b = dv.container.createDiv({cls: "lg-banner"});
  b.createEl("strong", {text: "ברוכים הבאים ל-LifeGuard"});
  b.createSpan({text: "מתחילים בדף ההגדרות, שלוש דקות: "});
  dv.span("[[הגדרות|פתיחת ההגדרות]]", {container: b});
} else if (!ob.ai) {
  const b = dv.container.createDiv({cls: "lg-banner"});
  b.createEl("strong", {text: "שלב אחרון"});
  b.createSpan({text: "פתחו את התיקייה באפליקציית ה-AI וכתבו: בוא נתחיל. ה-AI יקרא את הסילבוסים ויכין את הסנכרון האוטומטי."});
} else {
  const top = dv.container.createDiv({cls: "lg-top"});
  dv.span("[[הגדרות|הגדרות]]", {container: top});
}
```

# לו״ז

```dataviewjs
// הלוז: השיעורים מיומן מערכת השעות (.lifeguard/schedule.json, כותב אותו lg.py) ובלוקי הלימוד מקבצי התוכנית בתיקייה "תכנון". לא לערוך כאן נתונים
const SRC = ".lifeguard/schedule.json";
const PLAN_DIR = "תכנון";
const SRC_LABEL = {syllabus: "לפי הסילבוס", previous: "הערכה, לפי ההרצאה הקודמת"};
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const WD = ["", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳", "א׳"];
const KIND_CLS = {"שיעורי בית": "hw", "הכנה לבוחן": "exam", "חזרה": "review", "קריאה": "read", "השלמת הרצאה": "lecture", "רזרבה": "buffer", "משמרת": "shift"};
const RESULT_CLS = {"בוצע": "ok", "חלקית": "soon", "דילגתי": "urgent", "בוטל": "idle"};
const ENERGY = {"גבוהה": "ריכוז גבוה", "בינונית": "ריכוז בינוני", "נמוכה": "קליל"};
const root = dv.container;
// הדשבורד נפתח תמיד בתצוגת קריאה: בפעם הראשונה שהבלוק רץ בלשונית שנמצאת במצב עריכה, הלשונית עוברת לקריאה.
// מעבר ידני לעריכה אחר כך באותה לשונית נשאר כמו שהוא
// (הבלוק נבנה לפני שהוא מחובר ללשונית, אז מחכים שיתחבר ורק אז מזהים את הלשונית שלו)
const forceReading = (tries = 0) => {
  try {
    if (!root.isConnected) { if (tries < 30) setTimeout(() => forceReading(tries + 1), 100); return; }
    const leafEl = root.closest(".workspace-leaf");
    const leaf = app.workspace.getLeavesOfType("markdown").find(l => (leafEl && l.containerEl === leafEl) || l.view?.containerEl?.contains(root));
    if (!leaf || leaf._sbReadOnce) return;
    leaf._sbReadOnce = true;
    if (leaf.view.getMode?.() === "source") {
      const vs = leaf.getViewState();
      leaf.setViewState({...vs, state: {...vs.state, mode: "preview"}});
    }
  } catch (e) { console.error(e); }
};
forceReading();
let st = document.getElementById("sb-board-style");
if (!st) st = document.head.createEl("style", {attr: {id: "sb-board-style"}});
st.textContent = `
.hw-dashboard .sb-day-head { display:flex; align-items:center; gap:.5em; flex-wrap:wrap; margin:.2em 0 .6em; }
.hw-dashboard .sb-day-title { font-size:1.15em; font-weight:600; }
.hw-dashboard .sb-day-sub { color:var(--text-muted); font-size:.85em; }
.hw-dashboard .sb-nav { margin-inline-start:auto; display:flex; gap:.3em; }
.hw-dashboard .sb-banner { background:var(--hw-soon-bg); color:var(--hw-soon-fg); border-radius:10px; padding:.35em .8em; font-size:.85em; margin-bottom:.6em; }
.hw-dashboard .sb-class { display:flex; gap:.9em; padding:.7em .9em; margin-bottom:.5em; background:var(--background-secondary); border:1px solid var(--background-modifier-border); border-radius:var(--hw-radius); }
.hw-dashboard .sb-class.now { border-color:var(--hw-accent); box-shadow:0 0 0 1px var(--hw-accent) inset; }
.hw-dashboard .sb-class.past { opacity:.55; }
.hw-dashboard .sb-time { min-width:3.4em; text-align:center; font-variant-numeric:tabular-nums; line-height:1.35; }
.hw-dashboard .sb-time b { display:block; font-size:1.05em; }
.hw-dashboard .sb-time span { color:var(--text-muted); font-size:.8em; }
.hw-dashboard .sb-main { flex:1; min-width:0; }
.hw-dashboard .sb-line1 { display:flex; align-items:center; gap:.45em; flex-wrap:wrap; }
.hw-dashboard .sb-course { font-weight:600; }
.hw-dashboard .sb-label { color:var(--text-muted); font-size:.9em; }
.hw-dashboard .sb-topic { margin-top:.15em; font-size:1em; }
.hw-dashboard .sb-topic small { color:var(--text-faint); font-size:.75em; margin-inline-start:.4em; }
.hw-dashboard .sb-meta { color:var(--text-muted); font-size:.8em; margin-top:.15em; }
.hw-dashboard .sb-links { display:flex; gap:.35em; flex-wrap:wrap; margin-top:.45em; }
.hw-dashboard .sb-links .hw-btn.main { background:var(--hw-accent-bg); color:var(--hw-accent-fg); }
.hw-dashboard .sb-missing { color:var(--text-faint); font-size:.78em; align-self:center; }
.hw-dashboard .sb-block { background:var(--background-primary); border-inline-start:3px solid var(--hw-accent); }
.hw-dashboard .sb-block.k-exam { border-inline-start-color:var(--hw-urgent); }
.hw-dashboard .sb-block.k-review { border-inline-start-color:var(--hw-ok); }
.hw-dashboard .sb-block.k-read { border-inline-start-color:var(--hw-soon); }
.hw-dashboard .sb-block.k-lecture { border-inline-start-color:var(--text-muted); }
.hw-dashboard .sb-block.k-buffer { border-style:dashed; border-inline-start-color:var(--text-faint); }
.hw-dashboard .sb-block.k-shift { background:var(--background-modifier-border); border-inline-start-color:var(--text-faint); }
.hw-dashboard .sb-block.marked { opacity:.7; }
.hw-dashboard .sb-kind { font-size:.75em; padding:.05em .6em; border-radius:999px; background:var(--background-modifier-border); color:var(--text-muted); }
.hw-dashboard .sb-goal { margin-top:.15em; }
.hw-dashboard details.sb-plan { margin-top:.45em; font-size:.9em; }
.hw-dashboard details.sb-plan > summary { cursor:pointer; color:var(--text-muted); }
.hw-dashboard .sb-plan-h { margin:.55em 0 .2em; font-size:.85em; color:var(--text-muted); font-weight:600; }
.hw-dashboard .sb-plan ol { margin:.2em 0; padding-inline-start:1.4em; }
.hw-dashboard .sb-plan li { margin:.15em 0; }
.hw-dashboard .sb-track { display:flex; gap:.35em; flex-wrap:wrap; align-items:center; margin-top:.5em; }
.hw-dashboard .sb-result { color:var(--text-muted); font-size:.85em; }
.hw-dashboard .sb-form { display:flex; flex-direction:column; gap:.35em; margin-top:.5em; }
.hw-dashboard .sb-form label { font-size:.85em; color:var(--text-muted); display:flex; gap:.5em; align-items:center; }
.hw-dashboard .sb-form input[type=number] { width:5.5em; }
.hw-dashboard .sb-form textarea { width:100%; min-height:3.6em; resize:vertical; font-size:.9em; }
.hw-dashboard .sb-form .sb-r-btns { display:flex; gap:.5em; }
.hw-dashboard .sb-week { display:flex; gap:.4em; flex-wrap:wrap; align-items:center; margin:0 0 .8em; font-size:.85em; }
.hw-dashboard .sb-week .sb-chip { padding:.15em .65em; border-radius:999px; background:var(--background-secondary); border:1px solid var(--background-modifier-border); font-variant-numeric:tabular-nums; }
.hw-dashboard .sb-week .sb-week-total { font-weight:600; }
.hw-dashboard .sb-alert { display:flex; align-items:flex-start; gap:.6em; padding:.5em .2em; border-bottom:1px solid var(--background-modifier-border); }
.hw-dashboard .sb-alert:last-child { border-bottom:none; }
.hw-dashboard .sb-alert input { margin-top:.3em; flex:none; cursor:pointer; }
.hw-dashboard .sb-alert .sb-a-body { flex:1; min-width:0; }
.hw-dashboard .sb-alert .sb-a-meta { color:var(--text-muted); font-size:.78em; margin-top:.1em; display:flex; gap:.5em; flex-wrap:wrap; align-items:center; }
.hw-dashboard .sb-alert.done .sb-a-text { text-decoration:line-through; color:var(--text-faint); }
.hw-dashboard .sb-alerts { background:var(--background-secondary); border:1px solid var(--background-modifier-border); border-radius:var(--hw-radius); padding:.2em .8em; }
.hw-dashboard .sb-r { margin-top:.35em; font-size:.85em; border-inline-start:2px solid var(--background-modifier-border); padding-inline-start:.6em; }
.hw-dashboard .sb-r-mine { color:var(--text-normal); white-space:pre-wrap; }
.hw-dashboard .sb-r-bot { color:var(--text-accent); margin-top:.15em; }
.hw-dashboard .sb-r-wait { color:var(--text-faint); margin-top:.15em; }
.hw-dashboard .sb-r-form { margin-top:.4em; display:flex; flex-direction:column; gap:.3em; }
.hw-dashboard .sb-r-form textarea { width:100%; min-height:4.2em; resize:vertical; font-size:.9em; }
.hw-dashboard .sb-r-btns { display:flex; gap:.5em; align-items:center; }
.hw-dashboard .sb-ticks { display:flex; flex-wrap:wrap; gap:.35em .8em; align-items:center; margin-top:.3em; }
.hw-dashboard .sb-tick { display:inline-flex; align-items:center; gap:.3em; min-height:32px; padding:0 .45em; border:1px solid var(--background-modifier-border); border-radius:6px; cursor:pointer; font-size:.9em; }
.hw-dashboard .sb-tick input { margin:0; width:1.1em; height:1.1em; }
.hw-dashboard .sb-tick.on { border-color:var(--hw-ok); color:var(--text-muted); }
.hw-dashboard .sb-r-hint { color:var(--text-faint); font-size:.78em; }
.hw-dashboard details.sb-history { margin-top:.6em; font-size:.82em; color:var(--text-muted); }
.hw-dashboard details.sb-history summary { cursor:pointer; }
.hw-dashboard details.sb-history li { margin:.2em 0; }
`;
const openFile = async path => {
  const f = app.vault.getAbstractFileByPath(path);
  if (!f) { new Notice("הקובץ לא נמצא בתיקייה: " + path); return; }
  if (/^(docx?|xlsx?|pptx?)$/i.test(f.extension)) { app.openWithDefaultApp(f.path); return; }
  await app.workspace.getLeaf("tab").openFile(f);
};
// שעה ותאריך מהתוכנית: "16:00" או מספר דקות (אם ה YAML קרא את השעה כמספר), ותאריך כטקסט או כתאריך של Dataview
const hhmm = v => {
  if (v == null || v === "") return "";
  if (typeof v === "number") return String(Math.floor(v / 60)).padStart(2, "0") + ":" + String(v % 60).padStart(2, "0");
  const m = String(v).match(/(\d{1,2}):(\d{2})/);
  return m ? m[1].padStart(2, "0") + ":" + m[2] : String(v);
};
const isoDate = v => !v ? "" : typeof v.toFormat === "function" ? v.toFormat("yyyy-MM-dd") : String(v).slice(0, 10);
const toMin = s => { const m = String(s).match(/(\d{1,2}):(\d{2})/); return m ? Number(m[1]) * 60 + Number(m[2]) : 0; };
const fmtH = m => { const h = Math.round(m / 6) / 10; return (Number.isInteger(h) ? String(h) : h.toFixed(1)); };

let data = null;
try { data = JSON.parse(await app.vault.adapter.read(SRC)); } catch (e) {}
// סעיפים שסומנו כגמורים: תיבות הסימון כאן והצ'אט שבודק את העבודה כותבים ל .lifeguard/ticks.json
// (המפתח: שם הפתק בלי .md, הערך: רשימת סעיפים). ההחלפה הבאה של הלו״ז קוראת אותו
const TICKS = ".lifeguard/ticks.json";
let ticks = {};
try { ticks = JSON.parse(await app.vault.adapter.read(TICKS)) ?? {}; } catch (e) {}
const offNow = (window.__sbTicksOff = window.__sbTicksOff ?? new Set());
const noteKey = path => String(path).split("/").pop().replace(/\.md$/, "");
const now = dv.date("now"), todayIso = dv.date("today").toFormat("yyyy-MM-dd"), hm = now.toFormat("HH:mm");
const weekAgoIso = dv.date("today").minus({days: 7}).toFormat("yyyy-MM-dd");

// בלוקי הלימוד: כל קובץ בתיקייה "תכנון" עם רשימת blocks בראש הקובץ
const planPages = dv.pages(`"${PLAN_DIR}"`).where(p => p.blocks).array();
const blocks = [];
for (const p of planPages) {
  for (const b of Array.from(p.blocks ?? [])) {
    if (!b || !b.id || !b.date || !b.start) continue;
    const start = hhmm(b.start), end = hhmm(b.end) || start;
    blocks.push({...b, date: isoDate(b.date), start, end, len: Math.max(0, toMin(end) - toMin(start)), file: p.file.path,
      steps: Array.from(b.steps ?? []), prep: Array.from(b.prep ?? [])});
  }
}
// הימים: ימי השיעורים מהיום והלאה, ימים עם בלוקים מהיום והלאה, וימים מהשבוע האחרון עם בלוקים, כדי שאפשר יהיה לסמן בלוק שעבר
const dayMap = {};
const dayOf = date => dayMap[date] ??= {date, weekday: WD[dv.date(date).weekday], classes: [], notes: [], blocks: []};
for (const d of Object.values(data?.days ?? {})) if (d.date >= todayIso) Object.assign(dayOf(d.date), {classes: d.classes ?? [], notes: d.notes ?? []});
for (const b of blocks) {
  if (b.date < weekAgoIso) continue;
  const d = dayOf(b.date);
  if (b.date < todayIso && !d.classes.length) { const old = data?.days?.[b.date]; if (old) d.classes = old.classes ?? []; }
  d.blocks.push(b);
}
const entriesOf = d => d.classes.map(c => ({t: "class", start: c.start, end: c.end, c}))
  .concat(d.blocks.map(b => ({t: "block", start: b.start, end: b.end, b})))
  .sort((a, b) => a.start.localeCompare(b.start));
const shown = Object.values(dayMap)
  .filter(d => d.date == todayIso || d.classes.length || d.notes.length || d.blocks.length)
  .sort((a, b) => a.date.localeCompare(b.date));
// ברירת המחדל: היום, אם נשאר בו שיעור או בלוק שלא נגמר; אחרת היום הבא שיש בו שיעורים או בלוקים
let pick = shown.findIndex(d => d.date == todayIso && entriesOf(d).some(e => e.end > hm));
let why = "";
if (pick < 0) {
  pick = shown.findIndex(d => d.date > todayIso && (d.classes.length || d.blocks.length));
  const t = shown.find(d => d.date == todayIso);
  why = t && entriesOf(t).length ? "מה שתוכנן להיום נגמר" : "אין היום שיעורים או בלוקים";
  if (pick < 0) pick = Math.max(0, shown.findIndex(d => d.date >= todayIso));
}
const firstPick = pick;

// שמירת תוצאה של בלוק: בקובץ התוכנית משתנות רק השורות של אותו בלוק (status, actual, done_note), כל השאר נשאר כמו שהוא
const setBlockFields = (text, id, changes) => {
  const lines = text.split("\n");
  if (lines[0].trim() !== "---") return null;
  const end = lines.findIndex((l, n) => n > 0 && l.trim() === "---");
  if (end < 0) return null;
  const start = lines.findIndex((l, n) => n > 0 && n < end && /^blocks:\s*$/.test(l));
  if (start < 0) return null;
  let first = start + 1;
  while (first < end && !/^\s*-\s/.test(lines[first])) first++;
  if (first >= end) return null;
  const ind = lines[first].match(/^(\s*)-/)[1], fieldInd = ind + "  ";
  const isItem = n => lines[n].startsWith(ind + "- ");
  const inList = n => n < end && (lines[n].trim() === "" || isItem(n) || lines[n].startsWith(fieldInd));
  const field = (a, b, key) => {
    for (let n = a; n < b; n++) {
      const l = lines[n];
      let m = null;
      if (n === a) m = l.slice(ind.length).match(/^-\s+([A-Za-z_]+):\s*(.*)$/);
      else if (l.startsWith(fieldInd) && !/^\s/.test(l.slice(fieldInd.length))) m = l.slice(fieldInd.length).match(/^([A-Za-z_]+):\s*(.*)$/);
      if (m && m[1] === key) return {n, v: m[2].trim().replace(/^(["'])(.*)\1$/, "$2")};
    }
    return null;
  };
  let i = first;
  while (inList(i)) {
    if (!isItem(i)) { i++; continue; }
    let j = i + 1;
    while (inList(j) && !isItem(j)) j++;
    const f = field(i, j, "id");
    if (f && f.v === String(id)) {
      for (const [key, value] of changes) {
        const g = field(i, j, key);
        if (g) lines[g.n] = (g.n === i ? ind + "- " : fieldInd) + key + ": " + value;
        else {
          let k = j;
          while (k > i + 1 && lines[k - 1].trim() === "") k--;
          lines.splice(k, 0, fieldInd + key + ": " + value);
          j++;
        }
      }
      return lines.join("\n");
    }
    i = j;
  }
  return null;
};
const saveBlock = async (b, changes) => {
  let ok = false;
  try {
    const f = app.vault.getAbstractFileByPath(b.file);
    const edit = text => { const t = setBlockFields(text, b.id, changes); ok = t != null; return t ?? text; };
    if (f && typeof app.vault.process === "function") await app.vault.process(f, edit);
    else if (f) { const t = edit(await app.vault.read(f)); if (ok) await app.vault.modify(f, t); }
  } catch (e) { ok = false; console.error(e); }
  if (!ok && typeof Notice === "function") new Notice("התוצאה לא נשמרה בקובץ התוכנית. אפשר לספר ל LifeGuard מה עשית בבלוק.");
  return ok;
};

// סיכום השבוע: כמה שעות תוכננו וכמה בוצעו, לכל קורס, בשבוע של היום שמוצג
const unitsOf = b => Array.isArray(b.units) ? b.units.map(String) : b.units?.values ? Array.from(b.units).map(String) : [];
const isFinished = (b, u) => {
  const k = noteKey(b.target);
  if ((ticks[k] ?? []).map(String).includes(u)) return "tick";
  if (offNow.has(k + "|" + u)) return "";
  const pg = b.target ? dv.page(String(b.target)) : null;
  return pg && Array.from(pg.done ?? []).map(String).includes(u) ? "ink" : "";
};
const unitShare = b => { const us = unitsOf(b); return us.length ? us.filter(u => isFinished(b, u)).length / us.length : null; };
const doneMin = b => {
  const sh = unitShare(b);
  if (sh != null && !RESULT_CLS[b.status]) return Math.round(b.len * sh);
  return b.status == "בוצע" ? Number(b.actual) || b.len : b.status == "חלקית" ? Number(b.actual) || Math.round(b.len / 2) : 0;
};
// סימון סעיף: קוראים את הקובץ מחדש רגע לפני הכתיבה, ומשנים רק את הסעיף הזה
const setTick = async (b, u, on) => {
  const k = noteKey(b.target);
  try {
    let d = {};
    try { d = JSON.parse(await app.vault.adapter.read(TICKS)) ?? {}; } catch (e) {}
    const cur = (d[k] ?? []).map(String).filter(x => x !== u);
    if (on) cur.push(u);
    if (cur.length) d[k] = cur; else delete d[k];
    await app.vault.adapter.write(TICKS, JSON.stringify(d, null, 1));
    ticks = d;
    if (on) offNow.delete(k + "|" + u); else offNow.add(k + "|" + u);
    return true;
  } catch (e) { console.error(e); new Notice("הסימון לא נשמר. אפשר לנסות שוב."); return false; }
};
const counts = b => !["רזרבה", "משמרת"].includes(b.kind) && b.status != "בוטל";
function weekStrip(day) {
  const page = planPages.find(p => Array.from(p.blocks ?? []).some(b => isoDate(b?.date) == day.date))
    ?? planPages.find(p => isoDate(p.from) <= day.date && day.date <= isoDate(p.to));
  if (!page) return;
  const wb = blocks.filter(b => b.file == page.file.path && counts(b));
  if (!wb.length) return;
  const by = {};
  for (const b of wb) { const k = SHORT[b.course] ?? b.course ?? "כללי"; (by[k] ??= {plan: 0, done: 0}); by[k].plan += b.len; by[k].done += doneMin(b); }
  const plan = wb.reduce((s, b) => s + b.len, 0), done = wb.reduce((s, b) => s + doneMin(b), 0);
  const w = root.createDiv({cls: "sb-week"});
  w.createSpan({cls: "sb-week-total", text: `${page.title ?? "השבוע"}: בוצעו ${fmtH(done)} מתוך ${fmtH(plan)} שעות`});
  for (const [k, v] of Object.entries(by)) w.createSpan({cls: "sb-chip", text: `${k} ${fmtH(v.done)}/${fmtH(v.plan)}`});
  const ob = w.createEl("button", {cls: "hw-btn", text: "התוכנית השבועית"});
  ob.onclick = e => { e.preventDefault(); openFile(page.file.path); };
}

function classCard(c, isToday, flags) {
  const state = !isToday ? "" : c.end <= hm ? "past" : c.start <= hm ? "now" : "";
  const card = root.createDiv({cls: "sb-class " + state});
  const tm = card.createDiv({cls: "sb-time"});
  tm.createEl("b", {text: c.start});
  tm.createSpan({text: c.end});
  const m = card.createDiv({cls: "sb-main"});
  const l1 = m.createDiv({cls: "sb-line1"});
  l1.createSpan({cls: "sb-course", text: c.short});
  l1.createSpan({cls: "sb-label", text: c.label});
  if (state == "now") l1.createSpan({cls: "pill urgent", text: "עכשיו"});
  else if (isToday && !state && !flags.next) { l1.createSpan({cls: "pill ok", text: "הבא"}); flags.next = true; }
  if (state == "now") flags.next = true;
  const tp = m.createDiv({cls: "sb-topic"});
  tp.createSpan({text: c.topic || "הנושא יתעדכן כשהמצגת תגיע"});
  if (c.topic && SRC_LABEL[c.topic_src]) tp.createEl("small", {text: "(" + SRC_LABEL[c.topic_src] + ")"});
  const meta = [c.room, c.lecturer].filter(Boolean).join(" · ");
  if (meta) m.createDiv({cls: "sb-meta", text: meta});
  const ln = m.createDiv({cls: "sb-links"});
  for (const l of c.links ?? []) {
    const b = ln.createEl("button", {cls: "hw-btn" + (l.cls == "slides" || l.cls == "summary" ? " main" : ""), text: l.label});
    b.setAttribute("aria-label", `${l.label}, ${c.short} ${c.label}`);
    b.onclick = e => { e.preventDefault(); openFile(l.path); };
  }
  if (c.missing) ln.createSpan({cls: "sb-missing", text: c.missing});
}

function blockCard(b, isToday, flags) {
  const past = b.date < todayIso || (isToday && b.end <= hm);
  const state = past ? "past" : isToday && b.start <= hm ? "now" : "";
  const kc = KIND_CLS[b.kind] ?? "hw";
  const marked = RESULT_CLS[b.status] != null;
  const card = root.createDiv({cls: `sb-class sb-block k-${kc}` + (marked ? " marked" : state == "now" ? " now" : "")});
  const tm = card.createDiv({cls: "sb-time"});
  tm.createEl("b", {text: b.start});
  tm.createSpan({text: b.end});
  const m = card.createDiv({cls: "sb-main"});
  const l1 = m.createDiv({cls: "sb-line1"});
  l1.createSpan({cls: "sb-kind", text: b.kind ?? "בלוק"});
  if (b.course) l1.createSpan({cls: "sb-course", text: SHORT[b.course] ?? b.course});
  l1.createSpan({cls: "sb-label", text: b.title ?? ""});
  if (marked) l1.createSpan({cls: "pill " + RESULT_CLS[b.status], text: b.status});
  else if (state == "now") { l1.createSpan({cls: "pill urgent", text: "עכשיו"}); flags.next = true; }
  else if (isToday && !state && !flags.next) { l1.createSpan({cls: "pill ok", text: "הבא"}); flags.next = true; }
  if (b.goal) m.createDiv({cls: "sb-goal", text: b.goal});
  const meta = [b.len ? b.len + " דק׳" : "", ENERGY[b.energy] ?? ""].filter(Boolean).join(" · ");
  if (meta) m.createDiv({cls: "sb-meta", text: meta});
  if (b.kind == "משמרת") return;
  const hasPlan = b.prep.length || b.steps.length || b.check || (b.target && !String(b.target).startsWith("quiz:"));
  if (hasPlan) {
    const det = m.createEl("details", {cls: "sb-plan"});
    if (!marked && (state == "now" || (isToday && !past && flags.openNext !== false))) { det.open = true; flags.openNext = false; }
    det.createEl("summary", {text: "התוכנית לבלוק"});
    if (b.prep.length) {
      det.createDiv({cls: "sb-plan-h", text: "לפני שמתחילים"});
      const pl = det.createDiv({cls: "sb-links"});
      for (const p of b.prep) {
        if (!p) continue;
        const label = typeof p == "string" ? p : p.label ?? p.path ?? p.url;
        const btn = pl.createEl("button", {cls: "hw-btn", text: label});
        if (p.path) btn.onclick = e => { e.preventDefault(); openFile(String(p.path)); };
        else if (p.url) btn.onclick = e => { e.preventDefault(); window.open(String(p.url)); };
        else btn.disabled = true;
      }
    }
    if (b.steps.length) {
      det.createDiv({cls: "sb-plan-h", text: "מהלך הבלוק"});
      const ol = det.createEl("ol");
      for (const s of b.steps) ol.createEl("li", {text: String(s)});
    }
    if (b.check) {
      det.createDiv({cls: "sb-plan-h", text: "בדיקה בסוף הבלוק"});
      det.createDiv({text: String(b.check)});
    }
    if (b.target && !String(b.target).startsWith("quiz:")) {
      const tl = det.createDiv({cls: "sb-links"});
      const tb = tl.createEl("button", {cls: "hw-btn main", text: "פתיחת המטלה"});
      tb.onclick = e => { e.preventDefault(); openFile(String(b.target)); };
    }
  }
  // מעקב: בבלוק של שיעורי בית תיבת סימון לכל סעיף. סימון נשמר מיד, והלו״ז מתעדכן בהחלפה הבאה.
  // סעיף שזוהה בכתב היד מסומן לבד. בלוק בלי סעיפים: סימון אחד, בלי טופס
  const tr = m.createDiv({cls: "sb-track"});
  const us = unitsOf(b);
  if (us.length && b.target && !RESULT_CLS[b.status]) {
    const row = tr.createDiv({cls: "sb-ticks"});
    for (const u of us) {
      const how = isFinished(b, u);
      const lab = row.createEl("label", {cls: "sb-tick" + (how ? " on" : "")});
      const cb = lab.createEl("input", {attr: {type: "checkbox"}});
      cb.checked = !!how;
      cb.disabled = how == "ink";
      lab.createSpan({text: u});
      lab.setAttribute("aria-label", how == "ink" ? `${u}: זוהה בכתב היד` : `${u}: סעיף גמור`);
      if (how == "ink") lab.setAttribute("title", "זוהה בכתב היד");
      cb.onchange = async () => { cb.disabled = true; if (await setTick(b, u, cb.checked)) render(); else { cb.checked = !cb.checked; cb.disabled = false; } };
    }
    if (us.every(u => isFinished(b, u))) row.createSpan({cls: "pill ok", text: "בוצע"});
  } else if (marked) {
    tr.createSpan({cls: "sb-result", text: [b.status, b.done_note ? String(b.done_note) : ""].filter(Boolean).join(", ")});
    const ch = tr.createEl("button", {cls: "hw-link", text: "ביטול הסימון"});
    ch.onclick = async e => { e.preventDefault(); if (await saveBlock(b, [["status", "מתוכנן"]])) { b.status = "מתוכנן"; render(); } };
  } else if (past || state == "now") {
    for (const [s, label] of [["בוצע", "✓ בוצע"], ["דילגתי", "דילגתי"]]) {
      const btn = tr.createEl("button", {cls: "hw-btn" + (s == "בוצע" ? " mod-cta" : ""), text: label});
      btn.setAttribute("aria-label", `${s}: ${b.title ?? ""}`);
      btn.onclick = async e => { e.preventDefault(); btn.disabled = true; if (await saveBlock(b, [["status", s]])) { b.status = s; render(); } else btn.disabled = false; };
    }
  }
}

function render() {
  root.empty();
  if (!shown.length) { dv.el("p", "הלוז עוד לא נבנה. הוא יופיע אחרי הסנכרון הבא.", {cls: "hw-sub"}); return; }
  const day = shown[pick];
  const d = dv.date(day.date);
  const diff = Math.round(d.diff(dv.date("today"), "days").days);
  const head = root.createDiv({cls: "sb-day-head"});
  head.createSpan({cls: "sb-day-title", text: (diff === 0 ? "היום, " : diff === 1 ? "מחר, " : diff === -1 ? "אתמול, " : "") + `יום ${day.weekday} ${d.toFormat("dd.MM")}`});
  if (why && pick === firstPick && day.date != todayIso) head.createSpan({cls: "sb-day-sub", text: why});
  const nav = head.createDiv({cls: "sb-nav"});
  const navBtn = (txt, to, label) => {
    const b = nav.createEl("button", {cls: "hw-btn", text: txt, attr: {"aria-label": label}});
    b.disabled = to < 0 || to >= shown.length;
    b.onclick = () => { pick = to; render(); };
  };
  navBtn("→ הקודם", pick - 1, "היום הקודם");
  navBtn("הבא ←", pick + 1, "היום הבא");
  weekStrip(day);
  for (const n of day.notes) root.createDiv({cls: "sb-banner", text: n});
  const entries = entriesOf(day);
  if (!entries.length) root.createEl("p", {cls: "hw-sub", text: "אין שיעורים או בלוקים ביום הזה."});
  const isToday = day.date == todayIso;
  const flags = {next: false};
  for (const e of entries) e.t == "class" ? classCard(e.c, isToday, flags) : blockCard(e.b, isToday, flags);
  if (data?.built) dv.el("p", `השיעורים נבנו בסנכרון של ${dv.date(data.built).toFormat("dd.MM HH:mm")}. בלוקי הלימוד מגיעים מהתוכנית השבועית בתיקייה "תכנון", וסימון של בלוק או של סעיף נשמר מיד.`, {cls: "hw-note"});
}
render();
```

## דורש טיפול

```dataviewjs
// מה שמחכה לטיפול: נכתב ע"י lg.py בכל סנכרון (.lifeguard/alerts.json). סימון "טופל" נשמר ב .lifeguard/alerts_done.json
const A = ".lifeguard/alerts.json", D = ".lifeguard/alerts_done.json";
// תשובה חופשית להתראה: נשמרת ב .lifeguard/alert_replies.json, הסנכרון עונה ב .lifeguard/alert_responses.json
const R = ".lifeguard/alert_replies.json", RS = ".lifeguard/alert_responses.json", RMAX = 1000;
const drafts = (window.__sbReplyDrafts = window.__sbReplyDrafts ?? {});
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const KIND = {
  overdue: ["באיחור", "late", 0], due2: ["הגשה קרובה", "urgent", 1], ask: ["שאלה אליך", "urgent", 2], duechange: ["מועד השתנה", "soon", 3],
  quiz: ["בוחן", "soon", 4], quizdate: ["בוחן", "soon", 4], gradeask: ["ציון לבדוק", "soon", 5], course: ["שינוי בקורס", "soon", 5],
  event: ["אירוע", "soon", 6], needpdf: ["להוריד קובץ", "ok", 7], needfull: ["להוריד קובץ", "ok", 7], nodue: ["חסר מועד", "ok", 8],
  mailhw: ["מטלה חדשה", "ok", 8], inbox: ["קובץ לא מתויק", "ok", 9], vid: ["סרטון", "ok", 10], nosum: ["הרצאה לא קריאה", "ok", 9],
  dupsum: ["כפילות", "ok", 11], graph: ["הגדרה", "ok", 11], mail: ["תקלה", "late", 2], hubfail: ["תקלה", "late", 2],
};
const readJ = async p => { try { return JSON.parse(await app.vault.adapter.read(p)); } catch (e) { return null; } };
const nowIso = () => dv.date("now").toFormat("yyyy-MM-dd'T'HH:mm");
const ddmm = s => s ? `${s.slice(8, 10)}.${s.slice(5, 7)}` : "";
const root = dv.container;
const openFile = async path => {
  const f = app.vault.getAbstractFileByPath(path);
  if (!f) { new Notice("הקובץ לא נמצא בתיקייה: " + path); return; }
  await app.workspace.getLeaf("tab").openFile(f);
};
// שמירה: קוראים את הקובץ מחדש רגע לפני הכתיבה, כדי לא לדרוס סימון שנעשה במכשיר אחר
const setDone = async (id, on) => {
  try {
    const d = (await readJ(D)) ?? {};
    d.done = d.done ?? {};
    if (on) d.done[id] = nowIso(); else delete d.done[id];
    await app.vault.adapter.write(D, JSON.stringify(d, null, 1));
    return true;
  } catch (e) { console.error(e); new Notice("הסימון לא נשמר. אפשר להגיד ל LifeGuard בצ'אט שזה טופל."); return false; }
};
const hhmm = s => s ? `${ddmm(s)} ${s.slice(11, 16)}` : "";
// שמירת תשובה: קוראים מחדש לפני הכתיבה. טקסט ריק מוחק את התשובה
const setReply = async (id, text) => {
  try {
    const d = (await readJ(R)) ?? {};
    d.replies = d.replies ?? {};
    const t = (text ?? "").trim().slice(0, RMAX);
    if (t) d.replies[id] = {text: t, at: nowIso()}; else delete d.replies[id];
    await app.vault.adapter.write(R, JSON.stringify(d, null, 1));
    return true;
  } catch (e) { console.error(e); new Notice("התשובה לא נשמרה. אפשר לכתוב אותה ל LifeGuard בצ'אט."); return false; }
};
async function render() {
  const data = await readJ(A), dn = (await readJ(D))?.done ?? {};
  const reps = (await readJ(R))?.replies ?? {}, resp = (await readJ(RS))?.responses ?? {};
  const all = data?.alerts ?? [];
  const open = all.filter(a => a.state == "open" && !dn[a.id])
    .sort((a, b) => (KIND[a.kind]?.[2] ?? 12) - (KIND[b.kind]?.[2] ?? 12) || b.created.localeCompare(a.created));
  root.empty();
  if (!data) { dv.el("p", "הלוח עוד לא נבנה. הוא יופיע אחרי הסנכרון הבא.", {cls: "hw-sub"}); return; }
  if (!open.length) dv.el("p", "אין כרגע משהו שמחכה לך.", {cls: "hw-sub"});
  else {
    const box = root.createDiv({cls: "sb-alerts"});
    for (const a of open) {
      const row = box.createDiv({cls: "sb-alert"});
      const cb = row.createEl("input", {attr: {type: "checkbox", "aria-label": "סימון שטופל: " + a.text}});
      cb.className = "task-list-item-checkbox";
      const body = row.createDiv({cls: "sb-a-body"});
      body.createDiv({cls: "sb-a-text", text: a.text});
      const meta = body.createDiv({cls: "sb-a-meta"});
      const k = KIND[a.kind] ?? ["תזכורת", "ok"];
      meta.createSpan({cls: "pill " + k[1], text: k[0]});
      if (a.course) meta.createSpan({text: SHORT[a.course] ?? a.course});
      meta.createSpan({text: "מ " + ddmm(a.created)});
      if (a.link) {
        const b = meta.createEl("button", {cls: "hw-link", text: "פתח"});
        b.setAttribute("aria-label", "פתיחת הקובץ של: " + a.text);
        b.onclick = e => { e.preventDefault(); openFile(a.link); };
      }
      // תשובה חופשית: מה שכתבת, ומתחת התגובה של הסנכרון (או שהיא עוד ממתינה)
      const rep = reps[a.id], rs = resp[a.id];
      if (rep?.text) {
        const rb = body.createDiv({cls: "sb-r"});
        rb.createDiv({cls: "sb-r-mine", text: `התשובה שלך (${hhmm(rep.at)}): ${rep.text}`});
        if (rs && rs.reply_at == rep.at) rb.createDiv({cls: "sb-r-bot", text: `LifeGuard (${hhmm(rs.at)}): ${rs.text}`});
        else rb.createDiv({cls: "sb-r-wait", text: "ממתין לסנכרון הבא"});
      }
      const form = body.createDiv({cls: "sb-r-form"});
      form.style.display = drafts[a.id] != null ? "" : "none";
      const ta = form.createEl("textarea", {attr: {maxlength: String(RMAX), dir: "auto", rows: "3", "aria-label": "תשובה להתראה: " + a.text,
        placeholder: "מה לעשות עם זה? למשל: המועד החדש 29.11 23:00, או: כבר טיפלתי"}});
      ta.value = drafts[a.id] ?? rep?.text ?? "";
      ta.oninput = () => { drafts[a.id] = ta.value; };
      const btns = form.createDiv({cls: "sb-r-btns"});
      const send = btns.createEl("button", {cls: "hw-link", text: "שמור תשובה"});
      const cancel = btns.createEl("button", {cls: "hw-link", text: "ביטול"});
      btns.createSpan({cls: "sb-r-hint", text: "הסנכרון הבא יקרא ויענה כאן. ריק ושמירה מוחק."});
      send.onclick = async e => {
        e.preventDefault(); send.disabled = true;
        if (await setReply(a.id, ta.value)) { delete drafts[a.id]; render(); } else send.disabled = false;
      };
      cancel.onclick = e => { e.preventDefault(); delete drafts[a.id]; form.style.display = "none"; ta.value = rep?.text ?? ""; };
      const rbtn = meta.createEl("button", {cls: "hw-link", text: rep?.text ? "ערוך תשובה" : "השב"});
      rbtn.setAttribute("aria-label", "כתיבת תשובה להתראה: " + a.text);
      rbtn.onclick = e => { e.preventDefault(); form.style.display = form.style.display == "none" ? "" : "none"; if (form.style.display == "") { drafts[a.id] = ta.value; ta.focus(); } else delete drafts[a.id]; };
      cb.onchange = async () => {
        cb.disabled = true;
        if (await setDone(a.id, cb.checked)) { row.addClass("done"); setTimeout(render, 900); }
        else { cb.checked = false; cb.disabled = false; }
      };
    }
  }
  // היסטוריה: מה שסומן או נסגר לבד בשבוע האחרון, עם אפשרות להחזיר
  const weekAgo = dv.date("now").minus({days: 7}).toFormat("yyyy-MM-dd'T'HH:mm");
  const hist = all.filter(a => (dn[a.id] && dn[a.id] >= weekAgo) || (a.state == "auto" && !dn[a.id]))
    .sort((a, b) => (dn[b.id] ?? b.resolved ?? "").localeCompare(dn[a.id] ?? a.resolved ?? ""));
  if (hist.length) {
    const det = root.createEl("details", {cls: "sb-history"});
    det.createEl("summary", {text: `טופלו בשבוע האחרון (${hist.length})`});
    const ul = det.createEl("ul");
    for (const a of hist) {
      const li = ul.createEl("li");
      li.createSpan({text: a.text + " · "});
      if (dn[a.id]) {
        li.createSpan({text: "סימנת ב " + ddmm(dn[a.id]) + " "});
        const u = li.createEl("button", {cls: "hw-link", text: "החזר"});
        u.setAttribute("aria-label", "החזרה לרשימה: " + a.text);
        u.onclick = async e => { e.preventDefault(); u.disabled = true; if (await setDone(a.id, false)) render(); else u.disabled = false; };
      } else li.createSpan({text: "נסגר לבד: " + (a.why ?? "")});
      if (resp[a.id]?.text) li.createSpan({cls: "sb-r-bot", text: " · LifeGuard: " + resp[a.id].text});
    }
  }
  dv.el("p", "כל התראה שדורשת ממך משהו נשארת כאן עד שמסמנים שטופלה, או עד שהסנכרון רואה שהיא טופלה (הקובץ הגיע, המטלה הוגשה, השאלה נענתה). \"השב\" שולח לסנכרון הבא תשובה חופשית על ההתראה הזאת בלבד.", {cls: "hw-note"});
}
await render();
```

# שיעורי בית

```dataviewjs
// שורת סיכום: מה הכי קרוב, כמה יש בשבוע הקרוב, ומה באיחור. אותם כללים של הטבלאות "פתוח" ו"בחנים" שלמטה
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const DAY = ["", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳", "א׳"];
const now = dv.date("now"), today = dv.date("today");
const asDate = v => { if (!v) return null; const d = dv.date(v); return d && d.isValid !== false ? d : null; };
const dayDiff = d => Math.floor(d.startOf("day").diff(today, "days").days);
// שמות אחידים, כמו בטבלאות שלמטה
const nameOf = p => {
  let t = p.title ? String(p.title) : p.hw != null ? "תרגיל " + p.hw : p.file.name;
  for (const s of [...new Set(Object.values(SHORT).concat(Object.keys(SHORT), ["אינפי"]))]) if (t.startsWith(s + ", ")) { t = t.slice(s.length + 2); break; }
  return t.split(": ")[0];
};
const label = item => {
  const s = String(item ?? "").trim();
  let m;
  if ((m = s.match(/^Quiz\s*-\s*lecture\s*(\d+)$/i))) return "בוחן הרצאה " + m[1];
  if ((m = s.match(/^בוחן (\d+)\s*\(שבוע \d+\)$/))) return "בוחן כיתה " + m[1];
  if (/^Midterm$/i.test(s)) return "מבחן אמצע";
  if ((m = s.match(/^Final Exam\s*(.*)$/i))) return ("מבחן סופי " + m[1]).trim();
  return s;
};

const hw = dv.pages('#homework and -"Templates"')
  .where(p => p.status != "הוגש" && p.due && p.hidden !== true)
  .array()
  .map(p => {
    const due = asDate(p.due);
    const prog = p.status == "מוכן להגשה" ? 100 : (p.progress ?? 0);
    const course = SHORT[p.course] ?? p.course;
    return {due, prog, reading: p.type == "reading", name: `${course}, ${nameOf(p)}`, verb: "להגשה"};
  })
  .filter(x => x.due)
  .map(x => ({...x, days: dayDiff(x.due)}))
  .filter(x => !x.reading || (x.days < 7 && x.prog < 100));

const quizzes = (dv.page("בחנים")?.quizzes ?? []).filter(q => q && q.course);
const qz = quizzes
  .filter(q => q.status != "בוצע")
  .map(q => ({due: asDate(q.closes), name: `${SHORT[q.course] ?? q.course}, ${label(q.item)}`, verb: q.kind == "בוחן בכיתה" || q.kind == "מבחן" ? "מתקיים" : "נסגר"}))
  .filter(x => x.due && x.due >= now)
  .map(x => ({...x, days: dayDiff(x.due)}));

const upcoming = hw.filter(x => x.due >= now).concat(qz).sort((a, b) => a.due.toMillis() - b.due.toMillis());
const hwWeek = hw.filter(x => x.due >= now && x.days <= 7);
const qzWeek = qz.filter(x => x.days <= 7);
const late = hw.filter(x => x.due < now);
// ציונים שפורסמו במודל (לפי מייל) ועוד לא נרשמו
let posted = 0;
try {
  const rd = async p => { try { return JSON.parse(await app.vault.adapter.read(p)); } catch (e) { return null; } };
  const done = (await rd(".lifeguard/alerts_done.json"))?.done ?? {};
  const grades = (dv.page("ציונים")?.grades ?? []).filter(g => g && g.grade != null);
  const graded = new Set();
  for (const g of grades) {
    graded.add(g.course + ":" + g.item);
    const q = quizzes.find(q => q.course === g.course && String(q.item) === String(g.item));
    if (q?.moodle) graded.add(g.course + ":" + q.moodle);
  }
  posted = ((await rd(".lifeguard/alerts.json"))?.alerts ?? [])
    .filter(a => a.kind === "gradeask" && a.state === "open" && !done[a.id] && !graded.has(a.id.slice("gradeask:".length))).length;
} catch (e) { console.error(e); }
const when = x => x.days === 0 ? `היום ב ${x.due.toFormat("HH:mm")}`
  : x.days === 1 ? `מחר ב ${x.due.toFormat("HH:mm")}`
  : `ביום ${DAY[x.due.weekday]}, ${x.due.toFormat("dd.MM")}, ב ${x.due.toFormat("HH:mm")}`;

const strip = dv.container.createDiv({cls: "hw-strip"});
// אריח: כותרת קטנה, ערך גדול, שורת הסבר
const tile = (cls, label, sub) => {
  const t = strip.createDiv({cls: "hw-tile " + cls});
  t.createDiv({cls: "hw-tile-label", text: label});
  const big = t.createDiv();
  t.createDiv({cls: "hw-tile-sub", text: sub});
  return big;
};
const count = (label, n, sub, cls) => { const b = tile(n ? cls : "quiet", label, sub); b.className = "hw-tile-num"; b.textContent = String(n); };

const next = upcoming[0];
const main = tile("wide", "הבא בתור", next ? `${next.verb} ${when(next)}` : "");
main.className = "hw-tile-main";
if (next) main.createSpan({cls: "bar " + (next.days <= 2 ? "urgent" : next.days <= 5 ? "soon" : "ok")});
main.createSpan({text: next ? next.name : "אין מטלות או בחנים קרובים"});
count("להגשה", hwWeek.length, "ב 7 הימים הקרובים", "");
count("בחנים", qzWeek.length, "ב 7 הימים הקרובים", "");
const one = late.length === 1;
count("פורסם ציון", posted, posted ? "לבדוק במודל ולהזין בטבלה" : "אין ציון שמחכה", "soon");
count("באיחור", late.length, !late.length ? "הכול בזמן"
  : late.every(x => x.reading) ? (one ? "קריאה אחת" : "קריאות")
  : late.some(x => x.reading) ? "מטלות וקריאות" : (one ? "מטלה אחת" : "מטלות"), "late");
```

## פתוח

```dataviewjs
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const STATUS = {"לא התחלתי": 0, "בעבודה": 1, "מוכן להגשה": 2};
const STATUS_CLS = {"לא התחלתי": "idle", "בעבודה": "active", "מוכן להגשה": "ready", "הוגש": "done"};
// מאמץ: שעות משוערות לפי הקושי של השאלות (effort_hours בפתק), והרמה נגזרת מהן. פתק ישן בלי שעות מוצג לפי הרמה שבו
const EFFORT = {"קל": 1, "בינוני": 2, "כבד": 3};
const EFFORT_H = {"קל": 1.5, "בינוני": 3.5, "כבד": 6};
const LEVEL = h => h <= 2.5 ? "קל" : h <= 5 ? "בינוני" : "כבד";
const DAY = ["", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳", "א׳"];
const KEYS = [["due", "מועד"], ["course", "קורס"], ["progress", "התקדמות"], ["status", "סטטוס"], ["effort", "מאמץ"]];
const STORE = "hw-dashboard-sort";
const PLAN_DIR = "תכנון";
const today = dv.date("today"), rightNow = dv.date("now");
const todayIso = today.toFormat("yyyy-MM-dd");
const asDate = v => { if (!v) return null; const d = dv.date(v); return d && d.isValid !== false ? d : null; };
const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const fmtH = h => h < 1 ? `כ ${Math.max(5, Math.round(h * 12) * 5)} דק׳` : `כ ${Math.round(h * 2) / 2} ש׳`;
let css = document.getElementById("sb-open-style");
if (!css) css = document.head.createEl("style", {attr: {id: "sb-open-style"}});
css.textContent = `
.hw-dashboard .hw-hours { color:var(--text-muted); font-size:.8em; margin-inline-start:.45em; white-space:nowrap; font-variant-numeric:tabular-nums; }
.hw-dashboard .hw-kind { font-size:.72em; padding:.05em .55em; border-radius:999px; margin-inline-start:.45em; white-space:nowrap; vertical-align:middle; }
.hw-dashboard .hw-kind.idle { background:var(--background-modifier-border); color:var(--text-muted); }
.hw-dashboard .hw-kind.active { background:var(--hw-accent-bg); color:var(--hw-accent-fg); }
.hw-dashboard .hw-kind.ready, .hw-dashboard .hw-kind.exam { background:var(--hw-soon-bg); color:var(--hw-soon-fg); }
.hw-dashboard .hw-input.hours { width:5em; }
.hw-dashboard td .hw-name { font-weight:500; color:var(--text-normal); cursor:pointer; }
.hw-dashboard td .hw-name:hover, .hw-dashboard td .hw-name:focus-visible { color:var(--hw-accent); outline:none; }
`;
// שם אחיד: "תרגיל N", או הכותרת בלי שם הקורס שבתחילתה ("יזמות, קריאה 9" הוא "קריאה 9"). מה שאחרי נקודתיים הוא נושא, בשורה קטנה מתחת
const nameOf = p => {
  let t = p.title ? String(p.title) : p.hw != null ? "תרגיל " + p.hw : p.file.name;
  for (const s of [...new Set(Object.values(SHORT).concat(Object.keys(SHORT), ["אינפי"]))]) if (t.startsWith(s + ", ")) { t = t.slice(s.length + 2); break; }
  const i = t.indexOf(": ");
  return i < 0 ? {main: t, sub: ""} : {main: t.slice(0, i), sub: t.slice(i + 2)};
};
const titleOf = p => `${SHORT[p.course] ?? p.course}, ${nameOf(p).main}`;

const items = dv.pages('#homework and -"Templates"')
  .where(p => p.status != "הוגש" && p.due && p.hidden !== true)
  .array()
  .filter(p => { const d = dv.date(p.due); return d && d.isValid !== false; })
  .map(p => {
    const due = dv.date(p.due);
    const days = Math.floor(due.diff(today, "days").days);
    const urg = due < rightNow ? "late" : days <= 2 ? "urgent" : days <= 5 ? "soon" : "ok";
    const prog = p.status == "מוכן להגשה" ? 100 : (p.progress ?? 0);
    const course = SHORT[p.course] ?? p.course;
    const nm = nameOf(p);
    const hours = typeof p.effort_hours === "number" ? p.effort_hours : null;
    return {t: "hw", p, cid: p.course, due, days, urg, prog, course, name: nm.main, sub: nm.sub, hours};
  })
  // קריאות: מוצגות מהשבוע שלפני השיעור, וקריאה שהמועד שלה עבר נשארת עד שמסמנים את כל תיבות החובה
  .filter(x => x.p.type != "reading" || (x.days < 7 && x.prog < 100));

// בחנים מהקובץ בחנים, ליד המטלות: בוחן מודל ובוחן בית מהרגע שנפתחו ועד שמסמנים אותם (גם אחרי שנסגרו),
// בוחן בכיתה ומבחן שלושה שבועות לפני המועד ועד שהוא עובר, עם ההתקדמות בהכנה מבלוקי הלימוד בתיקייה "תכנון"
const QKIND_CLS = {"מודל": "idle", "בוחן בית": "active", "בוחן בכיתה": "ready", "מבחן": "exam"};
const MOODLE = Object.fromEntries(Object.entries(SBC.courses ?? {}).filter(([k, v]) => v && v.lms_id).map(([k, v]) => [k, String(v.lms_id)]));
const LMS = SBC.lms ?? {};
const lmsUrl = (tpl, id) => tpl && id ? String(tpl).replace("{id}", encodeURIComponent(id)) : null;
const label = item => {
  const s = String(item ?? "").trim();
  let m;
  if ((m = s.match(/^Quiz\s*-\s*lecture\s*(\d+)$/i))) return "בוחן הרצאה " + m[1];
  if ((m = s.match(/^בוחן (\d+)\s*\(שבוע \d+\)$/))) return "בוחן כיתה " + m[1];
  if (/^Midterm$/i.test(s)) return "מבחן אמצע";
  if ((m = s.match(/^Final Exam\s*(.*)$/i))) return ("מבחן סופי " + m[1]).trim();
  return s;
};
const quizPage = dv.page("בחנים");
const allQuizzes = (quizPage?.quizzes ?? []).filter(q => q && q.course && q.item != null);
const hm = v => { const m = String(v ?? "").match(/(\d{1,2}):(\d{2})/); return m ? Number(m[1]) * 60 + Number(m[2]) : typeof v === "number" ? v : 0; };
const prepOf = {};
for (const pg of dv.pages(`"${PLAN_DIR}"`).where(pg => pg.blocks).array()) {
  for (const b of Array.from(pg.blocks ?? [])) {
    if (!b || !b.target || !String(b.target).startsWith("quiz:") || b.status == "בוטל") continue;
    const len = Math.max(0, hm(b.end) - hm(b.start));
    const done = b.status == "בוצע" ? Number(b.actual) || len : b.status == "חלקית" ? Number(b.actual) || Math.round(len / 2) : 0;
    const k = String(b.target).slice(5);
    (prepOf[k] ??= {plan: 0, done: 0});
    prepOf[k].plan += len;
    prepOf[k].done += done;
  }
}
const quizItems = allQuizzes
  .filter(q => q.status != "בוצע" && q.missed !== true)
  .map(q => {
    const opens = asDate(q.opens), closes = asDate(q.closes);
    const exam = q.kind == "בוחן בכיתה" || q.kind == "מבחן";
    const days = closes ? Math.floor(closes.startOf("day").diff(today, "days").days) : null;
    const urg = !closes ? "soon" : closes < rightNow ? "late" : days <= 2 ? "urgent" : days <= 5 ? "soon" : "ok";
    const prep = prepOf[`${q.course}|${q.item}`];
    let hours = null, prog = null;
    if (exam) {
      hours = typeof q.prep_hours === "number" ? q.prep_hours : prep ? prep.plan / 60 : null;
      if (hours) prog = Math.min(100, Math.round(100 * (prep?.done ?? 0) / (hours * 60)));
    } else hours = typeof q.effort_hours === "number" ? q.effort_hours : q.kind == "בוחן בית" ? 0.75 : 0.33;
    return {t: "quiz", q, cid: q.course, exam, opens, due: closes, days, urg, prog, course: SHORT[q.course] ?? q.course, name: label(q.item), sub: "", hours};
  })
  .filter(x => x.exam ? (x.due && x.due >= rightNow && x.days <= 21) : (!x.opens || x.opens <= rightNow));
items.push(...quizItems);

const val = {
  due: x => x.due ? x.due.toMillis() : Infinity,
  course: x => x.course,
  progress: x => x.prog ?? -1,
  status: x => x.t == "hw" ? (STATUS[x.p.status] ?? 0) : 0,
  effort: x => x.hours ?? EFFORT_H[x.p?.effort] ?? 6,
};
const cmp = (a, b, k) => {
  const va = val[k](a), vb = val[k](b);
  if (typeof va === "string") return va.localeCompare(vb, "he");
  return va === vb ? 0 : va === Infinity ? 1 : vb === Infinity ? -1 : va - vb;
};
const left = x => !x.due ? "לבדוק" : x.urg == "late" ? (x.t == "quiz" ? "נסגר" : "עבר המועד") : x.days === 0 ? "היום" : x.days === 1 ? "מחר" : x.days === 2 ? "יומיים" : x.days + " ימים";

// שינוי סטטוס מהלוח: בפתק המטלה משתנות רק השורות שצוינו בראש הקובץ, כל השאר נשאר כמו שהוא.
// כל שינוי הוא [שדה, ערך]: ערך null מוחק את השורה, ו [שדה, ערך, true] מוסיף אותה רק אם היא חסרה
const setFields = (text, changes) => {
  const lines = text.split("\n");
  if (lines[0].trim() !== "---") return null;
  let end = lines.findIndex((l, n) => n > 0 && l.trim() === "---");
  if (end < 0) return null;
  let at = end;
  for (const [key, value, onlyIfMissing] of changes) {
    const n = lines.findIndex((l, k) => k > 0 && k < end && l.startsWith(key + ":"));
    if (value == null) { if (n >= 0) { lines.splice(n, 1); end--; if (at > n) at--; } }
    else if (n >= 0) { if (!onlyIfMissing) lines[n] = `${key}: ${value}`; at = n + 1; }
    else { lines.splice(at, 0, `${key}: ${value}`); end++; at++; }
  }
  return lines.join("\n");
};
const saveNote = async (path, changes) => {
  let ok = false;
  try {
    const f = app.vault.getAbstractFileByPath(path);
    const edit = text => { const t = setFields(text, changes); ok = t != null; return t ?? text; };
    if (f && typeof app.vault.process === "function") await app.vault.process(f, edit);
    else if (f) { const t = edit(await app.vault.read(f)); if (ok) await app.vault.modify(f, t); }
  } catch (e) { ok = false; console.error(e); }
  if (!ok && typeof Notice === "function") new Notice("הסטטוס לא נשמר בפתק המטלה. אפשר להגיד ל LifeGuard לעדכן אותו.");
  return ok;
};
// בוחן: בקובץ בחנים משתנות רק השורות של אותו בוחן (לפי course ו item), כל שאר הקובץ נשאר כמו שהוא.
// כל שינוי הוא [שדה, ערך]: ערך null מוחק את השורה, ושדה חסר נוסף בסוף הפריט
const setQuizFields = (text, course, item, changes) => {
  const lines = text.split("\n");
  if (lines[0].trim() !== "---") return null;
  const end = lines.findIndex((l, n) => n > 0 && l.trim() === "---");
  let i = end < 0 ? -1 : lines.findIndex((l, n) => n > 0 && n < end && /^quizzes:\s*$/.test(l));
  if (i < 0) return null;
  const inList = n => n < end && (/^\s+\S/.test(lines[n]) || lines[n].trim() === "");
  const isItem = n => /^\s*-\s/.test(lines[n]);
  const unq = v => v.trim().replace(/^(["'])(.*)\1$/, "$2");
  const field = (a, b, key) => {
    for (let n = a; n < b; n++) {
      const m = lines[n].match(/^\s*(?:-\s+)?([A-Za-z_]+):\s*(.*)$/);
      if (m && m[1] === key) return {n, v: unq(m[2])};
    }
    return null;
  };
  i++;
  while (inList(i)) {
    if (!isItem(i)) { i++; continue; }
    let j = i + 1;
    while (inList(j) && !isItem(j)) j++;
    const c = field(i, j, "course"), it = field(i, j, "item");
    if (c && it && c.v === String(course) && it.v === String(item)) {
      const ind = lines[i].match(/^(\s*)-/)[1] + "  ";
      for (const [key, value] of changes) {
        const f = field(i, j, key);
        if (value == null) { if (f && f.n !== i) { lines.splice(f.n, 1); j--; } }
        else if (f) lines[f.n] = lines[f.n].replace(new RegExp(`^(\\s*(?:-\\s+)?${key}:\\s*).*$`), (m, pre) => pre + value);
        else { let k = j; while (k > i + 1 && lines[k - 1].trim() === "") k--; lines.splice(k, 0, ind + key + ": " + value); j++; }
      }
      return lines.join("\n");
    }
    i = j;
  }
  return null;
};
const saveQuiz = async (q, changes) => {
  let ok = false;
  try {
    const f = quizPage ? app.vault.getAbstractFileByPath(quizPage.file.path) : null;
    const edit = text => { const t = setQuizFields(text, q.course, q.item, changes); ok = t != null; return t ?? text; };
    if (f && typeof app.vault.process === "function") await app.vault.process(f, edit);
    else if (f) { const t = edit(await app.vault.read(f)); if (ok) await app.vault.modify(f, t); }
  } catch (e) { ok = false; console.error(e); }
  if (!ok && typeof Notice === "function") new Notice("הבוחן לא עודכן בקובץ בחנים. אפשר להגיד ל LifeGuard לסמן אותו.");
  return ok;
};
// בוחן מודל או בוחן בית: תפריט "פתוח" / "בוצע", ואחרי שנסגר גם "לא עשיתי" (missed: true). בחירה שאינה "פתוח" מורידה אותו מהטבלה
const quizMenu = x => {
  const sel = document.createElement("select");
  const opts = ["פתוח", "בוצע"].concat(x.urg == "late" ? ["לא עשיתי"] : []);
  for (const s of opts) { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); }
  sel.value = "פתוח";
  sel.className = "hw-status idle";
  sel.setAttribute("aria-label", "הסטטוס של " + x.course + ", " + x.name);
  sel.onchange = async () => {
    const v = sel.value;
    sel.disabled = true;
    if (await saveQuiz(x.q, v == "בוצע" ? [["status", "בוצע"]] : v == "לא עשיתי" ? [["missed", "true"]] : [])) {
      if (v != "פתוח") { sel.className = "hw-status done"; const tr = sel.closest("tr"); if (tr) tr.style.display = "none"; }
    } else sel.value = "פתוח";
    sel.disabled = false;
  };
  return sel;
};
// תגית הסטטוס היא תפריט: בוחרים סטטוס והוא נשמר בפתק. "הוגש" רושם גם את תאריך ההגשה של היום, ומוריד את המטלה מהטבלה
const statusMenu = x => {
  const sel = document.createElement("select");
  for (const s of Object.keys(STATUS_CLS)) { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); }
  let cur = STATUS_CLS[x.p.status] ? x.p.status : "לא התחלתי";
  sel.value = cur;
  sel.className = "hw-status " + STATUS_CLS[cur];
  sel.setAttribute("aria-label", "הסטטוס של " + x.name);
  sel.onchange = async () => {
    const v = sel.value;
    sel.disabled = true;
    if (await saveNote(x.p.file.path, v == "הוגש" ? [["status", v], ["submitted", todayIso, true]] : [["status", v]])) {
      cur = v;
      sel.className = "hw-status " + STATUS_CLS[v];
      if (v == "הוגש") { const tr = sel.closest("tr"); if (tr) tr.style.display = "none"; }
    } else sel.value = cur;
    sel.disabled = false;
  };
  return sel;
};
// הכפתור "הסתר": מוריד מטלה או קריאה מהלוח בלי לשנות את הסטטוס שלה (hidden: true בפתק).
// לחיצה ראשונה מבקשת אישור, לחיצה שנייה בתוך 4 שניות שומרת
const hideButton = x => {
  const b = document.createElement("button");
  b.className = "hw-btn";
  b.textContent = "הסתר";
  b.title = "הסתרה מהלוח";
  b.setAttribute("aria-label", "הסתרת " + x.name + " מהלוח");
  let armed = null;
  const reset = () => { armed = null; b.disabled = false; b.textContent = "הסתר"; b.classList.remove("confirm"); };
  b.onclick = async e => {
    e.preventDefault();
    e.stopPropagation();
    if (!armed) { b.textContent = "לאשר?"; b.classList.add("confirm"); armed = setTimeout(reset, 4000); return; }
    clearTimeout(armed);
    b.disabled = true;
    b.textContent = "שומר";
    if (await saveNote(x.p.file.path, [["hidden", "true"]])) { const tr = b.closest("tr"); if (tr) tr.style.display = "none"; }
    else reset();
  };
  return b;
};
// מה שהוסתר מהלוח ועדיין לא הוגש, עם אפשרות להחזיר
const hiddenItems = dv.pages('#homework and -"Templates"')
  .where(p => p.status != "הוגש" && p.hidden === true)
  .array();
// מה שסומן היום כהוגש, כדי שאפשר יהיה לבטל סימון שנעשה בטעות
const doneToday = dv.pages('#homework and -"Templates"')
  .where(p => p.status == "הוגש" && p.submitted)
  .array()
  .filter(p => { const d = dv.date(p.submitted); return d && d.isValid !== false && d.toFormat("yyyy-MM-dd") == todayIso; });

// בחנים שסומנו כאן כבוצעו או כלא נעשו, שעדיין לא נסגרו או שנסגרו בשלושת הימים האחרונים, עם אפשרות לבטל
const quizMarked = allQuizzes
  .filter(q => (q.status == "בוצע" || q.missed === true) && q.kind != "בוחן בכיתה" && q.kind != "מבחן")
  .filter(q => { const c = asDate(q.closes); return c && c >= rightNow.minus({days: 3}); });

// מועד ההגשה נערך ישר בטבלה: לחיצה על התאריך, בוחרים, ו Enter או "שמור". מועד של בוחן נערך בטבלה "בחנים ומבחנים"
const dueCell = x => {
  if (x.t == "quiz") return !x.due ? "<span class='hw-sub'>לבדוק במודל</span>"
    : `<span class='hw-day'>${DAY[x.due.weekday]}</span>` + x.due.toFormat("dd.MM, HH:mm") + (x.q.estimated ? " <span class='hw-sub'>(משוער)</span>" : "");
  const wrap = document.createElement("span");
  wrap.className = "hw-grade";
  const show = () => {
    wrap.textContent = "";
    const b = wrap.createEl("button", {cls: "hw-cellbtn", attr: {title: "שינוי מועד ההגשה", "aria-label": "שינוי מועד ההגשה של " + x.course + ", " + x.name}});
    b.createSpan({cls: "hw-day", text: DAY[x.due.weekday]});
    b.appendText(x.due.toFormat("dd.MM, HH:mm"));
    b.onclick = e => { e.preventDefault(); e.stopPropagation(); edit(); };
  };
  const edit = () => {
    wrap.textContent = "";
    const inp = wrap.createEl("input", {cls: "hw-input date", attr: {type: "datetime-local", "aria-label": "מועד ההגשה של " + x.name}});
    inp.value = x.due.toFormat("yyyy-MM-dd'T'HH:mm");
    const ok = wrap.createEl("button", {cls: "hw-btn confirm", text: "שמור"});
    const no = wrap.createEl("button", {cls: "hw-btn", text: "ביטול"});
    const commit = async () => {
      if (!inp.value) { inp.setAttribute("aria-invalid", "true"); return inp.focus(); }
      if (inp.value === x.due.toFormat("yyyy-MM-dd'T'HH:mm")) return show();
      ok.disabled = no.disabled = inp.disabled = true;
      if (await saveNote(x.p.file.path, [["due", inp.value]])) x.due = dv.date(inp.value);
      show();
    };
    inp.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); commit(); } else if (e.key === "Escape") { e.preventDefault(); show(); } };
    ok.onclick = e => { e.preventDefault(); e.stopPropagation(); commit(); };
    no.onclick = e => { e.preventDefault(); e.stopPropagation(); show(); };
    inp.focus();
  };
  show();
  return wrap;
};
// המאמץ: פסים לפי הרמה ושעות משוערות. במטלה, לחיצה פותחת עריכה של השעות, והרמה נשמרת יחד איתן.
// בבוחן בכיתה ובמבחן השעות הן ההכנה (prep_hours בקובץ בחנים, או מה שתוכנן בבלוקים)
const effortCell = x => {
  const wrap = document.createElement("span");
  const show = () => {
    wrap.textContent = "";
    const lvl = x.hours != null ? EFFORT[LEVEL(x.hours)] : EFFORT[x.p?.effort] ?? 3;
    // שעות שנשארו: יורדות עם ההתקדמות (effort_left שכותב הסנכרון, או לפי אחוז ההתקדמות)
    const left = x.t == "hw" && x.hours != null && x.prog > 0 && x.prog < 100 ? (typeof x.p?.effort_left === "number" ? x.p.effort_left : x.hours * (100 - x.prog) / 100) : null;
    const rest = left != null ? `, נשארו ${fmtH(left)}` : "";
    const tip = x.hours != null ? `מאמץ משוער: ${fmtH(x.hours)}${rest}` : x.t == "hw" ? "מאמץ: " + (x.p.effort ?? "לא צוין") + ", עוד בלי הערכת שעות" : "ההכנה עוד לא הוערכה";
    const host = x.t == "hw" ? wrap.createEl("button", {cls: "hw-cellbtn", attr: {title: tip + (x.t == "hw" ? ". לחיצה משנה" : ""), "aria-label": "שינוי המאמץ של " + x.name + ", " + tip}}) : wrap.createSpan({attr: {title: tip}});
    const bars = host.createSpan({cls: "effort e-" + lvl});
    for (let i = 0; i < 3; i++) bars.createEl("i");
    host.createSpan({cls: "hw-hours", text: left != null ? `נשארו ${fmtH(left).replace(/^כ /, "")}` : x.hours != null ? fmtH(x.hours) : x.t == "quiz" ? "לא הוערך" : ""});
    if (x.t == "hw") host.onclick = e => { e.preventDefault(); e.stopPropagation(); edit(); };
  };
  const edit = () => {
    wrap.textContent = "";
    const inp = wrap.createEl("input", {cls: "hw-input hours", attr: {type: "number", min: "0.5", step: "0.5", "aria-label": "שעות משוערות ל" + x.name}});
    inp.value = String(x.hours ?? EFFORT_H[x.p.effort] ?? "");
    const ok = wrap.createEl("button", {cls: "hw-btn confirm", text: "שמור"});
    const no = wrap.createEl("button", {cls: "hw-btn", text: "ביטול"});
    const commit = async () => {
      const h = Math.round(2 * Number(inp.value)) / 2;
      if (!(h > 0)) { inp.setAttribute("aria-invalid", "true"); return inp.focus(); }
      ok.disabled = no.disabled = inp.disabled = true;
      if (await saveNote(x.p.file.path, [["effort", LEVEL(h)], ["effort_hours", String(h)]])) x.hours = h;
      show();
    };
    inp.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); commit(); } else if (e.key === "Escape") { e.preventDefault(); show(); } };
    ok.onclick = e => { e.preventDefault(); e.stopPropagation(); commit(); };
    no.onclick = e => { e.preventDefault(); e.stopPropagation(); show(); };
    inp.focus();
  };
  show();
  return wrap;
};
const progCell = x => {
  if (x.prog == null) return "";
  const tip = x.t == "hw" ? (x.p.problems ? ` title='שאלות שלמות: ${esc(x.p.problems)}${x.p.valid === true ? ", מספיק להגשה תקינה" : ", עדיין לא מספיק להגשה תקינה"}'` : "")
    : ` title='הכנה: מה שבוצע בבלוקים מתוך ${x.q.prep_hours ? "ההערכה" : "מה שתוכנן"}'`;
  const full = x.prog >= 100 || (x.t == "hw" && x.p.valid === true);
  return `<span class='prog'${tip}><span class='prog-fill ${full ? "full" : x.urg}' style='width:${x.prog}%'></span></span><span class='prog-num'>${x.prog}%</span>`;
};
const nameCell = x => {
  // שם המטלה הוא כפתור טקסט עם פעולה משלו, ולא קישור <a>: לחיצה על <a> נתפסת אצל Obsidian לפני שהיא מגיעה ללוח
  if (x.t == "hw") {
    const wrap = document.createElement("span");
    const el = wrap.createSpan({cls: "hw-name", text: x.name, attr: {role: "link", tabindex: "0", title: "פתיחת " + x.course + ", " + x.name}});
    const go = e => { e.preventDefault(); e.stopPropagation(); openItem(x); };
    el.addEventListener("click", go);
    el.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") go(e); });
    if (x.sub) wrap.createSpan({cls: "hw-cell-note", text: x.sub});
    return wrap;
  }
  const u = x.q.url ? String(x.q.url) : lmsUrl(LMS.course_url, MOODLE[x.q.course]);
  const nm = u ? `<a class='external-link' href='${esc(u)}' target='_blank' rel='noopener' title='${x.q.url ? "פתיחת הבוחן במודל" : "פתיחת דף הקורס במודל"}'>${esc(x.name)}</a>` : esc(x.name);
  const tip = x.q.note ? ` title='${esc(x.q.note)}'` : "";
  return nm + `<span class='hw-kind ${QKIND_CLS[x.q.kind] ?? "idle"}'${tip}>${esc(x.q.kind == "מודל" ? "בוחן מודל" : x.q.kind ?? "")}</span>`;
};

let state = {key: "due", dir: 1, course: ""};
try { const s = JSON.parse(localStorage.getItem(STORE)); if (s && val[s.key]) state = {course: "", ...s}; } catch (e) {}
const keepState = () => { try { localStorage.setItem(STORE, JSON.stringify(state)); } catch (e) {} };

// קובץ השאלות: "<שם> assignment" באותה תיקייה, או התיקייה "<שם> questions", או השדה assignment בראש הקובץ
const findQ = p => {
  if (p.assignment) {
    const t = app.metadataCache.getFirstLinkpathDest(String(p.assignment.path ?? p.assignment).replace(/^\[\[|\]\]$/g, ""), p.file.path);
    if (t) return t.path;
  }
  const kids = app.vault.getAbstractFileByPath(p.file.folder)?.children ?? [];
  const f = kids.find(k => k.extension && k.basename === p.file.name + " assignment");
  if (f) return f.path;
  const qd = kids.find(k => k.children && k.name === p.file.name + " questions");
  const inner = qd?.children.find(k => k.extension === "pdf") ?? qd?.children.find(k => k.extension);
  return inner?.path ?? null;
};
// לחיצה על מטלה: קובץ התשובות וקובץ השאלות, כל אחד בלשונית משלו
const openHw = async (mdPath, qPath) => {
  const ws = app.workspace;
  const md = app.vault.getAbstractFileByPath(mdPath);
  if (!md) return;
  const leaf = ws.getLeaf("tab");
  await leaf.openFile(md);
  const q = qPath ? app.vault.getAbstractFileByPath(qPath) : null;
  if (q) {
    if (/^(docx?|xlsx?|pptx?)$/i.test(q.extension)) app.openWithDefaultApp(q.path);
    else await ws.getLeaf("tab").openFile(q);
  }
  ws.setActiveLeaf(leaf, {focus: true});
};
// פתיחת מטלה מהשם שלה, עם נעילה נגד לחיצה כפולה. תקלה מוצגת בהודעה ונרשמת ביומן קטן (.lifeguard/scratch.nosync/dashboard_click.log)
const clickLog = async line => { try { const p = ".lifeguard/scratch.nosync/dashboard_click.log"; const old = (await app.vault.adapter.exists(p)) ? await app.vault.adapter.read(p) : ""; await app.vault.adapter.write(p, (old.split("\n").slice(-30).join("\n") + "\n" + dv.date("now").toFormat("dd.MM HH:mm:ss") + " " + line).trim() + "\n"); } catch (e) {} };
const openItem = async x => {
  const now = Date.now();
  if (now - (window._hwOpenAt ?? 0) < 1200) return;
  window._hwOpenAt = now;
  try {
    await openHw(x.p.file.path, findQ(x.p));
    clickLog("ok " + x.p.file.path);
  } catch (err) {
    console.error(err);
    clickLog("error " + x.p.file.path + ": " + (err?.message ?? err));
    if (typeof Notice === "function") new Notice("המטלה לא נפתחה: " + (err?.message ?? err));
  }
};
// מאזין אחד בלבד, גם כש Dataview מרענן את הבלוק, ונעילה נגד לחיצה כפולה
if (dv.container._hwClick) dv.container.removeEventListener("click", dv.container._hwClick, true);
dv.container._hwClick = e => {
  const a = e.target.closest(".hw-open");
  if (!a) return;
  e.preventDefault();
  e.stopPropagation();
  e.stopImmediatePropagation();
  const now = Date.now();
  if (now - (window._hwOpenAt ?? 0) < 1500) return;
  window._hwOpenAt = now;
  // גיבוי למקרה ש Obsidian מסיר את שדות ה data: מזהים לפי שם המטלה
  const x = a.dataset.md ? null : a._hwItem ?? items.find(i => i.t == "hw" && i.name === a.textContent);
  const md = a.dataset.md ? decodeURIComponent(a.dataset.md) : x?.p.file.path;
  const q = a.dataset.md ? decodeURIComponent(a.dataset.q || "") : (x ? findQ(x.p) : null);
  if (md) openHw(md, q);
};
dv.container.addEventListener("click", dv.container._hwClick, true);

function render() {
  dv.container.empty();
  if (!items.length) dv.el("p", "אין מטלות או בחנים פתוחים.", {cls: "hw-sub"});
  else {
    const bar = dv.el("div", "", {cls: "hw-sort"});
    // סינון לפי קורס
    const present = Object.keys(SHORT).filter(c => items.some(x => x.cid === c));
    if (state.course && !present.includes(state.course)) state.course = "";
    bar.createSpan({text: "קורס:", cls: "hw-sort-label"});
    for (const [c, label] of [["", "הכול"]].concat(present.map(c => [c, SHORT[c]]))) {
      const b = bar.createEl("button", {text: label});
      b.setAttribute("aria-pressed", String(state.course === c));
      if (state.course === c) b.addClass("active");
      b.onclick = () => { state.course = c; keepState(); render(); };
    }
    bar.createSpan({cls: "hw-sep"});
    bar.createSpan({text: "מיון:", cls: "hw-sort-label"});
    for (const [k, label] of KEYS) {
      const on = state.key === k;
      const b = bar.createEl("button", {text: label + (on ? (state.dir > 0 ? " ↑" : " ↓") : "")});
      if (on) b.addClass("active");
      b.onclick = () => {
        state = on ? {...state, key: k, dir: -state.dir} : {...state, key: k, dir: 1};
        keepState();
        render();
      };
    }
    const shown = items.filter(x => !state.course || x.cid === state.course);
    const sorted = shown.sort((a, b) => cmp(a, b, state.key) * state.dir || cmp(a, b, "due"));
    if (!sorted.length) dv.el("p", "אין מטלות או בחנים פתוחים בקורס הזה.", {cls: "hw-sub"});
    else dv.table(["קורס", "מטלה / בוחן", "התקדמות", "מועד", "נשאר", "מאמץ", "סטטוס", ""], sorted.map(x => [
      `<span class='bar ${x.urg}'></span>${x.course}`,
      nameCell(x),
      progCell(x),
      dueCell(x),
      `<span class='pill ${x.due ? x.urg : "soon"}'>${left(x)}</span>`,
      effortCell(x),
      x.t == "hw" ? statusMenu(x) : x.exam ? `<span class='pill status ready'>הכנה</span>` : quizMenu(x),
      x.t == "hw" ? hideButton(x) : "",
    ]));
  }
  if (quizMarked.length) {
    const line = dv.container.createEl("p", {cls: "hw-note hw-done-line"});
    line.createSpan({text: "בחנים שסומנו:"});
    for (const q of quizMarked) {
      const nm = `${SHORT[q.course] ?? q.course}, ${label(q.item)}`;
      const chip = line.createSpan({cls: "hw-chip"});
      chip.createSpan({text: `${nm} (${q.status == "בוצע" ? "בוצע" : "לא עשיתי"})`});
      const u = chip.createEl("button", {cls: "hw-link", text: "ביטול"});
      u.setAttribute("aria-label", "ביטול הסימון של " + nm);
      u.onclick = async e => {
        e.preventDefault();
        e.stopPropagation();
        u.disabled = true;
        if (await saveQuiz(q, q.status == "בוצע" ? [["status", "פתוח"]] : [["missed", null]])) chip.style.display = "none";
        else u.disabled = false;
      };
    }
  }
  if (doneToday.length) {
    const line = dv.container.createEl("p", {cls: "hw-note hw-done-line"});
    line.createSpan({text: "סומנו היום כהוגשו:"});
    for (const p of doneToday) {
      const chip = line.createSpan({cls: "hw-chip"});
      chip.createSpan({text: titleOf(p)});
      const u = chip.createEl("button", {cls: "hw-link", text: "ביטול"});
      u.setAttribute("aria-label", "ביטול ההגשה של " + titleOf(p));
      u.onclick = async e => {
        e.preventDefault();
        e.stopPropagation();
        u.disabled = true;
        // חוזרים לסטטוס פתוח, ותאריך ההגשה יורד
        if (await saveNote(p.file.path, [["status", (p.progress ?? 0) > 0 ? "בעבודה" : "לא התחלתי"], ["submitted", null]])) chip.style.display = "none";
        else u.disabled = false;
      };
    }
  }
  if (hiddenItems.length) {
    const line = dv.container.createEl("p", {cls: "hw-note hw-done-line"});
    line.createSpan({text: "הוסתרו מהלוח:"});
    for (const p of hiddenItems) {
      const chip = line.createSpan({cls: "hw-chip"});
      chip.createSpan({text: titleOf(p)});
      const u = chip.createEl("button", {cls: "hw-link", text: "החזר"});
      u.setAttribute("aria-label", "החזרת " + titleOf(p) + " ללוח");
      u.onclick = async e => {
        e.preventDefault();
        e.stopPropagation();
        u.disabled = true;
        if (await saveNote(p.file.path, [["hidden", null]])) chip.style.display = "none";
        else u.disabled = false;
      };
    }
  }
  dv.el("p", "הכול נערך ישר בטבלה: לחיצה על מועד ההגשה משנה אותו, לחיצה על המאמץ משנה את השעות המשוערות, ולחיצה על תגית הסטטוס משנה סטטוס. המאמץ הוא הערכת שעות לפי הקושי של השאלות. בחנים: בוחן מודל ובוחן בית מופיעים מהרגע שנפתחו, וסימון \"בוצע\" או \"לא עשיתי\" מוריד אותם. בוחן בכיתה ומבחן מופיעים שלושה שבועות לפני, וההתקדמות שלהם היא ההכנה בבלוקים. מטלה או קריאה שלא רלוונטית? \"הסתר\" מוריד אותה מהלוח, ו\"החזר\" מחזיר. הסנכרון ממשיך לעדכן לבד: בעבודה כשמתחילים לעבוד, הוגש כשמגיע אישור הגשה מהמודל.", {cls: "hw-note"});
}
render();
```

## בחנים ומבחנים

```dataviewjs
// בחנים ומבחנים: רק מה שעוד לפניך, עם תאריכים ופרטים. מיון, סינון לפי קורס, הוספה ועריכה (כולל מועדים).
// הנתונים ב "בחנים.md". הציונים בטבלה "הגשות וציונים" שלמטה. כל שמירה משנה רק את הפריט שנערך, כל שאר הקובץ נשאר כמו שהוא
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const COURSES = Object.keys(SHORT);
const KINDS = ["מודל", "בוחן בית", "בוחן בכיתה", "מבחן"];
const KIND_CLS = {"מודל": "idle", "בוחן בית": "active", "בוחן בכיתה": "ready", "מבחן": "exam"};
const DAY = ["", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳", "א׳"];
const MOODLE = Object.fromEntries(Object.entries(SBC.courses ?? {}).filter(([k, v]) => v && v.lms_id).map(([k, v]) => [k, String(v.lms_id)]));
const LMS = SBC.lms ?? {};
const lmsUrl = (tpl, id) => tpl && id ? String(tpl).replace("{id}", encodeURIComponent(id)) : null;
const STORE = "hw-quiz-view";
const root = dv.container;
const now = dv.date("now"), today = dv.date("today"), todayIso = today.toFormat("yyyy-MM-dd");
const asDate = v => { if (!v) return null; const d = dv.date(v); return d && d.isValid !== false ? d : null; };
const iso = v => { const d = asDate(v); return d ? d.toFormat("yyyy-MM-dd'T'HH:mm") : ""; };
const quizPage = dv.page("בחנים");
const QPATH = quizPage?.file.path ?? "בחנים.md";

// שם אחיד: בוחן הרצאה N, בוחן בית N, בוחן כיתה N, מבחן אמצע, מבחן סופי מועד א. שם ישן בסגנון המודל מוצג באותו פורמט
const label = item => {
  const s = String(item ?? "").trim();
  let m;
  if ((m = s.match(/^Quiz\s*-\s*lecture\s*(\d+)$/i))) return "בוחן הרצאה " + m[1];
  if ((m = s.match(/^בוחן (\d+)\s*\(שבוע \d+\)$/))) return "בוחן כיתה " + m[1];
  if (/^Midterm$/i.test(s)) return "מבחן אמצע";
  if ((m = s.match(/^Final Exam\s*(.*)$/i))) return ("מבחן סופי " + m[1]).trim();
  return s;
};
const nextName = (course, kind) => {
  const names = all.filter(q => q.course === course && q.kind === kind).map(q => label(q.item));
  const n = Math.max(0, ...names.map(x => +(x.match(/^(?:בוחן הרצאה|בוחן בית|בוחן כיתה) (\d+)$/)?.[1] ?? 0))) + 1;
  if (kind === "מודל") return "בוחן הרצאה " + n;
  if (kind === "בוחן בית") return "בוחן בית " + n;
  if (kind === "בוחן בכיתה") return "בוחן כיתה " + n;
  return !names.includes("מבחן אמצע") ? "מבחן אמצע" : !names.includes("מבחן סופי מועד א") ? "מבחן סופי מועד א" : "מבחן סופי מועד ב";
};
const quizUrl = q => q.url ? String(q.url) : lmsUrl(LMS.course_url, MOODLE[q.course]);

// ---------- כתיבה לרשימה בראש הקובץ: פריט אחד משתנה, נוסף או נמחק ----------
const yv = v => typeof v === "number" || typeof v === "boolean" ? String(v)
  : /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?$/.test(v) || /^https?:\/\/[^\s#"']+$/.test(v) ? v
  : /^[A-Za-z֐-׿][A-Za-z0-9֐-׿ _.()+-]*$/.test(v) && !/\s$/.test(v) && !/^(true|false|null|yes|no|on|off|y|n)$/i.test(v) ? v
  : JSON.stringify(v);
// find(get) בוחר את הפריט (get(key) נותן את הערך של שדה), ו op הוא {set: {שדה: ערך או null}}, {add: {...}} או {remove: true}
const editList = (text, listKey, find, op) => {
  const lines = text.split("\n");
  if (lines[0].trim() !== "---") return null;
  let end = lines.findIndex((l, n) => n > 0 && l.trim() === "---");
  if (end < 0) return null;
  let head = lines.findIndex((l, n) => n > 0 && n < end && new RegExp("^" + listKey + ":\\s*(\\[\\s*\\])?\\s*$").test(l));
  if (head < 0) {
    if (!op.add || lines.some((l, n) => n > 0 && n < end && l.startsWith(listKey + ":"))) return null;
    lines.splice(end, 0, listKey + ":");
    head = end++;
  } else lines[head] = listKey + ":";
  const inList = n => n < end && (/^\s+\S/.test(lines[n]) || lines[n].trim() === "");
  const isItem = n => /^\s*-\s/.test(lines[n]);
  const unq = v => { v = v.trim(); if (/^".*"$/.test(v)) { try { return JSON.parse(v); } catch (e) {} } return v.replace(/^'(.*)'$/, "$1"); };
  const fieldAt = (a, b, key) => {
    for (let n = a; n < b; n++) {
      const m = lines[n].match(/^\s*(?:-\s+)?([A-Za-z_]+):\s*(.*)$/);
      if (m && m[1] === key) return {n, v: unq(m[2])};
    }
    return null;
  };
  let i = head + 1, last = head + 1, indent = "  ", found = null;
  while (inList(i)) {
    if (!isItem(i)) { i++; continue; }
    let j = i + 1;
    while (inList(j) && !isItem(j)) j++;
    let k = j;
    while (k > i + 1 && lines[k - 1].trim() === "") k--;
    indent = lines[i].match(/^(\s*)-/)[1];
    const a = i, b = k;
    if (!found && find(key => fieldAt(a, b, key)?.v ?? "")) found = [a, b];
    last = k;
    i = j;
  }
  if (op.add) {
    if (found) return null;
    const entries = Object.entries(op.add).filter(([, v]) => v != null && v !== "");
    lines.splice(last, 0, ...entries.map(([key, v], n) => `${indent}${n ? "  " : "- "}${key}: ${yv(v)}`));
    return lines.join("\n");
  }
  if (!found) return null;
  let [a, b] = found;
  if (op.remove) { lines.splice(a, b - a); return lines.join("\n"); }
  for (const [key, v] of Object.entries(op.set)) {
    const f = fieldAt(a, b, key);
    if (v == null || v === "") { if (f && f.n !== a) { lines.splice(f.n, 1); b--; } }
    else if (f) lines[f.n] = lines[f.n].replace(/^(\s*(?:-\s+)?[A-Za-z_]+:).*$/, (m, pre) => pre + " " + yv(v));
    else { lines.splice(b, 0, `${indent}  ${key}: ${yv(v)}`); b++; }
  }
  return lines.join("\n");
};
const saveFile = async (path, fn, fail) => {
  let ok = false;
  try {
    const f = app.vault.getAbstractFileByPath(path);
    const edit = text => { const t = fn(text); ok = t != null; return t ?? text; };
    if (f && typeof app.vault.process === "function") await app.vault.process(f, edit);
    else if (f) { const t = edit(await app.vault.read(f)); if (ok) await app.vault.modify(f, t); }
  } catch (e) { ok = false; console.error(e); }
  if (!ok && fail && typeof Notice === "function") new Notice(fail);
  return ok;
};
const FAIL_Q = "השינוי לא נשמר בקובץ בחנים. אפשר להגיד ל LifeGuard לעדכן אותו.";
const sameQ = q => get => get("course") === String(q.course) && get("item") === String(q.item);
const press = (el, fn) => { el.onclick = e => { e.preventDefault(); e.stopPropagation(); fn(); }; };
const btn = (parent, cls, text, aria) => { const b = parent.createEl("button", {cls, text}); if (aria) b.setAttribute("aria-label", aria); return b; };

// ---------- הנתונים: עותק מקומי, כדי ששינוי יופיע מיד, עוד לפני ש Dataview מרענן ----------
const all = (quizPage?.quizzes ?? []).filter(q => q && q.course && q.item != null).map(q => ({...q}));

const build = () => all.map(q => {
  const opens = asDate(q.opens), closes = asDate(q.closes);
  const days = closes ? Math.floor(closes.startOf("day").diff(today, "days").days) : null;
  const done = q.status === "בוצע", past = !!closes && closes < now;
  const urg = days == null ? "soon" : days <= 2 ? "urgent" : days <= 5 ? "soon" : "ok";
  return {q, opens, closes, days, done, past, urg, name: label(q.item), short: SHORT[q.course] ?? q.course,
    // מה שעוד לפניך: לא בוצע, והמועד שלו עוד לא עבר (או שעוד אין לו מועד)
    upcoming: !done && !past,
    canMark: !done && !past && q.kind !== "בוחן בכיתה" && q.kind !== "מבחן" && (!opens || opens <= now)};
});

const SORTS = [["date", "מועד"], ["course", "קורס"], ["kind", "סוג"]];
const COLS = ["קורס", "בוחן", "סוג", "נפתח", "מועד", "נשאר", ""];
let st = {course: "", sort: ["date", 1]};
try { const s = JSON.parse(localStorage.getItem(STORE)); if (s) st = {course: typeof s.course === "string" ? s.course : "", sort: Array.isArray(s.sort) ? s.sort : ["date", 1]}; } catch (e) {}
const keep = () => { try { localStorage.setItem(STORE, JSON.stringify(st)); } catch (e) {} };
// טיוטת עריכה פתוחה שורדת רענון של Dataview
const draft = (window.__hwQuizDraft = window.__hwQuizDraft ?? {edit: null});
const keyOf = q => q.course + "|" + q.item;

const fmt = (parent, d) => { parent.createSpan({cls: "hw-day", text: DAY[d.weekday]}); parent.appendText(d.toFormat("dd.MM, HH:mm")); };
const left = d => d === 0 ? "היום" : d === 1 ? "מחר" : d === 2 ? "יומיים" : d + " ימים";
const sortVal = {date: x => (x.closes ?? x.opens)?.toMillis() ?? null, course: x => COURSES.indexOf(x.q.course), kind: x => KINDS.indexOf(x.q.kind)};
const cmp = ([key, dir]) => (a, b) => {
  const va = sortVal[key](a), vb = sortVal[key](b);
  if (va == null || vb == null) return va == null && vb == null ? 0 : va == null ? 1 : -1;
  const d = (va - vb) * dir;
  if (d || key === "date") return d;
  return ((sortVal.date(a) ?? Infinity) - (sortVal.date(b) ?? Infinity)) || 0;
};

// "עשיתי": לחיצה ראשונה מבקשת אישור, לחיצה שנייה בתוך 4 שניות שומרת
const doneButton = (td, x) => {
  const b = btn(td, "hw-btn", "עשיתי", "סימון " + x.short + ", " + x.name + " כבוצע");
  let armed = null;
  const reset = () => { armed = null; b.disabled = false; b.textContent = "עשיתי"; b.classList.remove("confirm"); };
  press(b, async () => {
    if (!armed) { b.textContent = "לאשר?"; b.classList.add("confirm"); armed = setTimeout(reset, 4000); return; }
    clearTimeout(armed);
    b.disabled = true;
    b.textContent = "שומר";
    if (await saveFile(QPATH, t => editList(t, "quizzes", sameQ(x.q), {set: {status: "בוצע"}}), FAIL_Q)) { x.q.status = "בוצע"; render(); }
    else reset();
  });
};

// ---------- טופס הוספה ועריכה ----------
const blank = () => ({course: st.course || COURSES[0], kind: "בוחן בכיתה", item: "", opens: "", closes: "", url: "", note: "", status: "פתוח", typed: false});
function editor(parent, x) {
  const q = x?.q;
  const v = draft.edit.v ?? (draft.edit.v = q ? {course: q.course, kind: KINDS.includes(q.kind) ? q.kind : "מודל", item: label(q.item), opens: iso(q.opens), closes: iso(q.closes),
    url: q.url ? String(q.url) : "", note: q.note ? String(q.note) : "", status: q.status === "בוצע" ? "בוצע" : "פתוח", typed: true} : blank());
  const box = parent.createDiv({cls: "hw-editor"});
  box.createDiv({cls: "hw-editor-title", text: q ? `עריכה: ${SHORT[q.course] ?? q.course}, ${label(q.item)}` : "בוחן או מבחן חדש"});
  const grid = box.createDiv({cls: "hw-editor-grid"});
  const field = (text, el, wide) => { const l = grid.createEl("label", {cls: "hw-field" + (wide ? " wide" : "")}); l.createSpan({text}); l.appendChild(el); return el; };
  const select = (opts, val) => { const s = document.createElement("select"); s.className = "dropdown"; for (const [k, t] of opts) s.createEl("option", {value: k, text: t}); s.value = val; return s; };
  const input = (type, val, cls, ph) => { const i = document.createElement("input"); i.type = type; i.value = val ?? ""; i.className = "hw-input " + (cls ?? ""); if (ph) i.placeholder = ph; return i; };
  const fCourse = field("קורס", select(COURSES.map(c => [c, SHORT[c]]), v.course));
  const fKind = field("סוג", select(KINDS.map(k => [k, k]), v.kind));
  const fName = field("שם", input("text", v.item, "wide", "בוחן כיתה 2"));
  const fOpens = field("נפתח", input("datetime-local", v.opens, "date"));
  const fCloses = field("מועד או סגירה", input("datetime-local", v.closes, "date"));
  const fStatus = q ? field("מצב", select([["פתוח", "פתוח"], ["בוצע", "בוצע"]], v.status)) : null;
  const fUrl = field("קישור במודל", input("url", v.url, "wide url", "https://..."), true);
  const fNote = field("הערה", input("text", v.note, "wide", "חומר, משך, מה להכין"), true);
  const sync = () => Object.assign(v, {course: fCourse.value, kind: fKind.value, item: fName.value, opens: fOpens.value, closes: fCloses.value,
    url: fUrl.value, note: fNote.value, status: fStatus?.value ?? "פתוח"});
  // בהוספה השם מוצע לפי הקורס והסוג, עד שמקלידים שם אחר
  const suggest = () => { if (!v.typed) fName.value = nextName(fCourse.value, fKind.value); sync(); };
  if (!q && !v.item) suggest();
  fName.oninput = () => { v.typed = true; fName.removeAttribute("aria-invalid"); sync(); };
  fCourse.onchange = fKind.onchange = suggest;
  for (const el of [fOpens, fCloses, fUrl, fNote, fStatus]) if (el) el.oninput = el.onchange = () => { el.removeAttribute("aria-invalid"); msg.textContent = ""; sync(); };
  const btns = box.createDiv({cls: "hw-editor-btns"});
  const ok = btn(btns, "hw-btn confirm", q ? "שמור שינויים" : "הוסף");
  const cancel = btn(btns, "hw-btn", "ביטול");
  const msg = btns.createSpan({cls: "hw-sub"});
  const close = () => { draft.edit = null; render(); };
  const bad = (el, text) => { el.setAttribute("aria-invalid", "true"); msg.textContent = text; el.focus(); };
  const commit = async () => {
    sync();
    const item = v.item.trim();
    if (!item) return bad(fName, "חסר שם");
    if (all.some(o => o !== q && o.course === v.course && label(o.item) === item)) return bad(fName, "כבר יש בקורס הזה פריט בשם הזה");
    if (v.opens && v.closes && v.opens > v.closes) return bad(fCloses, "המועד לפני הפתיחה");
    ok.disabled = true;
    msg.textContent = "שומר";
    const fields = {course: v.course, item, kind: v.kind, opens: v.opens || null, closes: v.closes || null};
    const extra = {url: v.url.trim() || null, note: v.note.trim() || null};
    let saved = false;
    if (q) {
      const set = {...fields, status: v.status, ...extra};
      // מועד שנקבע ביד כבר לא משוער
      if (q.estimated && v.closes !== iso(q.closes)) set.estimated = null;
      saved = await saveFile(QPATH, t => editList(t, "quizzes", sameQ(q), {set}), FAIL_Q);
      if (saved) {
        // שם או קורס שהשתנו: הציון של הפריט (אם יש) עובר איתו
        if (q.course !== v.course || String(q.item) !== item) {
          const gp = dv.page("ציונים")?.file.path;
          if (gp) await saveFile(gp, t => editList(t, "grades", sameQ(q), {set: {course: v.course, item}}));
        }
        Object.assign(q, set);
        for (const k of Object.keys(set)) if (set[k] == null) delete q[k];
      }
    } else {
      const add = {...fields, status: "פתוח", ...extra};
      saved = await saveFile(QPATH, t => editList(t, "quizzes", sameQ({course: v.course, item}), {add}), FAIL_Q);
      if (saved) all.push(Object.fromEntries(Object.entries(add).filter(([, x]) => x != null)));
    }
    if (saved) close();
    else { ok.disabled = false; msg.textContent = ""; }
  };
  if (q) {
    // מחיקה: לחיצה ראשונה מבקשת אישור, לחיצה שנייה בתוך 4 שניות מוחקת
    const del = btn(btns, "hw-btn hw-push", "מחק");
    let armed = null;
    press(del, async () => {
      if (!armed) { del.textContent = "למחוק לגמרי?"; del.className = "hw-btn danger hw-push"; armed = setTimeout(() => { armed = null; del.textContent = "מחק"; del.className = "hw-btn hw-push"; }, 4000); return; }
      clearTimeout(armed);
      del.disabled = true;
      if (await saveFile(QPATH, t => editList(t, "quizzes", sameQ(q), {remove: true}), FAIL_Q)) { all.splice(all.indexOf(q), 1); close(); }
      else del.disabled = false;
    });
  }
  press(ok, commit);
  press(cancel, close);
  box.addEventListener("keydown", e => {
    e.stopPropagation();
    if (e.key === "Enter" && e.target.tagName === "INPUT") { e.preventDefault(); commit(); }
    else if (e.key === "Escape") { e.preventDefault(); close(); }
  });
  const focus = draft.edit.focus === "closes" ? fCloses : fName;
  draft.edit.focus = null;
  setTimeout(() => focus.focus(), 0);
}
const openEditor = (key, focus) => { draft.edit = {key, v: null, focus}; render(); };

// ---------- הלוח ----------
function render() {
  root.empty();
  const rows = build();
  if (draft.edit && draft.edit.key !== "new" && !rows.some(x => x.upcoming && keyOf(x.q) === draft.edit.key)) draft.edit = null;
  // שורת כלים: קורס, מיון, והוספה
  const bar = root.createDiv({cls: "hw-sort"});
  bar.createSpan({cls: "hw-sort-label", text: "קורס:"});
  const present = COURSES.filter(c => rows.some(x => x.upcoming && x.q.course === c));
  if (st.course && !present.includes(st.course)) st.course = "";
  for (const [c, text] of [["", "הכול"]].concat(present.map(c => [c, SHORT[c]]))) {
    const b = bar.createEl("button", {text});
    b.setAttribute("aria-pressed", String(st.course === c));
    if (st.course === c) b.addClass("active");
    b.onclick = () => { st.course = c; keep(); render(); };
  }
  bar.createSpan({cls: "hw-sep"});
  bar.createSpan({cls: "hw-sort-label", text: "מיון:"});
  const sort = st.sort;
  for (const [k, text] of SORTS) {
    const on = sort[0] === k;
    const b = bar.createEl("button", {text: text + (on ? (sort[1] > 0 ? " ↑" : " ↓") : "")});
    if (on) b.addClass("active");
    b.onclick = () => { st.sort = on ? [k, -sort[1]] : [k, 1]; keep(); render(); };
  }
  press(btn(bar, "hw-btn confirm hw-push", "הוסף בוחן או מבחן"), () => openEditor("new"));
  if (draft.edit?.key === "new") editor(root, null);

  const list = rows.filter(x => x.upcoming && (!st.course || x.q.course === st.course)).sort(cmp(sort));
  if (!list.length) {
    root.createEl("p", {cls: "hw-sub", text: "אין בחנים או מבחנים קרובים" + (st.course ? " בקורס הזה." : ".")});
  } else {
    const cols = COLS;
    const tbl = root.createEl("table", {cls: "hw-table"});
    const hr = tbl.createEl("thead").createEl("tr");
    for (const h of cols) hr.createEl("th", {text: h});
    const tb = tbl.createEl("tbody");
    for (const x of list) {
      const tr = tb.createEl("tr");
      for (const c of cols) {
        const td = tr.createEl("td");
        if (c === "נפתח" || c === "מועד" || c === "נשאר") td.addClass("hw-nowrap");
        if (c === "קורס") { td.createSpan({cls: "bar " + x.urg}); td.appendText(x.short); }
        else if (c === "בוחן") {
          const u = quizUrl(x.q);
          if (u) td.createEl("a", {cls: "external-link hw-qname", text: x.name, href: u, attr: {target: "_blank", rel: "noopener", title: x.q.url ? "פתיחת הבוחן במודל" : "פתיחת דף הקורס במודל"}});
          else td.createSpan({cls: "hw-qname", text: x.name});
          if (x.q.note) td.createSpan({cls: "hw-cell-note", text: String(x.q.note)});
        }
        else if (c === "סוג") td.createSpan({cls: "pill status " + (KIND_CLS[x.q.kind] ?? "idle"), text: x.q.kind ?? ""});
        else if (c === "נפתח") { if (x.opens) { if (x.opens > now) fmt(td, x.opens); else td.createSpan({cls: "hw-sub", text: "פתוח"}); } }
        else if (c === "מועד") {
          const b = btn(td, "hw-cellbtn", "", "שינוי המועד של " + x.short + ", " + x.name);
          b.title = "שינוי המועד";
          if (x.closes) { fmt(b, x.closes); if (x.q.estimated) b.createSpan({cls: "hw-sub", text: " (משוער)"}); }
          else b.createSpan({cls: "hw-sub", text: "לקבוע מועד"});
          press(b, () => openEditor(keyOf(x.q), "closes"));
        }
        else if (c === "נשאר") { if (x.days != null) td.createSpan({cls: "pill " + x.urg, text: left(x.days)}); }
        else {
          td.addClass("hw-actions");
          if (x.canMark) doneButton(td, x);
          const e = btn(td, "hw-link", "ערוך", "עריכת " + x.short + ", " + x.name);
          press(e, () => openEditor(keyOf(x.q)));
        }
      }
      if (draft.edit && draft.edit.key === keyOf(x.q)) {
        const er = tb.createEl("tr", {cls: "hw-edit-row"});
        editor(er.createEl("td", {attr: {colspan: String(cols.length)}}), x);
      }
    }
  }
  // בחנים שסומנו כבוצעו ועדיין לא נסגרו במודל, עם אפשרות לבטל סימון שנעשה בטעות
  const marked = rows.filter(x => x.done && x.closes && x.closes >= now && (!st.course || x.q.course === st.course));
  if (marked.length) {
    const line = root.createEl("p", {cls: "hw-note hw-done-line"});
    line.createSpan({text: "בוצעו:"});
    for (const x of marked) {
      const chip = line.createSpan({cls: "hw-chip"});
      chip.createSpan({text: x.short + ", " + x.name});
      const u = btn(chip, "hw-link", "ביטול", "ביטול הסימון של " + x.short + ", " + x.name);
      press(u, async () => { u.disabled = true; if (await saveFile(QPATH, t => editList(t, "quizzes", sameQ(x.q), {set: {status: "פתוח"}}), FAIL_Q)) { x.q.status = "פתוח"; render(); } else u.disabled = false; });
    }
  }
  dv.el("p", "מה שעוד לפניך, מ [[בחנים]]. לחיצה על השם פותחת במודל, ולחיצה על המועד או על \"ערוך\" פותחת עריכה של כל הפרטים. בוחן שעבר או בוצע עובר לטבלה \"הגשות וציונים\", ושם מזינים את הציון.", {cls: "hw-note"});
}
render();
```

## הגשות וציונים

```dataviewjs
// הגשות וציונים: כל מה שהגשת או נבחנת עליו, והציון שקיבלת. סינון ומיון, והזנת ציון ישר בטבלה.
// הציונים ב "ציונים.md", הבחנים ב "בחנים.md". כל שמירה משנה רק את הפריט שנערך, כל שאר הקובץ נשאר כמו שהוא
const SBC = await (async () => { try { return JSON.parse(await app.vault.adapter.read(".lifeguard/config.json")); } catch (e) { return {}; } })();
const SHORT = Object.fromEntries(Object.entries(SBC.courses ?? {}).map(([k, v]) => [k, (v && v.short) || k]));
const COURSES = Object.keys(SHORT);
const MOODLE = Object.fromEntries(Object.entries(SBC.courses ?? {}).filter(([k, v]) => v && v.lms_id).map(([k, v]) => [k, String(v.lms_id)]));
const LMS = SBC.lms ?? {};
const lmsUrl = (tpl, id) => tpl && id ? String(tpl).replace("{id}", encodeURIComponent(id)) : null;
const TYPES = ["מטלה", "בוחן בית", "בוחן בכיתה", "מבחן"];
const TYPE_CLS = {"מטלה": "idle", "בוחן בית": "active", "בוחן בכיתה": "ready", "מבחן": "exam"};
// סוגים שיש להם ציון. בוחני המודל אחרי כל הרצאה הם בונוס לפי השלמה, בלי ציון
const GRADED = new Set(["בוחן בית", "בוחן בכיתה", "מבחן"]);
const ALERTS = ".lifeguard/alerts.json", DONE = ".lifeguard/alerts_done.json", STORE = "hw-grades-view";
const root = dv.container;
root.setAttribute("dir", "rtl");
const now = dv.date("now"), todayIso = dv.date("today").toFormat("yyyy-MM-dd");
const stamp = () => dv.date("now").toFormat("yyyy-MM-dd'T'HH:mm");
const asDate = v => { if (!v) return null; const d = dv.date(v); return d && d.isValid !== false ? d : null; };
const readJ = async p => { try { return JSON.parse(await app.vault.adapter.read(p)); } catch (e) { return null; } };
const norm = s => String(s ?? "").replace(/^\[\[|\]\]$/g, "").split("|")[0].replace(/\.md$/, "");
const gradesUrl = c => lmsUrl(LMS.grades_url, MOODLE[c]) ?? LMS.grades_overview_url ?? lmsUrl(LMS.course_url, MOODLE[c]) ?? "#";
const quizUrl = q => q.url ? String(q.url) : lmsUrl(LMS.course_url, MOODLE[q.course]);

// שמות אחידים: "תרגיל N" או הכותרת בלי שם הקורס, ובחנים בפורמט "בוחן כיתה N"
const nameOf = p => {
  let t = p.title ? String(p.title) : p.hw != null ? "תרגיל " + p.hw : p.file.name;
  for (const s of [...new Set(Object.values(SHORT).concat(Object.keys(SHORT), ["אינפי"]))]) if (t.startsWith(s + ", ")) { t = t.slice(s.length + 2); break; }
  const i = t.indexOf(": ");
  return i < 0 ? {main: t, sub: ""} : {main: t.slice(0, i), sub: t.slice(i + 2)};
};
const label = item => {
  const s = String(item ?? "").trim();
  let m;
  if ((m = s.match(/^Quiz\s*-\s*lecture\s*(\d+)$/i))) return "בוחן הרצאה " + m[1];
  if ((m = s.match(/^בוחן (\d+)\s*\(שבוע \d+\)$/))) return "בוחן כיתה " + m[1];
  if (/^Midterm$/i.test(s)) return "מבחן אמצע";
  if ((m = s.match(/^Final Exam\s*(.*)$/i))) return ("מבחן סופי " + m[1]).trim();
  return s;
};
const typeOfName = n => /^מבחן/.test(n) ? "מבחן" : /^בוחן בית/.test(n) ? "בוחן בית" : /^בוחן/.test(n) ? "בוחן בכיתה" : "מטלה";

// ---------- כתיבה לרשימה בראש הקובץ: פריט אחד משתנה, נוסף או נמחק ----------
const yv = v => typeof v === "number" || typeof v === "boolean" ? String(v)
  : /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?$/.test(v) || /^https?:\/\/[^\s#"']+$/.test(v) ? v
  : /^[A-Za-z֐-׿][A-Za-z0-9֐-׿ _.()+-]*$/.test(v) && !/\s$/.test(v) && !/^(true|false|null|yes|no|on|off|y|n)$/i.test(v) ? v
  : JSON.stringify(v);
// find(get) בוחר את הפריט (get(key) נותן את הערך של שדה), ו op הוא {set: {שדה: ערך או null}}, {add: {...}} או {remove: true}
const editList = (text, listKey, find, op) => {
  const lines = text.split("\n");
  if (lines[0].trim() !== "---") return null;
  let end = lines.findIndex((l, n) => n > 0 && l.trim() === "---");
  if (end < 0) return null;
  let head = lines.findIndex((l, n) => n > 0 && n < end && new RegExp("^" + listKey + ":\\s*(\\[\\s*\\])?\\s*$").test(l));
  if (head < 0) {
    if (!op.add || lines.some((l, n) => n > 0 && n < end && l.startsWith(listKey + ":"))) return null;
    lines.splice(end, 0, listKey + ":");
    head = end++;
  } else lines[head] = listKey + ":";
  const inList = n => n < end && (/^\s+\S/.test(lines[n]) || lines[n].trim() === "");
  const isItem = n => /^\s*-\s/.test(lines[n]);
  const unq = v => { v = v.trim(); if (/^".*"$/.test(v)) { try { return JSON.parse(v); } catch (e) {} } return v.replace(/^'(.*)'$/, "$1"); };
  const fieldAt = (a, b, key) => {
    for (let n = a; n < b; n++) {
      const m = lines[n].match(/^\s*(?:-\s+)?([A-Za-z_]+):\s*(.*)$/);
      if (m && m[1] === key) return {n, v: unq(m[2])};
    }
    return null;
  };
  let i = head + 1, last = head + 1, indent = "  ", found = null;
  while (inList(i)) {
    if (!isItem(i)) { i++; continue; }
    let j = i + 1;
    while (inList(j) && !isItem(j)) j++;
    let k = j;
    while (k > i + 1 && lines[k - 1].trim() === "") k--;
    indent = lines[i].match(/^(\s*)-/)[1];
    const a = i, b = k;
    if (!found && find(key => fieldAt(a, b, key)?.v ?? "")) found = [a, b];
    last = k;
    i = j;
  }
  if (op.add) {
    if (found) return null;
    const entries = Object.entries(op.add).filter(([, v]) => v != null && v !== "");
    lines.splice(last, 0, ...entries.map(([key, v], n) => `${indent}${n ? "  " : "- "}${key}: ${yv(v)}`));
    return lines.join("\n");
  }
  if (!found) return null;
  let [a, b] = found;
  if (op.remove) { lines.splice(a, b - a); return lines.join("\n"); }
  for (const [key, v] of Object.entries(op.set)) {
    const f = fieldAt(a, b, key);
    if (v == null || v === "") { if (f && f.n !== a) { lines.splice(f.n, 1); b--; } }
    else if (f) lines[f.n] = lines[f.n].replace(/^(\s*(?:-\s+)?[A-Za-z_]+:).*$/, (m, pre) => pre + " " + yv(v));
    else { lines.splice(b, 0, `${indent}  ${key}: ${yv(v)}`); b++; }
  }
  return lines.join("\n");
};
const saveFile = async (path, fn, fail) => {
  let ok = false;
  try {
    const f = app.vault.getAbstractFileByPath(path);
    const edit = text => { const t = fn(text); ok = t != null; return t ?? text; };
    if (f && typeof app.vault.process === "function") await app.vault.process(f, edit);
    else if (f) { const t = edit(await app.vault.read(f)); if (ok) await app.vault.modify(f, t); }
  } catch (e) { ok = false; console.error(e); }
  if (!ok && fail && typeof Notice === "function") new Notice(fail);
  return ok;
};
const FAIL_G = "הציון לא נשמר בקובץ ציונים. אפשר להגיד ל LifeGuard להוסיף אותו.";
const same = (course, item) => get => get("course") === String(course) && get("item") === String(item);
// התראת "פורסם ציון" נסגרת ברגע שהציון נרשם
const closeAsks = async ids => {
  if (!ids.length) return;
  try {
    const d = (await readJ(DONE)) ?? {};
    d.done = d.done ?? {};
    for (const id of ids) d.done[id] = stamp();
    await app.vault.adapter.write(DONE, JSON.stringify(d, null, 1));
  } catch (e) { console.error(e); }
};
// "95" הוא 95 מתוך 100 (או מתוך המקסימום הקיים), ו "18/20" הוא 18 מתוך 20
const parseGrade = (s, oldMax) => {
  const m = String(s).trim().replace(/,/g, ".").match(/^(\d+(?:\.\d+)?)\s*(?:\/\s*(\d+(?:\.\d+)?))?$/);
  if (!m) return null;
  const grade = Number(m[1]), max = m[2] != null ? Number(m[2]) : Number(oldMax ?? 100);
  return max > 0 && grade <= max * 1.5 ? {grade, max} : null;
};
const pctOf = g => 100 * Number(g.grade) / Number(g.max ?? 100);
const gradeCls = p => p >= 85 ? "ok" : p >= 70 ? "soon" : "urgent";
const press = (el, fn) => { el.onclick = e => { e.preventDefault(); e.stopPropagation(); fn(e); }; };
const btn = (parent, cls, text, aria) => { const b = parent.createEl("button", {cls, text}); if (aria) b.setAttribute("aria-label", aria); return b; };

// ---------- הנתונים: עותק מקומי, כדי ששינוי יופיע מיד, עוד לפני ש Dataview מרענן ----------
const gradePage = dv.page("ציונים"), quizPage = dv.page("בחנים");
const GPATH = gradePage?.file.path ?? "ציונים.md", QPATH = quizPage?.file.path ?? "בחנים.md";
const grades = (gradePage?.grades ?? []).filter(g => g && g.course && g.item != null).map(g => ({...g}));
const quizzes = (quizPage?.quizzes ?? []).filter(q => q && q.course && q.item != null).map(q => ({...q}));
const doneMap = (await readJ(DONE))?.done ?? {};
const asks = new Set(((await readJ(ALERTS))?.alerts ?? []).filter(a => a.kind === "gradeask" && a.state === "open" && !doneMap[a.id]).map(a => a.id));
const askIds = (course, ...names) => names.filter(n => n != null && n !== "").map(n => `gradeask:${course}:${n}`).filter(id => asks.has(id));
// מטלות שהוגשו (בלי קריאות)
const notes = dv.pages('#homework and -"Templates"').where(p => p.status == "הוגש" && p.type != "reading").array();

function build() {
  const rows = [], used = new Set();
  const has = g => g && g.grade != null;
  for (const p of notes) {
    const path = p.file.path.replace(/\.md$/, "");
    const g = grades.find(x => has(x) && ((x.note && (norm(x.note) === path || norm(x.note) === p.file.name)) || (x.course === p.course && String(x.item) === p.file.name)));
    if (g) used.add(g);
    const nm = nameOf(p);
    rows.push({type: "מטלה", course: p.course, item: g ? String(g.item) : p.file.name, name: nm.main, sub: nm.sub, path: p.file.path, note: `[[${path}]]`,
      due: asDate(p.due), handed: asDate(p.submitted), g, ask: g ? [] : askIds(p.course, p.file.name)});
  }
  // בחנים ומבחנים שבוצעו או שהמועד שלהם עבר, ואלה שכבר יש להם ציון
  for (const q of quizzes) {
    const g = grades.find(x => has(x) && x.course === q.course && String(x.item) === String(q.item));
    const ask = g ? [] : askIds(q.course, q.item, q.moodle);
    const closes = asDate(q.closes);
    if (!g && !ask.length && !(GRADED.has(q.kind) && (q.status === "בוצע" || (closes && closes < now)))) continue;
    if (g) used.add(g);
    rows.push({type: TYPES.includes(q.kind) ? q.kind : typeOfName(label(q.item)), course: q.course, item: String(q.item), name: label(q.item), sub: "", url: quizUrl(q), q,
      due: closes, handed: null, g, ask});
  }
  // ציון בלי מטלה ובלי בוחן ברשימה
  for (const g of grades.filter(x => has(x) && !used.has(x))) {
    const name = label(g.item);
    rows.push({type: typeOfName(name), course: g.course, item: String(g.item), name, sub: "", path: g.note ? norm(g.note) + ".md" : null, due: null, handed: asDate(g.date), g, ask: []});
  }
  // ציון שפורסם (לפי מייל) לפריט שאין לו עדיין שורה
  for (const id of asks) {
    if (rows.some(r => r.ask.includes(id))) continue;
    const [, course, ...rest] = id.split(":");
    const name = rest.join(":");
    const q = quizzes.find(x => x.course === course && (String(x.item) === name || String(x.moodle ?? "") === name));
    const item = q ? String(q.item) : name;
    if (rows.some(r => r.course === course && r.item === item && r.g)) continue;
    rows.push({type: q?.kind ?? typeOfName(label(item)), course, item, name: label(item), sub: "", url: q ? quizUrl(q) : null, q, due: q ? asDate(q.closes) : null, handed: null, g: null, ask: [id]});
  }
  for (const r of rows) {
    r.short = SHORT[r.course] ?? r.course;
    r.when = r.handed ?? r.due ?? asDate(r.g?.date);
    r.pct = r.g ? pctOf(r.g) : null;
  }
  return rows;
}

// ---------- תצוגה: קורס, מה להציג ומיון. נשמר בין פתיחות ----------
const SHOWS = [["all", "הכול", () => true], ["missing", "בלי ציון", r => !r.g], ["graded", "עם ציון", r => !!r.g]];
const SORTS = [["date", "תאריך", -1], ["grade", "ציון", 1], ["course", "קורס", 1], ["type", "סוג", 1]];
let st = {course: "", show: "all", sort: ["date", -1]};
try { const s = JSON.parse(localStorage.getItem(STORE)); if (s && typeof s === "object") st = {...st, ...s}; } catch (e) {}
if (!SHOWS.some(s => s[0] === st.show)) st.show = "all";
if (!Array.isArray(st.sort) || !SORTS.some(s => s[0] === st.sort[0])) st.sort = ["date", -1];
const keep = () => { try { localStorage.setItem(STORE, JSON.stringify(st)); } catch (e) {} };
// ציון: בסדר עולה קודם מה שעוד בלי ציון ואז מהנמוך לגבוה, ובסדר יורד מהגבוה לנמוך ומה שבלי ציון בסוף
const sortVal = {
  date: r => r.when?.toMillis() ?? -Infinity,
  grade: r => r.pct ?? -Infinity,
  course: r => COURSES.indexOf(r.course),
  type: r => TYPES.indexOf(r.type),
};
const cmp = ([key, dir]) => (a, b) => {
  const va = sortVal[key](a), vb = sortVal[key](b);
  const d = va === vb ? 0 : (va > vb ? 1 : -1) * dir;
  return d || ((b.when?.toMillis() ?? 0) - (a.when?.toMillis() ?? 0));
};

// ---------- תא הציון: הכפתור "הזן ציון" או הציון עצמו. Enter שומר, Esc מבטל, ושדה ריק בציון קיים מוחק אותו ----------
const gradeCell = (td, r) => {
  const wrap = td.createSpan({cls: "hw-grade"});
  const show = () => {
    wrap.empty();
    if (r.g) press(btn(wrap, "pill " + gradeCls(r.pct), `${r.g.grade}/${r.g.max ?? 100}`, `עריכת הציון של ${r.short}, ${r.name}`), edit);
    else press(btn(wrap, "hw-btn" + (r.ask.length ? " confirm" : ""), "הזן ציון", "הזנת ציון ל " + r.short + ", " + r.name), edit);
  };
  const edit = () => {
    wrap.empty();
    const inp = wrap.createEl("input", {cls: "hw-input", attr: {type: "text", inputmode: "decimal", placeholder: "ציון", "aria-label": "הציון של " + r.name + ", למשל 95 או 18/20"}});
    inp.value = r.g ? (Number(r.g.max ?? 100) === 100 ? String(r.g.grade) : `${r.g.grade}/${r.g.max}`) : "";
    const ok = wrap.createEl("button");
    const look = () => { const del = !!r.g && !inp.value.trim(); ok.className = "hw-btn " + (del ? "danger" : "confirm"); ok.textContent = del ? "מחק" : "שמור"; };
    const commit = async () => {
      if (r.g && !inp.value.trim()) {
        ok.disabled = inp.disabled = true;
        if (await saveFile(GPATH, t => editList(t, "grades", same(r.course, r.g.item), {remove: true}), FAIL_G)) grades.splice(grades.indexOf(r.g), 1);
        return render();
      }
      const v = parseGrade(inp.value, r.g?.max);
      if (!v) { inp.setAttribute("aria-invalid", "true"); inp.title = "ציון כמו 95, או 18/20"; return inp.focus(); }
      ok.disabled = inp.disabled = true;
      const set = r.g ? {grade: v.grade, max: v.max, source: "הלוח"} : {grade: v.grade, max: v.max, date: todayIso, source: "הלוח"};
      const add = {course: r.course, item: r.item, ...set, note: r.path && r.type === "מטלה" ? r.note : null};
      const m = same(r.course, r.item);
      if (await saveFile(GPATH, t => editList(t, "grades", m, {set}) ?? editList(t, "grades", m, {add}), FAIL_G)) {
        if (r.g) Object.assign(r.g, v);
        else { const g = grades.find(x => x.course === r.course && String(x.item) === r.item); if (g) Object.assign(g, set); else grades.push(Object.fromEntries(Object.entries(add).filter(([, x]) => x != null))); }
        // הציון נרשם: הסימון יורד וההתראה "פורסם ציון" נסגרת
        await closeAsks(r.ask);
        r.ask.forEach(id => asks.delete(id));
        // ויש ציון, אז הבוחן כבר בוצע
        if (r.q && r.q.status !== "בוצע" && await saveFile(QPATH, t => editList(t, "quizzes", same(r.course, r.q.item), {set: {status: "בוצע"}}))) r.q.status = "בוצע";
      }
      render();
    };
    inp.oninput = () => { inp.removeAttribute("aria-invalid"); look(); };
    inp.onkeydown = e => { e.stopPropagation(); if (e.key === "Enter") { e.preventDefault(); commit(); } else if (e.key === "Escape") { e.preventDefault(); show(); } };
    press(ok, commit);
    look();
    inp.focus();
    inp.select();
  };
  show();
};

const margin = (td, r) => {
  if (r.type !== "מטלה" || !r.path) return;
  if (!r.handed) return td.createSpan({cls: "hw-sub", text: "חסר תאריך הגשה"});
  if (!r.due) return;
  const d = Math.round(r.due.startOf("day").diff(r.handed.startOf("day"), "days").days);
  if (d > 0) td.createSpan({cls: "pill ok", text: d === 1 ? "יום לפני" : d === 2 ? "יומיים לפני" : d + " ימים לפני"});
  else if (d === 0) td.createSpan({cls: "pill soon", text: "ביום האחרון"});
  else td.createSpan({cls: "pill late", text: "איחור " + (-d === 1 ? "של יום" : -d === 2 ? "של יומיים" : "של " + (-d) + " ימים")});
};

// ---------- הלוח ----------
function render() {
  root.empty();
  const rows = build();
  if (!rows.length) { root.createEl("p", {cls: "hw-sub", text: "עוד אין הגשות או ציונים."}); return note(); }
  // ממוצע לכל קורס, משוקלל כשלכל הציונים של הקורס יש משקל
  const by = {};
  for (const r of rows.filter(r => r.g)) (by[r.course] ??= []).push(r);
  if (Object.keys(by).length) {
    const strip = root.createDiv({cls: "hw-strip compact"});
    for (const c of COURSES.filter(c => by[c]).concat(Object.keys(by).filter(c => !COURSES.includes(c)))) {
      const rs = by[c];
      const w = rs.every(r => r.g.weight != null) ? rs.reduce((s, r) => s + Number(r.g.weight), 0) : 0;
      const avg = w > 0 ? rs.reduce((s, r) => s + r.pct * Number(r.g.weight), 0) / w : rs.reduce((s, r) => s + r.pct, 0) / rs.length;
      const a = Math.round(avg * 10) / 10;
      const t = strip.createDiv({cls: "hw-tile " + gradeCls(a)});
      t.createDiv({cls: "hw-tile-label", text: SHORT[c] ?? c});
      t.createDiv({cls: "hw-tile-num", text: String(a)});
      t.createDiv({cls: "hw-tile-sub", text: rs.length === 1 ? "ציון אחד" : (w > 0 ? "ממוצע משוקלל, " : "ממוצע, ") + rs.length + " ציונים"});
    }
  }
  // שורה 1: קורס
  const bar1 = root.createDiv({cls: "hw-sort"});
  bar1.createSpan({cls: "hw-sort-label", text: "קורס:"});
  const present = COURSES.filter(c => rows.some(r => r.course === c));
  if (st.course && !present.includes(st.course)) st.course = "";
  for (const [c, text] of [["", "הכול"]].concat(present.map(c => [c, SHORT[c]]))) {
    const b = bar1.createEl("button", {text});
    b.setAttribute("aria-pressed", String(st.course === c));
    if (st.course === c) b.addClass("active");
    b.onclick = () => { st.course = c; keep(); render(); };
  }
  // שורה 2: מה להציג, ומיון
  const inCourse = rows.filter(r => !st.course || r.course === st.course);
  const bar2 = root.createDiv({cls: "hw-sort"});
  bar2.createSpan({cls: "hw-sort-label", text: "הצג:"});
  for (const [s, text, p] of SHOWS) {
    const n = inCourse.filter(p).length;
    const b = bar2.createEl("button", {text: `${text} (${n})`});
    b.setAttribute("aria-pressed", String(st.show === s));
    if (st.show === s) b.addClass("active");
    b.onclick = () => { st.show = s; keep(); render(); };
  }
  bar2.createSpan({cls: "hw-sep"});
  bar2.createSpan({cls: "hw-sort-label", text: "מיון:"});
  for (const [k, text, first] of SORTS) {
    const on = st.sort[0] === k;
    const b = bar2.createEl("button", {text: text + (on ? (st.sort[1] > 0 ? " ↑" : " ↓") : "")});
    if (on) b.addClass("active");
    b.title = k === "grade" ? "↑: קודם מה שעוד בלי ציון, ואז מהנמוך לגבוה. ↓: מהגבוה לנמוך" : "";
    b.onclick = () => { st.sort = on ? [k, -st.sort[1]] : [k, first]; keep(); render(); };
  }

  const pred = SHOWS.find(s => s[0] === st.show)[2];
  // ציון שפורסם ועוד לא נרשם תמיד למעלה
  const list = inCourse.filter(pred).sort((a, b) => (b.ask.length && !b.g ? 1 : 0) - (a.ask.length && !a.g ? 1 : 0) || cmp(st.sort)(a, b));
  if (!list.length) root.createEl("p", {cls: "hw-sub", text: st.show === "missing" ? "לכל מה שהגשת כבר יש ציון." : "אין כאן פריטים."});
  else {
    const hasW = grades.some(g => g.weight != null);
    const cols = ["קורס", "פריט", "סוג", "מועד", "הוגש", "מרווח", "ציון"].concat(hasW ? ["משקל"] : []);
    const tbl = root.createEl("table", {cls: "hw-table"});
    const hr = tbl.createEl("thead").createEl("tr");
    for (const h of cols) hr.createEl("th", {text: h});
    const tb = tbl.createEl("tbody");
    for (const r of list) {
      const tr = tb.createEl("tr");
      for (const c of cols) {
        const td = tr.createEl("td");
        if (c === "קורס") td.appendText(r.short);
        else if (c === "פריט") {
          if (r.path) {
            const a = td.createEl("a", {cls: "internal-link", text: r.name, href: r.path, attr: {"data-href": r.path}});
            press(a, e => app.workspace.openLinkText(r.path, "", !!(e.metaKey || e.ctrlKey)));
          } else if (r.url) td.createEl("a", {cls: "external-link hw-qname", text: r.name, href: r.url, attr: {target: "_blank", rel: "noopener", title: "פתיחה במודל"}});
          else td.createSpan({cls: "hw-qname", text: r.name});
          // הגיע מייל שהציון פורסם: לבדוק במודל ולהזין אותו
          if (r.ask.length && !r.g) td.createEl("a", {cls: "pill urgent hw-flag", text: "פורסם ציון, לבדוק במודל", href: gradesUrl(r.course), attr: {target: "_blank", rel: "noopener", title: "פתיחת דף הציונים של הקורס במודל"}});
          if (r.sub) td.createSpan({cls: "hw-cell-note", text: r.sub});
        }
        else if (c === "סוג") td.createSpan({cls: "pill status " + (TYPE_CLS[r.type] ?? "idle"), text: r.type});
        else if (c === "מועד") { td.addClass("hw-nowrap"); if (r.due) td.appendText(r.due.toFormat("dd.MM, HH:mm")); }
        else if (c === "הוגש") { td.addClass("hw-nowrap"); if (r.handed) td.appendText(r.handed.toFormat("dd.MM")); }
        else if (c === "מרווח") margin(td, r);
        else if (c === "ציון") { td.addClass("hw-nowrap"); gradeCell(td, r); }
        else if (c === "משקל") { if (r.g?.weight != null) td.appendText(r.g.weight + "%"); }
      }
    }
  }
  note();
}
function note() {
  dv.el("p", "כל מה שהגשת או נבחנת עליו, מ [[ציונים]]. קיבלת ציון? לוחצים על \"הזן ציון\" בשורה, מקלידים 95 או 18/20, ו Enter. לחיצה על ציון קיים עורכת אותו, ושדה ריק מוחק. \"פורסם ציון, לבדוק במודל\" מופיע כשהגיע מייל שהציון פורסם, ונעלם כשמזינים אותו.", {cls: "hw-note"});
}
render();
```

<p class="hw-sync">סנכרון אוטומטי אחרון: עוד לא רץ</p>
