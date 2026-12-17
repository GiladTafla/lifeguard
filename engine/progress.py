#!/usr/bin/env python3
"""Compute `progress` (0-100) for every homework note, write it to frontmatter,
and move status from "לא התחלתי" to "בעבודה" once work has clearly started.

Progress rules:
  * status מוכן להגשה / הוגש -> 100
  * programming note with a "<note name> code/" folder containing test_*.py ->
    share of the provided tests that pass (the tests are run on the student's code)
  * checklist note (reading notes, code notes without tests) -> checked / all items
  * written note -> answered units / all units (each "###" section, and each
    "## שאלה" block without "###" sections counts as one unit)
  * handwritten note (a "<note name> template.pdf" exists, the student solves it in GoodNotes) ->
    template pages with his writing / all template pages, read from his export "<note name>.pdf"

Valid submission: for a course with "valid_submission" in config.json, the note also
gets `problems: <solved>/<all>` and `valid: true|false`. A problem counts as solved only when every one of
its answer units is answered; valid is true when solved >= min_share_of_problems * all problems. The
dashboard paints the progress bar green when valid is true.
"""
import re, glob, os, shutil, sys, subprocess, datetime, json, hashlib, zipfile, tempfile

root = sys.argv[1] if len(sys.argv) > 1 else "."
NOT_STARTED, IN_WORK = "לא התחלתי", "בעבודה"

# Test results are remembered per code folder and reused while no .py file in it has changed,
# so the tests run again only after the student edits his code (or the tests change).
CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "progress_cache.json")
try:
    with open(CACHE_PATH, encoding="utf-8") as _f:
        CACHE = json.load(_f)
except Exception:
    CACHE = {}
CACHE_DIRTY = False


def backup_path(p):
    """Cloud runs (the device shell, a home folder like rcw-...): $HOME/<name>.bak as before.
    On the Mac (local tasks, sandboxed): ~/.lifeguard-backups/<date>/, the only place outside the vault they may write."""
    home = os.path.expanduser("~")
    if re.match(r"^[A-Za-z]+-[0-9A-Za-z]{12,}$", os.path.basename(home.rstrip("/"))):
        return os.path.join(home, os.path.basename(p) + ".bak")
    d = os.path.join(home, ".lifeguard-backups", datetime.date.today().isoformat())
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, os.path.basename(p) + "." + datetime.datetime.now().strftime("%H%M%S") + ".bak")


def code_signature(code_dir):
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(code_dir, "*.py"))):
        st = os.stat(f)
        h.update(f"{os.path.basename(f)}|{st.st_size}|{st.st_mtime_ns}\n".encode())
    return h.hexdigest()


def run_tests(code_dir):
    """Run every test_*.py in code_dir; return (passed, total) or None. Cached while the code is unchanged."""
    global CACHE_DIRTY
    key = os.path.relpath(code_dir, root)
    sig = code_signature(code_dir)
    hit = CACHE.get(key)
    if hit and hit.get("sig") == sig:
        return tuple(hit["result"]) if hit.get("result") else None
    result = _run_tests(code_dir)
    CACHE.setdefault(key, {}).update({"sig": sig, "result": list(result) if result else None})
    CACHE_DIRTY = True
    return result


def _run_tests(code_dir):
    tests = sorted(glob.glob(os.path.join(code_dir, "test_*.py")))
    if not tests:
        return None
    passed = total = 0
    for t in tests:
        try:
            r = subprocess.run([sys.executable, "-B", os.path.basename(t)], cwd=code_dir,
                               capture_output=True, text=True, timeout=180)
            out = r.stdout
        except subprocess.TimeoutExpired as e:
            out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        p = len(re.findall(r"^\s*PASS\b", out, re.M))
        f = len(re.findall(r"^\s*FAIL\b", out, re.M))
        m = re.search(r"(\d+) of (\d+) tests passed", out)
        if m and int(m.group(2)) >= p + f:
            p, tot = int(m.group(1)), int(m.group(2))
        else:
            tot = p + f
        passed, total = passed + p, total + tot
    return (passed, total) if total else None


