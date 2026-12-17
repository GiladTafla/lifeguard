"""Build or refresh the course hub file "<Semester>/<Course>/<Course>.md" for every course.
The hub links every note and source file of the course, so it is the course's central node in the graph.
Safe to run every time: everything is regenerated except the text under "## הערות", which is kept."""
import os, re, glob, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
try:
    with open(os.path.join(ROOT, ".lifeguard", "config.json"), encoding="utf-8") as _f:
        _COURSES = json.load(_f).get("courses", {}) or {}
except Exception:
    _COURSES = {}
NAMES = {k: (v or {}).get("title") or k for k, v in _COURSES.items()}
SHORT = {k: (v or {}).get("short") or k for k, v in _COURSES.items()}
FLAT = {"homework", "reading", "summary", "formula-sheet", "course-summary", "progress", "course-policy", "hub", "GEM"}
CUMUL = {"סיכום הקורס.md", "דף נוסחאות ומשפטים.md", "סיכום קריאות.md"}
SKIP_DIRS = ("/HW", " code", "/zips", "/Inbox")

def fm_tags(path):
    t = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---", t, re.S)
    if not m: return []
    fm = m.group(1)
    im = re.search(r"^tags:\s*\[(.*?)\]", fm, re.M)
    if im: return [x.strip() for x in im.group(1).split(",") if x.strip()]
    bm = re.search(r"^tags:\s*\n((?:[ \t]*-[^\n]*\n?)+)", fm + "\n", re.M)
    return [l.strip()[1:].strip() for l in bm.group(1).strip().split("\n")] if bm else []

def link(path, alias=None):
    p = path[:-3] if path.endswith(".md") else path
    return f"[[{p}|{alias or os.path.basename(p)}]]"

def num(s):
    m = re.search(r"(\d+)", os.path.basename(s)); return int(m.group(1)) if m else 999

def files(course, sub, exts=None, md=False):
    out = []
    for f in sorted(glob.glob(f"{course}/{sub}/**/*", recursive=True)):
        if not os.path.isfile(f) or os.path.basename(f).startswith("."): continue
        if any(s in f[len(course):] for s in SKIP_DIRS) and sub != "Homework": continue
        if md != f.endswith(".md"): continue
        out.append(f)
    return out

def build(course):
    folder = os.path.basename(course)
    hub = f"{course}/{folder}.md"
    notes = [f for f in glob.glob(f"{course}/**/*.md", recursive=True) if f != hub]
    tags, count = [], {}
    for f in notes:
        for t in fm_tags(f):
            if t not in tags: tags.append(t)
            count[t] = count.get(t, 0) + 1
    cands = [t for t in tags if not t.startswith("topic/") and t not in FLAT]
    ctag = max(cands, key=lambda t: count[t]) if cands else re.sub(r"\W+", "-", folder.lower()).strip("-")
    topics = sorted(t for t in tags if t.startswith("topic/"))
    name = NAMES.get(folder, folder)
    keep = ""
    if os.path.exists(hub):
        old = open(hub, encoding="utf-8").read()
        m = re.search(r"\n## הערות\n(.*)$", old, re.S)
        if m: keep = m.group(1).strip("\n")
    L = []
    L += ["---", f"course: {folder}", "type: hub", "aliases:", f"  - \"{name}\"", f"  - \"{SHORT.get(folder, folder)}\"",
          "tags:", "  - hub", f"  - {ctag}"] + [f"  - {t}" for t in topics] + ["---", "",
          f"**{name}, קובץ הקורס**", "",
          "‏קובץ אב שנבנה אוטומטית מתוכן התיקייה. כל קובץ של הקורס מקושר מכאן. הערות אישיות כותבים בסעיף \"הערות\" בסוף, והן נשמרות.", ""]
    summ = [f for f in files(course, "Summaries", md=True) if os.path.basename(f) in CUMUL]
    order = {"סיכום הקורס.md": 0, "דף נוסחאות ומשפטים.md": 1, "סיכום קריאות.md": 2}
    if summ:
        L += ["## סיכומים מצטברים"] + [f"- {link(f, os.path.basename(f)[:-3])}" for f in sorted(summ, key=lambda f: order[os.path.basename(f)])] + [""]
    lec = sorted([f for f in files(course, "Summaries", md=True) if "/Readings/" not in f and os.path.basename(f) not in CUMUL], key=num)
    if lec:
        L += ["## סיכומי הרצאות"] + [f"- {link(f)}" for f in lec] + [""]
    rd = sorted(files(course, "Summaries/Readings", md=True), key=num)
    if rd:
        L += ["## סיכומי קריאות"] + [f"- {link(f)}" for f in rd] + [""]
    hw = sorted(files(course, "Homework", md=True), key=lambda f: (("Reading" in f), num(f)))
    if hw:
        L += ["## מטלות וקריאות", "```dataview",
              "TABLE WITHOUT ID file.link AS \"קובץ\", due AS \"מועד\", status AS \"סטטוס\", progress + \"%\" AS \"התקדמות\"",
              f"FROM \"{course}/Homework\"", "WHERE status AND status != \"הוגש\"", "SORT due ASC", "```", ""]
        L += [f"- {link(f)}" for f in hw] + [""]
    prog = files(course, "Notes", md=True)
    if prog:
        L += ["## התקדמות והערות"] + [f"- {link(f, os.path.basename(f)[:-3])}" for f in prog] + [""]
    for sub, title in [("Course Info", "מידע על הקורס"), ("Lectures", "קבצי הרצאות"), ("Recitations", "תרגולים"), ("Reading", "חומרי קריאה"), ("Homework", "דפי מטלות")]:
        fs = [f for f in files(course, sub) if not (sub == "Homework" and " code" in f)]
        if sub == "Homework": fs = [f for f in fs if f.lower().endswith(".pdf")]
        if fs:
            L += [f"## {title}"] + [f"- {link(f, os.path.relpath(f, course + '/' + sub))}" for f in fs] + [""]
    if topics:
        L += ["## נושאים"] + [" ".join("#" + t for t in topics)] + [""]
    L += ["## הערות", keep, ""]
    new = "\n".join(L).rstrip("\n") + "\n"
    old = open(hub, encoding="utf-8").read() if os.path.exists(hub) else None
    if new != old:
        open(hub, "w", encoding="utf-8").write(new)
        print(("updated " if old else "created ") + hub)
    # make the course summary point up to the hub
    cs = f"{course}/Summaries/סיכום הקורס.md"
    if os.path.exists(cs):
        t = open(cs, encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n", t, re.S)
        if m and not re.search(r"^up:", m.group(1), re.M):
            t = "---\n" + m.group(1) + f"\nup: \"{link(hub, SHORT.get(folder, folder) + ', קובץ הקורס')}\"\n---\n" + t[m.end():]
            open(cs, "w", encoding="utf-8").write(t)
            print("up added " + cs)

for sem in sorted(glob.glob("Semester */")):
    for course in sorted(glob.glob(sem + "*/")):
        course = course.rstrip("/")
        if os.path.basename(course).startswith("_"): continue
        if not any(os.path.isdir(f"{course}/{s}") for s in ("Summaries", "Lectures", "Homework", "Course Info")): continue
        build(course)