def _norm(b):
    """File text without line-ending and trailing-space differences."""
    b = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return b"\n".join(line.rstrip() for line in b.split(b"\n")).strip()


def _text_hash(path):
    with open(path, "rb") as fh:
        return hashlib.sha1(_norm(fh.read())).hexdigest()


def code_started(code_dir, hw_dir, stem):
    """True once the student changed a code file.

    The first time a code folder is seen, the text of its non-test .py files is remembered (in the
    cache file) as the starting point. From then on "started" means: a file's text differs from that
    starting point, or there is a new file. File times and the assignment zip no longer matter then,
    so unpacking the zip again, or deleting it, changes nothing."""
    global CACHE_DIRTY
    mine = {os.path.basename(f): f for f in glob.glob(os.path.join(code_dir, "*.py"))
            if not os.path.basename(f).startswith("test_")}
    entry = CACHE.setdefault(os.path.relpath(code_dir, root), {})
    base = entry.get("base")
    if isinstance(base, dict):
        for name, f in mine.items():
            try:
                if base.get(name) != _text_hash(f):
                    return True
            except OSError:
                pass
        return False
    started = _started_first_look(code_dir, hw_dir, stem)
    try:
        entry["base"] = {name: _text_hash(f) for name, f in mine.items()}
        CACHE_DIRTY = True
    except OSError:
        pass
    return started


def _started_first_look(code_dir, hw_dir, stem):
    """Decision for a code folder that has no remembered starting point yet.

    A file that came inside the assignment zip counts when its text differs from the copy in the zip.
    Any other non-test .py file counts when it was modified after the assignment was published."""
    zips = glob.glob(os.path.join(code_dir, "*.zip"))
    starters = {}
    for z in zips:
        try:
            with zipfile.ZipFile(z) as zf:
                for n in zf.namelist():
                    b = os.path.basename(n)
                    if b.endswith(".py") and not b.startswith("._"):
                        starters.setdefault(b, []).append(_norm(zf.read(n)))
        except Exception:
            continue
    refs = glob.glob(os.path.join(hw_dir, f"{stem} assignment*.pdf")) + zips
    published = min(os.path.getmtime(r) for r in refs) if refs else None
    for f in glob.glob(os.path.join(code_dir, "*.py")):
        b = os.path.basename(f)
        if b.startswith("test_"):
            continue
        if b in starters:
            try:
                with open(f, "rb") as fh:
                    if _norm(fh.read()) not in starters[b]:
                        return True
            except OSError:
                pass
            continue
        if published is not None and os.path.getmtime(f) > published + 60:
            return True
    return False


def answer_units(body):
    """Answer units of a written note: every "###" section, plus every "## שאלה" block
    that has no "###" sections of its own (a question without sub-parts counts as one unit)."""
    parts = re.split(r"^(##\s.*)$", body, flags=re.M)
    units = re.split(r"^###\s.*$", parts[0], flags=re.M)[1:]
    for h, c in zip(parts[1::2], parts[2::2]):
        subs = re.split(r"^###\s.*$", c, flags=re.M)[1:]
        if subs:
            units += subs
        elif re.match(r"^##\s+שאלה", h):
            units.append(c)
    return units


# ---- handwritten homework: solved by hand in GoodNotes on a template ----
# The template "HW<N> <L> template.pdf" has one page per answer unit (section). the student exports his
# notebook back into the same folder ("HW<N> <L>.pdf"). Every exported page is matched, in order, to a
# template page by the template's printed text (handwriting only adds ink, it never removes the printed
# text); a page that matches no template page is a page he added and belongs to the unit before it.
# A unit is answered when its page or one of its added pages carries ink. Needs only pdftoppm and pdfinfo.
# GoodNotes can move the page by a few pixels on export, so every comparison searches a small shift,
# and pages are paired with an ordered alignment (match, added page, missing template page), so one
# page that matches badly (for example a template rebuilt after he imported it) does not break the rest.
HW_DPI = 60
INK_MIN = 30          # pen pixels (at 60 dpi) that count as writing on a page
SHIFT_DY, SHIFT_DX = 6, 2   # shift window in pixels (at 60 dpi): down/up, then left/right
ADD_COST, SKIP_COST = 0.5, 0.6   # alignment cost of a page he added / a template page missing from the export
ADD_FIRST_COST = 1.0  # a page he added before the first template page (rare: the first export page is unit 1)
HW_ALGO = 'v3'        # part of the cache key: bump when the method changes


def _pgm_pages(pdf, size=None):
    d = tempfile.mkdtemp(prefix='sbhw')
    cmd = ['pdftoppm', '-r', str(HW_DPI), '-gray']
    if size:
        cmd += ['-scale-to-x', str(size[0]), '-scale-to-y', str(size[1])]
    subprocess.run(cmd + [pdf, os.path.join(d, 'p')], capture_output=True)
    pages = []
    for f in sorted(glob.glob(os.path.join(d, 'p-*.pgm'))):
        data = open(f, 'rb').read()
        parts = data.split(maxsplit=4)        # P5 width height maxval pixels
        w, h = int(parts[1]), int(parts[2])
        pages.append((w, h, parts[4][-w * h:]))
    shutil.rmtree(d, ignore_errors=True)
    return pages


def _producer(pdf):
    try:
        out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return ''
    m = re.search(r'^Producer:\s*(.*)$', out, re.M)
    return m.group(1) if m else ''


def handwritten_files(note):
    """(template, export) for a note solved on a GoodNotes template, else None."""
    d, stem = os.path.dirname(note), os.path.splitext(os.path.basename(note))[0]
    course = os.path.relpath(note, root).split(os.sep)[1]
    ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hwtpl', course, stem + ' template.pdf')
    tpl = ref if os.path.exists(ref) else os.path.join(d, stem + ' template.pdf')
    if not os.path.exists(tpl):
        return None
    cands = []
    for f in glob.glob(os.path.join(d, glob.escape(stem) + '*.pdf')):
        b = os.path.basename(f)[len(stem):].lower()
        if re.search(r'assignment|solution|submission|submmision', b) or os.path.abspath(f) == os.path.abspath(tpl):
            continue
        if re.search(r'reportlab|xdvipdfmx|xetex|pdftex', _producer(f), re.I):
            continue                     # a template we built, not his export
        cands.append(f)
    # GoodNotes Auto Backup: the iPad backs every notebook up as a PDF to OneDrive, named as in
    # GoodNotes ("<stem> template.pdf" for the notebook he writes in), under "<course>/...". The newest of that and his
    # manual export counts, so progress is seen without exporting by hand.
    bdir = os.path.expanduser(GN_BACKUP) if GN_BACKUP else None
    for f in (glob.glob(os.path.join(bdir, glob.escape(course), '**', glob.escape(stem) + '*.pdf'), recursive=True) if bdir else []):
        b = os.path.basename(f)[len(stem):].lower()
        if re.search(r'assignment|solution|submission|submmision', b):
            continue
        cands.append(f)
    if not cands:
        return tpl, None
    return tpl, max(cands, key=os.path.getmtime)


def handwritten_progress(note):
    """(answered units, all units, answered flag per unit) from the GoodNotes export, or None when the note has no template."""
    global CACHE_DIRTY
    files = handwritten_files(note)
    if not files:
        return None
    tpl, exp = files
    if exp is None:
        try:
            out = subprocess.run(['pdfinfo', tpl], capture_output=True, text=True, timeout=30).stdout
            pages = int(re.search(r'^Pages:\s*(\d+)', out, re.M).group(1))
            return (0, pages, [False] * pages)
        except Exception:
            return None
    key = 'hw:' + os.path.relpath(note, root)
    sig = HW_ALGO + '|%s|%d|%d|%s|%d' % (os.path.basename(exp), os.path.getsize(exp), os.path.getmtime(exp), tpl, os.path.getmtime(tpl))
    hit = CACHE.get(key)
    if hit and hit.get('sig') == sig:
        return tuple(hit['result'])
    tp = _pgm_pages(tpl)
    if not tp:
        return None
    w, h = tp[0][0], tp[0][1]
    ep = _pgm_pages(exp, (w, h))
    n = w * h
    TEXT = bytes(1 if v < 170 else 0 for v in range(256))    # printed text of the template
    WHITE = bytes(1 if v > 225 else 0 for v in range(256))
    LIGHT = bytes(1 if v > 200 else 0 for v in range(256))   # paper and grid
    DARK = bytes(1 if v < 120 else 0 for v in range(256))    # pen
    # one byte per pixel inside a big integer, so masks combine with & and shift by whole pixels
    as_int = lambda px, table: int.from_bytes(px.translate(table), 'big') if len(px) == n else 0
    count = (lambda m: m.bit_count()) if hasattr(int, 'bit_count') else (lambda m: bin(m).count('1'))
    t_text = [as_int(px, TEXT) for _, _, px in tp]
    n_text = [max(1, count(m)) for m in t_text]
    t_free = []
    for _, _, px in tp:                     # paper away from the printed text (eroded by two pixels)
        m = as_int(px, LIGHT)
        for _ in range(2):
            m = m & (m << 8) & (m >> 8) & (m << 8 * w) & (m >> 8 * w)
        t_free.append(m)
    e_white = [as_int(px, WHITE) for _, _, px in ep]
    e_dark = [as_int(px, DARK) for _, _, px in ep]

    def move(m, dx, dy):                    # the page moved dx pixels right and dy down
        d = dy * w + dx
        return m >> 8 * d if d > 0 else m << -8 * d

    def miss(e, k):
        """(share of template k's printed text that is blank on export page e, dx, dy) at the best small shift"""
        best = min((count(t_text[k] & move(e_white[e], 0, dy)), 0, dy) for dy in range(-SHIFT_DY, SHIFT_DY + 1))
        best = min([best] + [(count(t_text[k] & move(e_white[e], dx, best[2])), dx, best[2])
                             for dx in range(-SHIFT_DX, SHIFT_DX + 1) if dx])
        return best[0] / n_text[k], best[1], best[2]

    # ordered alignment of export pages to template pages (like an edit distance)
    nE, nT = len(ep), len(tp)
    cost = [[miss(e, k) for k in range(nT)] for e in range(nE)]
    D = [[float('inf')] * (nT + 1) for _ in range(nE + 1)]
    B = [[None] * (nT + 1) for _ in range(nE + 1)]
    D[0][0] = 0.0
    for i in range(nE + 1):
        for j in range(nT + 1):
            opts = []
            if i and j:
                opts.append((D[i - 1][j - 1] + cost[i - 1][j - 1][0], 'm'))
            if i:
                opts.append((D[i - 1][j] + (ADD_COST if j else ADD_FIRST_COST), 'a'))
            if j:
                opts.append((D[i][j - 1] + SKIP_COST, 's'))
            if opts:
                D[i][j], B[i][j] = min(opts)
    steps, i, j = [], nE, nT
    while i or j:
        op = B[i][j]
        if op == 'm':
            steps.append(('m', i - 1, j - 1)); i, j = i - 1, j - 1
        elif op == 'a':
            steps.append(('a', i - 1, j - 1)); i -= 1      # belongs to the unit before it (j - 1)
        else:
            j -= 1
    answered = [False] * nT
    for op, e, k in reversed(steps):
        if op == 'm':
            _, dx, dy = cost[e][k]
            if count(t_free[k] & move(e_dark[e], dx, dy)) >= INK_MIN:
                answered[k] = True
        elif k >= 0 and count(e_dark[e]) >= INK_MIN:   # a page he added
            answered[k] = True
    result = (sum(answered), len(tp), answered)
    CACHE[key] = {'sig': sig, 'result': [result[0], result[1], answered]}
    CACHE_DIRTY = True
    return result

try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8") as _f:
        _cfg = json.load(_f)
        COURSES = _cfg.get("courses", {})
except Exception:
    _cfg, COURSES = {}, {}
GN_BACKUP = _cfg.get("goodnotes_backup") or ''


def problem_labels(note, body, n_units):
    """The problem each answer unit belongs to, in order, or None when that is not known.
    From the template spec (".lifeguard/hwtpl/<course>/<note name>.json", "pages": [[problem, unit], ...]),
    else from the note's "## שאלה" blocks (the same units answer_units counts)."""
    stem = os.path.splitext(os.path.basename(note))[0]
    course = os.path.relpath(note, root).split(os.sep)[1]
    spec = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hwtpl", course, stem + ".json")
    try:
        with open(spec, encoding="utf-8") as f:
            pages = json.load(f)["pages"]
        if len(pages) == n_units:
            return [str(pg[0]) for pg in pages]
    except Exception:
        pass
    parts = re.split(r"^(##\s.*)$", body, flags=re.M)
    labels = ["(%d)" % i for i in range(len(re.split(r"^###\s.*$", parts[0], flags=re.M)) - 1)]
    for h, c in zip(parts[1::2], parts[2::2]):
        subs = re.split(r"^###\s.*$", c, flags=re.M)[1:]
        if subs:
            labels += [h.strip()] * len(subs)
        elif re.match(r"^##\s+שאלה", h):
            labels.append(h.strip())
    return labels if labels and len(labels) == n_units else None


def validity(course, flags, labels):
    """(solved problems, all problems, valid) under the course rule, or None."""
    rule = COURSES.get(course, {}).get("valid_submission") or {}
    share = rule.get("min_share_of_problems")
    if share is None or not flags or not labels or len(flags) != len(labels):
        return None
    probs = {}
    for f, l in zip(flags, labels):
        probs.setdefault(l, []).append(bool(f))
    solved = sum(all(v) for v in probs.values())
    return solved, len(probs), solved >= share * len(probs)


def set_key(fm, key, value):
    if re.search(r"^%s:" % key, fm, re.M):
        return re.sub(r"^%s:.*$" % key, "%s: %s" % (key, value), fm, flags=re.M)
    return fm + "\n%s: %s" % (key, value)


for p in sorted(glob.glob(os.path.join(root, "Semester */*/Homework/**/*.md"), recursive=True)):
    s = open(p, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n", s, re.S)
    if not m or "homework" not in m.group(1):
        continue
    fm, body = m.group(1), s[m.end():]
    status = (re.search(r"^status:\s*(.*)$", fm, re.M) or [None, ""])[1].strip()
    # AI declaration section (top or bottom of the note) is not an answer
    body = re.sub(r"^## הצהרת שימוש ב AI.*?(?=^---\s*$|^## |\Z)", "", body, flags=re.M | re.S)
    tasks = re.findall(r"^\s*- \[( |x|X)\]", body, re.M)
    secs = answer_units(body) if re.search(r"^###\s", body, re.M) else []
    hw_dir = os.path.dirname(p)
    stem = os.path.splitext(os.path.basename(p))[0]
    code_dir = os.path.join(hw_dir, f"{stem} code")
    has_code = os.path.isdir(code_dir)
    tested = None
    started = False
    flags = None          # answered flag per answer unit, when known
    hand = None

    if status in ("מוכן להגשה", "הוגש"):
        prog = 100
    else:
        if has_code:
            tested = run_tests(code_dir)
            started = code_started(code_dir, hw_dir, stem)
        hand = handwritten_progress(p) if not has_code else None
        if hand:
            prog = round(100 * hand[0] / hand[1]) if hand[1] else 0
            started = hand[0] > 0
            flags = hand[2]
        elif tested:
            prog = round(100 * tested[0] / tested[1])
        elif tasks:
            prog = round(100 * sum(t.lower() == "x" for t in tasks) / len(tasks))
        elif secs:
            flags = []
            for sec in secs:
                sec = re.split(r"^(##\s|---\s*$)", sec, flags=re.M)[0]
                # question text quoted in callouts / blockquotes is not an answer
                sec = re.sub(r"^\s*>.*$", "", sec, flags=re.M)
                flags.append(bool(re.sub(r"\s", "", sec)))
            prog = round(100 * sum(flags) / len(secs))
        else:
            prog = 0

    nfm = fm
    if re.search(r"^progress:", nfm, re.M):
        nfm = re.sub(r"^progress:.*$", f"progress: {prog}", nfm, flags=re.M)
    else:
        nfm += f"\nprogress: {prog}"
    if status not in ("מוכן להגשה", "הוגש"):
        course = os.path.relpath(p, root).split(os.sep)[1]
        val = validity(course, flags, problem_labels(p, body, len(flags))) if flags else None
        if val:
            nfm = set_key(nfm, "problems", f"{val[0]}/{val[1]}")
            nfm = set_key(nfm, "valid", "true" if val[2] else "false")
        else:                                   # no rule or not measurable: no stale fields
            nfm = re.sub(r"\n(problems|valid):.*$", "", nfm, flags=re.M)
    # which answer units are done and which one is in progress (the student, 11.12.2026: the study blocks follow
    # his real progress; the rule lives in replan.py, the same one the replan uses)
    up = None
    try:            # handwritten pages, or one unit per question of effort_q (typed homework, finished by ticks)
        from replan import units_progress
        up = units_progress(p, flags=flags if hand else None, status=status)
    except Exception:
        up = None
    if up:
        # ticked sections count too (replan.units_progress merges them), so the progress share follows them
        share = round(100 * len(up["done"]) / len(up["units"])) if up["units"] else 0
        if share > prog:
            prog = share
            nfm = re.sub(r"^progress:.*$", f"progress: {prog}", nfm, flags=re.M)
        nfm = set_key(nfm, "done", "[%s]" % ", ".join(up["done"]))
        if up["doing"]:
            nfm = set_key(nfm, "doing", up["doing"])
        else:
            nfm = re.sub(r"\ndoing:.*$", "", nfm, flags=re.M)
    # hours left: the estimate shrinks as the work moves on (the dashboard shows it)
    em = re.search(r"^effort_hours:\s*([0-9.]+)\s*$", nfm, re.M)
    if em:
        try:
            left = 0 if status in ("מוכן להגשה", "הוגש") else round(float(em.group(1)) * (100 - prog) / 100 * 2) / 2
            nfm = set_key(nfm, "effort_left", ("%g" % left))
        except ValueError:
            pass
    if tested:
        line = f"tests: {tested[0]}/{tested[1]}"
        nfm = re.sub(r"^tests:.*$", line, nfm, flags=re.M) if re.search(r"^tests:", nfm, re.M) else nfm + "\n" + line
    # automatic status change, forward only: לא התחלתי -> בעבודה
    # A code note with tests moves only when the student edited a code file: untouched starter code
    # usually passes some of the provided tests, and that is not a sign that he started.
    new_status = status
    if status == NOT_STARTED and (started or (prog > 0 and not tested)):
        new_status = IN_WORK
        nfm = re.sub(r"^status:.*$", f"status: {IN_WORK}", nfm, flags=re.M)
    if status == "הוגש" and not re.search(r"^submitted:", nfm, re.M):
        nfm += "\nsubmitted: " + datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
    if nfm != fm:
        shutil.copy(p, backup_path(p))
        open(p, "w", encoding="utf-8").write("---\n" + nfm + "\n---\n" + s[m.end():])
    flag = f"  STATUS {status} -> {new_status}" if new_status != status else ""
    extra = f"  tests {tested[0]}/{tested[1]}" if tested else ""
    vm = re.search(r"^problems: (\S+)\nvalid: (\w+)", nfm, re.M)
    if vm:
        extra += f"  problems {vm.group(1)} {'valid' if vm.group(2) == 'true' else 'not yet valid'}"
    print(f"{prog:3d}%  {p}{extra}{flag}")

if CACHE_DIRTY:
    try:
        with open(CACHE_PATH, "w", encoding="utf-8") as _f:
            json.dump(CACHE, _f, ensure_ascii=False, indent=1)
    except Exception as e:
        print(f"progress cache not saved: {e}")
