#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LifeGuard weekly planning (module "planning"): study blocks that follow the student's real progress.

Mechanical, 0 tokens: the open work (homework notes with due, effort_hours, effort_q and progress; quizzes and exams
in בחנים.md), the free time (the weekly timetable or the class calendar, busy calendar events, the planning
settings) and the rules below give a draft plan. The AI looks at it, changes it only for a clear reason, and
the student approves the first plan of a week in chat. Sections the student ticks (ticks.json, the dashboard
checkboxes and the chat that checks their work) count as finished at once, so the next blocks move on.

Commands (through lg.py: python3 .lifeguard/lg.py replan <command>):
  need                    is a replan due now? prints the reason or "no"
  busy                    calendar events of the next 8 days on stdin (calendar module), one per line:
                          "start|end|summary|event id|marker" (start YYYY-MM-DDTHH:MM, end HH:MM or full; marker
                          is the "studyblock:<id>" text of the description, or empty)
  draft [--out <file>]    the compact brief and a draft plan (JSON) for the next 7 days
  apply [<file>] [--dry]  validate the plan JSON (stdin or file), write the plan files, print the calendar changes
  ok                      after the calendar changes were made: store the result (event ids on stdin, "block id|event id")
  units "<note>"          done / doing / left units of one homework note
  tick "<note>" <unit>... [--off]   tick (or untick) sections as finished; the note path or its name
The model may only reorder or move blocks and add review blocks; everything a homework block says is
rebuilt here from its units (academic integrity: question and section numbers and minutes only).
"""
import sys, os, re, json, glob, hashlib, subprocess
import datetime as dt

sys.dont_write_bytecode = True
SB = os.environ.get('LG_DIR') or os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SB)
J = os.path.join
PLAN_DIR = J(ROOT, 'תכנון')
STATE = os.environ.get('LG_REPLAN_STATE') or J(SB, 'replan_state.json')
CACHE = J(SB, 'progress_cache.json')
# sections the student ticked: the dashboard checkboxes and the chat where the AI checks their work write here; key = the note name without .md ("HW8 Linear Algebra"), value = list of unit ids ("1a", "2ה")
TICKS = J(SB, 'ticks.json')
RLM = '‏'
READY, DONE = 'מוכן להגשה', 'הוגש'

# ---------------------------------------------------------------- rules (runbook/planning.md), from the settings
def _cfg_file():
    try:
        with open(J(SB, 'config.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _hm(v, d):
    m = re.match(r'^(\d{1,2}):(\d\d)$', str(v or ''))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else d


_DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')          # Python weekday order
PL = dict({'day_start': '08:00', 'day_end': '20:00', 'late_days': [], 'late_start': '10:00', 'days_off': [], 'max_hours': 5,
           'deep_min': 90, 'light_min': 45, 'prefer': 'morning', 'replan': 'daily', 'busy_words': '', 'skip_reading': []},
          **(_cfg_file().get('planning') or {}))
DAY_START, DAY_END = _hm(PL['day_start'], 8 * 60), _hm(PL['day_end'], 20 * 60)
if DAY_END - DAY_START < 120:
    DAY_START, DAY_END = 8 * 60, 20 * 60
DAY_START_BY_WEEKDAY = {_DAYS.index(d): max(DAY_START, _hm(PL['late_start'], 10 * 60)) for d in (PL.get('late_days') or []) if d in _DAYS}
DAYS_OFF = {_DAYS.index(d) for d in (PL.get('days_off') or []) if d in _DAYS}
DEEP = max(50, min(120, int(PL.get('deep_min') or 90)))          # work, a 10 minute break, work
LIGHT = max(20, min(60, int(PL.get('light_min') or 45)))
GAP = 20                                      # minutes between blocks
DEEP_WORK = DEEP - 10
HALF = DEEP_WORK // 2
DEEP_LAST_START = DAY_END - DEEP              # deep work ends by the end of the day
MAX_DEEP, MAX_LIGHT = 3, 6                    # per day
DAY_SOFT = max(60, min(12 * 60, int(float(PL.get('max_hours') or 5) * 60)))   # minutes of blocks a day before work spills only when a deadline forces it
PREFER = PL.get('prefer') or 'morning'
CLASS_BEFORE, CLASS_AFTER = 60, 45            # travel and settling around a day of classes
EVENT_PAD = 30                                # around other calendar events
LONG_CLASS_DAY = 240                          # minutes of classes after which only light blocks
_bw = [w.strip() for w in re.split(r'[,،]', str(PL.get('busy_words') or '')) if w.strip()]
SHIFT_RE = re.compile('|'.join(re.escape(w) for w in _bw), re.I) if _bw else re.compile(r'(?!x)x')   # heavy events (work shifts): light blocks only
NIGHT_SHIFT_FROM = 19 * 60                    # a heavy event that starts at 19:00 or later, or ends after midnight: nothing that day or the next morning
NO_READING_COURSES = set(PL.get('skip_reading') or [])
HORIZON_DAYS = 7
RATE_LIMIT_H, QUIET_FROM, QUIET_TO = 3, 23, 7
BEHIND_GRACE = 60                             # minutes after a block ends before it counts as behind
QUIZ_PREP_MIN = {'בוחן בכיתה': 210, 'מבחן': 540}        # in class quiz 3 to 4 h, midterm 8 to 10 h
COLOR = '9'


def load_sb():
    sys.path.insert(0, SB)
    import lg  # noqa
    return lg


def now():
    try:
        m = sys.modules.get('lg') or (sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'cmd_gate') else None)
        return (m or load_sb()).now().replace(tzinfo=None)
    except Exception:
        return dt.datetime.now()


def jload(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return d


def jsave(p, obj):
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def rel(p):
    return os.path.relpath(p, ROOT)


def hm(m):
    return '%02d:%02d' % (m // 60, m % 60)


def tomin(s):
    h, m = str(s).strip().strip('"').split(':')[:2]
    return int(h) * 60 + int(m)


def pdate(s):
    try:
        return dt.date.fromisoformat(str(s).strip().strip('"')[:10])
    except Exception:
        return None


def pdt(s):
    try:
        return dt.datetime.fromisoformat(str(s).strip().strip('"')[:16])
    except Exception:
        return None


# ---------------------------------------------------------------- a small YAML subset (no PyYAML on the Mac)
def _scalar(v):
    v = v.strip()
    if not v:
        return ''
    if v[0] == '"':
        try:
            return json.loads(v)
        except Exception:
            return v.strip('"')
    if v[0] == "'" and v.endswith("'"):
        return v[1:-1].replace("''", "'")
    if v[0] == '{' and v.endswith('}'):
        out = {}
        for part in _split_flow(v[1:-1]):
            if ':' in part:
                k, x = part.split(':', 1)
                out[_scalar(k)] = _scalar(x)
        return out
    if v[0] == '[' and v.endswith(']'):
        return [_scalar(x) for x in _split_flow(v[1:-1]) if x.strip()]
    if re.fullmatch(r'-?\d+', v):
        return int(v)
    if re.fullmatch(r'-?\d+\.\d+', v):
        return float(v)
    if v in ('true', 'false'):
        return v == 'true'
    if v in ('null', '~'):
        return None
    return v


def _split_flow(s):
    parts, depth, cur, q = [], 0, '', None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
            continue
        if ch in '"\'':
            q = ch
        elif ch in '[{':
            depth += 1
        elif ch in ']}':
            depth -= 1
        elif ch == ',' and depth == 0:
            parts.append(cur)
            cur = ''
            continue
        cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def yaml_load(text):
    lines = [l.rstrip('\n') for l in text.split('\n') if l.strip() and not l.lstrip().startswith('#')]
    pos = [0]

    def ind(l):
        return len(l) - len(l.lstrip(' '))

    def node(level):
        if pos[0] >= len(lines):
            return None
        if lines[pos[0]].lstrip().startswith('- ') or lines[pos[0]].strip() == '-':
            return seq(ind(lines[pos[0]]))
        return mapping(ind(lines[pos[0]]))

    def mapping(level, first=None):
        out = {}
        while pos[0] < len(lines) or first is not None:
            if first is not None:
                l, first = first, None
            else:
                l = lines[pos[0]]
                if ind(l) != level or l.lstrip().startswith('- '):
                    break
                pos[0] += 1
            m = re.match(r'^\s*([^:]+?):(?:\s+(.*)|\s*)$', l)
            if not m:
                continue
            k, v = m.group(1).strip().strip('"'), (m.group(2) or '').strip()
            if v and v not in ('|', '>'):
                out[k] = _scalar(v)
            elif pos[0] < len(lines) and (ind(lines[pos[0]]) > level or
                                          (ind(lines[pos[0]]) == level and lines[pos[0]].lstrip().startswith('- '))):
                out[k] = node(ind(lines[pos[0]]))
            else:
                out[k] = None
        return out

    def seq(level):
        out = []
        while pos[0] < len(lines):
            l = lines[pos[0]]
            if ind(l) != level or not (l.lstrip().startswith('- ') or l.strip() == '-'):
                break
            pos[0] += 1
            content = l.lstrip()[2:]
            if re.match(r'^[A-Za-z_][\w]*:(\s|$)', content):
                out.append(mapping(level + 2, first=' ' * (level + 2) + content))
            else:
                out.append(_scalar(content))
        return out

    return mapping(0) if lines else {}


def split_note(text):
    m = re.match(r'^---\n(.*?)\n---\n?', text, re.S)
    if not m:
        return None, text, ''
    return m.group(1), text[m.end():], m.group(0)


def q(s):
    return json.dumps('' if s is None else str(s), ensure_ascii=False)


BLOCK_ORDER = ['id', 'date', 'start', 'end', 'course', 'kind', 'title', 'goal', 'energy', 'target', 'units', 'prep', 'steps',
               'check', 'event', 'status', 'actual', 'done_note', 'pinned', 'auto', 'reason']


def emit_block(b):
    out = []
    keys = [k for k in BLOCK_ORDER if k in b] + [k for k in b if k not in BLOCK_ORDER]
    for i, k in enumerate(keys):
        v = b[k]
        pre = '  - ' if i == 0 else '    '
        if v is None or v == '' and k not in ('course',):
            if k in ('course',):
                out.append(pre + 'course: ""')
            continue
        if k == 'id' and re.fullmatch(r'[\w-]+', str(v)):
            out.append(pre + 'id: %s' % v)
        elif k == 'date':
            out.append(pre + 'date: %s' % v)
        elif k in ('actual',) and isinstance(v, (int, float)):
            out.append(pre + '%s: %s' % (k, v))
        elif k in ('pinned', 'auto') and isinstance(v, bool):
            out.append(pre + '%s: %s' % (k, 'true' if v else 'false'))
        elif k == 'units' and isinstance(v, list):
            out.append(pre + 'units: [%s]' % ', '.join(q(x) for x in v))
        elif k == 'steps' and isinstance(v, list):
            out.append(pre + 'steps:')
            out += ['      - ' + q(s) for s in v]
        elif k == 'prep' and isinstance(v, list):
            out.append(pre + 'prep:')
            for p in v:
                if isinstance(p, dict):
                    ks = list(p.keys())
                    out.append('      - %s: %s' % (ks[0], q(p[ks[0]])))
                    out += ['        %s: %s' % (kk, q(p[kk])) for kk in ks[1:]]
                else:
                    out.append('      - ' + q(p))
        elif k in ('status', 'kind', 'energy') and isinstance(v, str) and re.fullmatch(r'[֐-׿ ]+', v):
            out.append(pre + '%s: %s' % (k, v))
        else:
            out.append(pre + '%s: %s' % (k, q(v)))
    return out


# ---------------------------------------------------------------- course settings
def cfg():
    return jload(J(SB, 'config.json'), {})


def short(course):
    return (cfg().get('courses', {}).get(course) or {}).get('short', course)


def factors():
    """the student's personal factor per course: real hours against the estimate (lg.py effort)"""
    try:
        m = sys.modules.get('lg') or (sys.modules['__main__'] if hasattr(sys.modules['__main__'], 'effort_factors') else None)
        return {c: f for c, (f, n) in (m or load_sb()).effort_factors().items()}
    except Exception:
        pass
    fm, _, _ = split_note(open(J(PLAN_DIR, 'כיול מאמץ.md'), encoding='utf-8').read()) if os.path.exists(J(PLAN_DIR, 'כיול מאמץ.md')) else (None, '', '')
    try:
        return {k: float(v) for k, v in (yaml_load(fm).get('factors') or {}).items()}
    except Exception:
        return {}


def week_info(d):
    starts = sorted(dt.date.fromisoformat(v['week1']) for v in (cfg().get('semesters') or {}).values()
                    if isinstance(v, dict) and re.match(r'^\d{4}-\d{2}-\d{2}$', str(v.get('week1') or '')))
    past = [w for w in starts if w <= d + dt.timedelta(days=6)]
    w1 = past[-1] if past else (starts[0] if starts else d - dt.timedelta(days=(d.weekday() + 1) % 7))
    n = (d - w1).days // 7 + 1
    frm = w1 + dt.timedelta(days=7 * (n - 1))
    return n, frm, frm + dt.timedelta(days=6)


# ---------------------------------------------------------------- homework units (mechanical, 0 tokens)
def spec_units(note):
    """unit ids and their question, in template page order, from the handwriting template spec, or one per question of effort_q."""
    course = rel(note).split(os.sep)[1]
    stem = os.path.splitext(os.path.basename(note))[0]
    spec = jload(J(SB, 'hwtpl', course, stem + '.json'), None)
    if not spec or not spec.get('pages'):
        try:                                  # typed homework: one unit per question of effort_q, finished by ticks
            fm, _, _ = split_note(open(note, encoding='utf-8').read())
            eq = yaml_load(fm or '').get('effort_q')
        except Exception:
            eq = None
        if isinstance(eq, dict) and eq:
            return [(str(k), str(k)) for k in eq]
        return None
    return [(str(pg[-1]), str(pg[0])) for pg in spec['pages']]


def classify(flags, ids, status):
    """(done ids, doing id or None) by the mechanical rule."""
    if status in (READY, DONE):
        return list(ids), None
    inked = [i for i, f in enumerate(flags) if f]
    if not inked:
        return [], None
    if len(inked) == len(ids):
        return list(ids), None
    last = inked[-1]
    return [ids[i] for i in inked if i < last], ids[last]


def units_progress(note, flags=None, status=None):
    """{'units': [(id, question)], 'done': [...], 'doing': id|None} for a handwritten note, else None."""
    units = spec_units(note)
    if not units:
        return None
    if flags is None:
        hit = jload(CACHE, {}).get('hw:' + rel(note))
        flags = (hit or {}).get('result', [0, 0, []])[2] if hit else []
    if not flags:
        flags = [False] * len(units)         # no export yet
    elif len(flags) != len(units):
        return None                          # template and spec disagree: fall back to the progress share
    if status is None:
        fm, _, _ = split_note(open(note, encoding='utf-8').read())
        status = str(yaml_load(fm or '').get('status', ''))
    ids = [u for u, _ in units]
    done, doing = classify(flags, ids, status)
    t = ticks_for(note)                      # a ticked section is finished even before the backup shows it
    if t:
        done = [u for u in ids if u in t or u in done]
        doing = None if doing in t else doing
    return {'units': units, 'done': done, 'doing': doing}


def tick_key(note):
    return os.path.splitext(os.path.basename(str(note)))[0]


def ticks_for(note):
    d = jload(TICKS, {})
    v = d.get(tick_key(note)) if isinstance(d, dict) else None
    return {str(u) for u in v} if isinstance(v, list) else set()


def ticks_sig():
    d = jload(TICKS, {})
    d = {k: sorted(str(u) for u in v) for k, v in (d.items() if isinstance(d, dict) else []) if isinstance(v, list) and v}
    return hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12] if d else ''


def unit_minutes(units, effort_q, factor):
    per_q = {}
    for u, qq in units:
        per_q.setdefault(qq, []).append(u)
    eq = {str(k): v for k, v in (effort_q or {}).items()}
    out = {}
    for qq, us in per_q.items():
        total = float(eq.get(qq, 0) or 0) * factor
        for u in us:
            out[u] = max(10, int(round(total / len(us)))) if total else 30
    return out


def find_sheet(note):
    d, stem = os.path.dirname(note), os.path.splitext(os.path.basename(note))[0]
    for c in (J(d, stem + ' assignment.pdf'), J(d, stem + ' questions')):
        if os.path.exists(c):
            return c
    return None


def open_work(n0):
    """Every open graded item with a due date after now: remaining units and minutes."""
    fac = factors()
    work = []
    for p in sorted(glob.glob(J(ROOT, 'Semester */*/Homework/**/*.md'), recursive=True)):
        try:
            fm, body, _ = split_note(open(p, encoding='utf-8').read())
        except Exception:
            continue
        if not fm or 'homework' not in fm and 'reading' not in fm:
            continue
        y = yaml_load(fm)
        status = str(y.get('status') or '')
        due = pdt(y.get('due'))
        course = rel(p).split(os.sep)[1]
        if status in (READY, DONE) or not due or due <= n0:
            continue
        if y.get('type') == 'reading' and course in NO_READING_COURSES:
            continue
        stem = os.path.splitext(os.path.basename(p))[0]
        f = fac.get(course, 1.0) or 1.0
        item = {'note': rel(p), 'course': course, 'stem': stem, 'hw': y.get('hw'), 'due': due, 'status': status,
                'type': y.get('type') or 'homework', 'handwritten': False, 'left': [], 'done': [], 'doing': None}
        up = units_progress(p, status=status)
        skip = {str(u) for u in (y.get('skip') or [])} if isinstance(y.get('skip'), list) else set()
        if up:
            mins = unit_minutes(up['units'], y.get('effort_q'), f)
            item.update(handwritten=True, done=up['done'], doing=up['doing'], all=[u for u, _ in up['units']])
            for u, qq in up['units']:
                if u in up['done'] or u in skip:
                    continue
                m = mins[u] if u != up['doing'] else max(10, mins[u] // 2)
                item['left'].append({'u': u, 'q': qq, 'min': m, 'doing': u == up['doing']})
        else:
            hours = y.get('effort_hours')
            if not isinstance(hours, (int, float)):
                item['unknown_effort'] = True
                work.append(item)
                continue
            left = hours * 60 * f * (1 - (float(y.get('progress') or 0) / 100))
            n = 0
            while left > 5:
                n += 1
                m = int(min(40, left))
                item['left'].append({'u': 'part%d' % n, 'q': '', 'min': m, 'doing': False})
                left -= m
        item['left_min'] = sum(x['min'] for x in item['left'])
        work.append(item)
    work.sort(key=lambda w: ((w['due'] - dt.timedelta(minutes=1)).date(), -(w.get('left_min') or 0)))   # same day: the bigger one first
    return work


# ---------------------------------------------------------------- quizzes (בחנים.md)
def quizzes(n0):
    p = J(ROOT, 'בחנים.md')
    if not os.path.exists(p):
        return []
    fm, _, _ = split_note(open(p, encoding='utf-8').read())
    out = []
    for x in (yaml_load(fm or '').get('quizzes') or []):
        if not isinstance(x, dict) or x.get('status') == 'בוצע':
            continue
        when = pdt(x.get('closes'))
        if not when or when <= n0 or when > n0 + dt.timedelta(days=HORIZON_DAYS + 1):
            continue
        out.append({'course': x.get('course'), 'item': x.get('item'), 'kind': x.get('kind'), 'when': when,
                    'prep_hours': x.get('prep_hours'), 'opens': pdt(x.get('opens'))})
    return out


# ---------------------------------------------------------------- plan files
def plan_files():
    return sorted(glob.glob(J(PLAN_DIR, 'Week *.md')))


def read_plan(path):
    text = open(path, encoding='utf-8').read()
    fm, body, _ = split_note(text)
    y = yaml_load(fm or '')
    return y, body, os.path.getmtime(path)


def all_blocks():
    out = []
    for p in plan_files():
        y, _, _ = read_plan(p)
        for b in (y.get('blocks') or []):
            if isinstance(b, dict) and b.get('id'):
                b = dict(b)
                b['_file'] = p
                out.append(b)
    return out


def b_start(b):
    return dt.datetime.combine(pdate(b['date']), dt.time()) + dt.timedelta(minutes=tomin(b['start']))


def b_end(b):
    return dt.datetime.combine(pdate(b['date']), dt.time()) + dt.timedelta(minutes=tomin(b['end']))


STALL_SHARE = 1 / 3                           # share of a block's time after which no writing on its first section means it did not start
STALL_MIN = 20                                # and at least this many minutes (the app runs the gate at most once an hour)


def stalled(b, n0, inked):
    """A homework block whose time is half gone (or over) while its first section has no writing (backup or export)."""
    us = b.get('_units') or []
    if not us or b_start(b) > n0:
        return False
    ln = (b_end(b) - b_start(b)).total_seconds() / 60
    return (n0 - b_start(b)).total_seconds() / 60 >= max(STALL_MIN, ln * STALL_SHARE) and str(us[0]) not in inked


def frozen(b, n0):
    """A block the replan never changes: started or past, marked, pinned, or cancelled."""
    st = str(b.get('status') or '')
    return (b_start(b) <= n0 or (st and st != 'מתוכנן') or b.get('pinned') is True or b.get('kind') == 'משמרת')


# ---------------------------------------------------------------- busy time
def busy_by_day(n0, days, state):
    """{date: [(start, end, label, kind)]} where kind is class, exam, event, shift."""
    out = {d: [] for d in days}
    try:                                      # without the timetable module: the weekly timetable of the settings page
        m = sys.modules.get('lg') or load_sb()
        m.BOARD().weekly_timetable(m.S_SELF)
    except Exception:
        pass
    tt = jload(J(SB, 'timetable.json'), {})
    for e in tt.get('events', []):
        s = pdt(e.get('start'))
        if not s or s.date() not in out or 'מבוטל' in (e.get('title') or ''):
            continue
        if e.get('type') in ('מועדי', 'מועדים') or 'אין לימודים' in (e.get('title') or ''):
            continue
        en = tomin(e.get('end') or '00:00')
        kind = 'exam' if ('מבחן' in (e.get('title') or '') or e.get('type') == 'מבחן') else 'class'
        out[s.date()].append((s.hour * 60 + s.minute, en, e.get('title', ''), kind))
    for e in (state.get('primary') or {}).get('events', []):
        mk = e.get('marker') or ''
        if mk.startswith('studyblock:') or mk.startswith('lifeguard:'):
            continue
        s = pdt(e['start'])
        if not s:
            continue
        en = e.get('end') or ''
        ed = pdt(en) if len(en) > 5 else dt.datetime.combine(s.date(), dt.time()) + dt.timedelta(minutes=tomin(en or '00:00'))
        allday = len(e['start']) <= 10
        is_shift = bool(SHIFT_RE.search(e.get('summary') or ''))
        if allday and not is_shift:
            continue
        cur = s
        while cur < ed or cur == s:
            d = cur.date()
            if d in out:
                a = 0 if cur.date() != s.date() else s.hour * 60 + s.minute
                b = 24 * 60 if ed.date() != d else ed.hour * 60 + ed.minute
                out[d].append((a, b, e.get('summary', ''), 'shift' if is_shift else 'event'))
            cur = dt.datetime.combine(d + dt.timedelta(days=1), dt.time())
            if cur >= ed:
                break
        if is_shift and (s.hour * 60 + s.minute >= NIGHT_SHIFT_FROM or ed.date() > s.date()):
            nxt = s.date() + dt.timedelta(days=1)
            if nxt in out:          # the morning after a night shift: nothing until 14:00
                out[nxt].append((0, 14 * 60, 'אחרי משמרת לילה', 'shift'))
            if s.date() in out:     # the day of a night shift: nothing
                out[s.date()].append((0, 24 * 60, 'יום משמרת לילה', 'shift'))
    return out


def wname(w):
    return 'HW%s' % w['hw'] if w.get('hw') else w['stem']


def day_start(d):
    st = DAY_START_BY_WEEKDAY.get(d.weekday(), DAY_START)
    if PREFER == 'evening':                   # an evening person: blocks start in the afternoon when the day allows
        st = max(st, min(DAY_END - DAY_SOFT - 60, 16 * 60))
    return st


def day_profile(d, busy, n0, strict=True):
    """free intervals of the day and whether only light blocks fit (long class day, shift day)."""
    classes = [x for x in busy if x[3] in ('class', 'exam')]
    taken = []
    if classes:
        taken.append((min(x[0] for x in classes) - CLASS_BEFORE, max(x[1] for x in classes) + CLASS_AFTER))
    for a, b, _, k in busy:
        if k in ('event', 'shift'):
            taken.append((a - EVENT_PAD, b + EVENT_PAD))
    class_min = sum(x[1] - x[0] for x in classes)
    shift_day = any(x[3] == 'shift' for x in busy)
    light_after = None
    if class_min >= LONG_CLASS_DAY and classes:
        light_after = max(x[1] for x in classes)
    start = day_start(d)
    if d == n0.date():
        m = n0.hour * 60 + n0.minute
        start = max(start, ((m + 14) // 15) * 15 + 15 if strict else m)
    free = [(start, DAY_END)] if d.weekday() not in DAYS_OFF else []
    for a, b in sorted(taken):
        nf = []
        for x, y in free:
            if b <= x or a >= y:
                nf.append((x, y))
            else:
                if a > x:
                    nf.append((x, a))
                if b < y:
                    nf.append((b, y))
        free = nf
    return {'free': [f for f in free if f[1] - f[0] >= LIGHT], 'light_only': shift_day, 'light_after': light_after,
            'class_min': class_min, 'shift': shift_day}


def subtract(free, a, b):
    out = []
    for x, y in free:
        if b <= x or a >= y:
            out.append((x, y))
        else:
            if a > x:
                out.append((x, a))
            if b < y:
                out.append((b, y))
    return [f for f in out if f[1] - f[0] >= LIGHT]


# ---------------------------------------------------------------- text of a block (integrity: numbers only)
def _lbl(u, qq):
    s = u[len(qq):] if qq and u.startswith(qq) else u
    return '(%s)' % s if s else ''


def units_text(item, units):
    """"שאלה 4 (d), (e), שאלה 5" from unit ids; numbers and labels only."""
    if not item.get('handwritten'):
        return 'המשך'
    allq = {}
    for u in item.get('all', []):
        allq.setdefault(_q_of(item, u), []).append(u)
    by_q, order = {}, []
    for x in units:
        if x['q'] not in by_q:
            order.append(x['q'])
        by_q.setdefault(x['q'], []).append(x['u'])
    parts = []
    whole = [qq for qq in order if set(by_q[qq]) >= set(allq.get(qq, [])) and not any(x['doing'] for x in units if x['q'] == qq)]
    for qq in order:
        us = by_q[qq]
        if qq in whole:
            parts.append('שאלה %s' % qq)
        else:
            labels = [_lbl(u, qq) for u in us]
            if len(labels) >= 3:
                parts.append('שאלה %s %s עד %s' % (qq, labels[0], labels[-1]))
            else:
                parts.append('שאלה %s %s' % (qq, ', '.join(labels)) if labels[0] else 'שאלה %s' % qq)
    if len(parts) > 1 and all(p in ['שאלה %s' % w for w in whole] for p in parts):
        return 'שאלות ' + ' ו '.join(p.split()[-1] for p in parts)
    return ', '.join(parts)


def _q_of(item, u):
    for x in item.get('_units_q', []):
        if x[0] == u:
            return x[1]
    return ''


def homework_texts(item, units, length):
    name = 'HW%s' % item['hw'] if item.get('hw') else item['stem']
    ut = units_text(item, units)
    title = '%s, %s %s' % (short(item['course']), name, ut)
    cont = any(x.get('doing') for x in units)
    goal = '%s: %s עד הסוף' % (name, ut)
    if cont:
        goal += ', כולל השלמת הסעיף שהתחלת'
    steps = []
    halves = [[], []]
    if length >= DEEP:
        acc, tot = 0, sum(x['min'] for x in units)
        for x in units:
            halves[0 if acc < tot / 2 else 1].append(x)
            acc += x['min']
        if not halves[1]:
            halves = [halves[0][:-1], halves[0][-1:]] if len(halves[0]) > 1 else [halves[0], halves[0]]
        steps = ['%d דק׳: ' % HALF + units_text(item, halves[0]), '10 דק׳: הפסקה בלי מסך',
                 '%d דק׳: ' % HALF + (units_text(item, halves[1]) if halves[1] is not halves[0] else 'המשך')]
    else:
        steps = ['%d דק׳: %s' % (length, units_text(item, units))]
    prep = []
    note = J(ROOT, item['note'])
    sheet = find_sheet(note)
    if sheet:
        prep.append({'label': 'דף המטלה', 'path': rel(sheet)})
    tpl = J(os.path.dirname(note), item['stem'] + ' template.pdf')
    if os.path.exists(tpl):
        prep.append({'label': 'תבנית לכתיבה', 'path': rel(tpl)})
    return title, goal, steps, prep


# ---------------------------------------------------------------- the draft
def plan_days(n0, state):
    """today plus 7 days, plus one more when both the class timetable and the primary calendar fetch cover it"""
    n = HORIZON_DAYS + 1
    last = n0.date() + dt.timedelta(days=HORIZON_DAYS + 1)
    tw = (jload(J(SB, 'timetable.json'), {}).get('window') or [None, None])[1]
    pu = pdt((state.get('primary') or {}).get('until') or '')
    if tw and pdate(tw) and pdate(tw) >= last and pu and pu.date() >= last:
        n += 1
    return [n0.date() + dt.timedelta(days=i) for i in range(n)]


def build(n0, state, keep_existing=True):
    days = plan_days(n0, state)
    end_window = dt.datetime.combine(days[-1], dt.time(23, 59))
    busy = busy_by_day(n0, days, state)
    prof = {d: day_profile(d, busy[d], n0) for d in days}
    work = open_work(n0)
    for w in work:
        if w.get('handwritten'):
            w['_units_q'] = spec_units(J(ROOT, w['note']))
    quiz = quizzes(n0)
    blocks = all_blocks()
    moved = (state.get('primary') or {}).get('studyblocks', {})
    have_primary = bool((state.get('primary') or {}).get('fetched'))
    fixed, replace, changes = [], [], []
    deep_used = {d: 0 for d in days}
    light_used = {d: 0 for d in days}

    def occupy(b):
        d = pdate(b['date'])
        if d in prof:
            prof[d]['free'] = subtract(prof[d]['free'], tomin(b['start']) - GAP, tomin(b['end']) + GAP)
            ln = tomin(b['end']) - tomin(b['start'])
            if b.get('kind') not in ('רזרבה', 'משמרת'):
                if ln >= DEEP - 15:
                    deep_used[d] += 1
                else:
                    light_used[d] += 1

    remaining = {w['note']: {x['u']: x for x in w['left']} for w in work}
    by_note = {w['note']: w for w in work}
    base_free = {d: day_profile(d, busy[d], n0, strict=False)['free'] for d in days}   # classes, travel, events, shifts only
    # 1. calendar moves by the student and deleted events (reconcile first)
    for b in blocks:
        if b_end(b) < n0 - dt.timedelta(days=1) or not have_primary:
            continue
        ev = moved.get(str(b['id']))
        win_end = pdt((state.get('primary') or {}).get('until') or '')
        if (b_start(b) > n0 and not frozen(b, n0) and ev is None and str(b['id']) in set(state.get('confirmed', []))
                and win_end and b_start(b) <= win_end):
            changes.append({'op': 'cancel', 'id': b['id'], 'file': b['_file'],
                            'reason': 'האירוע של הבלוק נמחק מהיומן, הבלוק בוטל'})
            b['_drop'] = True
            continue
        if ev and b_start(b) > n0:
            s = pdt(ev['start'])
            e = ev.get('end', '')
            ed = pdt(e) if len(e) > 5 else None
            em = (ed.hour * 60 + ed.minute) if ed else (tomin(e) if e else tomin(b['end']))
            if s and (s.date() != pdate(b['date']) or s.hour * 60 + s.minute != tomin(b['start']) or em != tomin(b['end'])):
                changes.append({'op': 'moved', 'id': b['id'], 'file': b['_file'], 'date': s.date().isoformat(),
                                'start': hm(s.hour * 60 + s.minute), 'end': hm(em),
                                'reason': 'הבלוק הוזז ביומן, נשאר במקום החדש ומוצמד'})
                b.update(date=s.date().isoformat(), start=hm(s.hour * 60 + s.minute), end=hm(em), pinned=True)
    # 2. which blocks stay
    for b in blocks:
        if b.get('_drop'):
            continue
        if frozen(b, n0) or b_start(b) > end_window:
            fixed.append(b)
            if b_end(b) > n0:
                occupy(b)
            continue
        replace.append(b)
    kept, assigned = [], {}
    # a homework block running now or ended within the grace hour: its sections count as being done (backup lag),
    # unless it stalled (half its time gone, nothing written on its first section): then its sections move on
    stalled_tg, covered_now = set(), {}
    inked = {w['note']: set(w.get('done') or []) | ({w['doing']} if w.get('doing') else set()) for w in work}
    for b in sorted(fixed, key=lambda b: (str(b['date']), str(b['start']))):
        tgt = str(b.get('target') or '')
        if (b.get('kind') == 'שיעורי בית' and tgt in remaining and str(b.get('status') or 'מתוכנן') == 'מתוכנן'
                and n0 < b_end(b) + dt.timedelta(minutes=BEHIND_GRACE)):
            # running now, ended within the grace hour, or in the future but pinned: its sections are covered
            us = b.get('units') if isinstance(b.get('units'), list) else \
                ((state.get('assigned') or {}).get(str(b['id'])) or legacy_units(b, remaining[tgt]))
            b['_units'] = [str(u) for u in us]
            if b_start(b) <= n0 and stalled(b, n0, inked.get(tgt, set())):
                stalled_tg.add(tgt)
                continue
            if b_start(b) <= n0:
                covered_now.setdefault(tgt, set()).update(str(u) for u in us)
            assigned[str(b['id'])] = [str(u) for u in us]
            for u in us:
                remaining[tgt].pop(str(u), None)
    replace.sort(key=lambda b: (str(b['date']), str(b['start'])))
    for b in replace:
        d = pdate(b['date'])
        a, e = tomin(b['start']), tomin(b['end'])
        # an existing block stays legal while it does not overlap classes, travel, events, shifts or another block
        others = [f for f in fixed + kept if pdate(f['date']) == d and f is not b and str(f.get('status') or '') != 'בוטל']
        legal = (d in base_free and any(x <= a and e <= y for x, y in base_free[d]) and a >= day_start(d) and e <= DAY_END
                 and not any(tomin(f['start']) < e and a < tomin(f['end']) for f in others))
        reason = None
        tgt = str(b.get('target') or '')
        if b.get('kind') == 'שיעורי בית':
            us = b.get('units') if isinstance(b.get('units'), list) else None
            if tgt not in by_note:
                reason = 'המטלה הוגשה או שאין לה עבודה פתוחה'

            elif us is None and not legal:
                reason = 'הזמן של הבלוק כבר לא פנוי לפי הכללים'
            elif us is None:
                pass        # a block from a chat session: it stays and covers the open sections in order (below)
            elif not all(str(u) in remaining[tgt] for u in us):
                reason = 'חלק מהסעיפים של הבלוק כבר כתובים'
            elif not legal:
                reason = 'הזמן של הבלוק כבר לא פנוי לפי הכללים'
        elif b.get('kind') == 'רזרבה':
            if not legal:
                reason = 'הזמן של הבלוק כבר לא פנוי'
        else:
            if tgt.startswith('quiz:') and not any('quiz:%s|%s' % (x['course'], x['item']) == tgt for x in quiz):
                reason = 'הבוחן כבר עבר או סומן כבוצע'
            elif not legal:
                reason = 'הזמן של הבלוק כבר לא פנוי לפי הכללים'
        if reason or not keep_existing:
            changes.append({'op': 'drop', 'id': b['id'], 'file': b['_file'], 'title': b.get('title'),
                            'reason': reason or 'בנייה מחדש'})
        else:
            kept.append(b)
            occupy(b)
            if b.get('kind') == 'שיעורי בית':
                us = b.get('units') if isinstance(b.get('units'), list) else legacy_units(b, remaining[tgt])
                assigned[str(b['id'])] = [str(u) for u in us]
                for u in us:
                    remaining[tgt].pop(str(u), None)
    # 3. homework, earliest due first, finished a day before the due date
    new, alerts = [], []

    def slots():
        for d in days:
            for x, y in list(prof[d]['free']):
                yield d, x, y

    load = {d: 0 for d in days}
    for b in fixed + kept:
        if pdate(b['date']) in load and b.get('kind') not in ('רזרבה', 'משמרת') and str(b.get('status') or '') != 'בוטל':
            load[pdate(b['date'])] += tomin(b['end']) - tomin(b['start'])

    def passes(target, hard):
        # 1. before the target (a day before the due date) on days under the soft limit, 2. before the target,
        # 3. before the hard limit (3 hours before the due date). Passes 2 and 3 go past the soft limit, so they
        # are only for a deadline inside the window ("only when a deadline forces it"; work due
        # weeks later had filled every evening to 20:00)
        forced = target.date() <= days[-1]
        for limit, soft in ((target, True), (target, False), (hard, False)):
            if not soft and not forced:
                break
            for d in days:
                if soft and load[d] >= DAY_SOFT:
                    continue
                for x, y in list(prof[d]['free']):
                    yield d, x, y, limit

    def take(d, x, length):
        prof[d]['free'] = subtract(prof[d]['free'], x - GAP, x + length + GAP)

    def can_deep(d, x):
        p = prof[d]
        return (not p['light_only'] and deep_used[d] < MAX_DEEP and x <= DEEP_LAST_START
                and not (p['light_after'] and x >= p['light_after']))

    hw_state = {}
    for w in work:
        left = [remaining[w['note']][x['u']] for x in w['left'] if x['u'] in remaining[w['note']]]
        if not w.get('unknown_effort') and left:
            hw_state[w['note']] = {'w': w, 'left': left, 'after': n0}   # the units of one assignment stay in order

    def place_chunk(hs):
        w, left = hs['w'], hs['left']
        target = w['due'] - dt.timedelta(hours=24)
        hard = w['due'] - dt.timedelta(hours=3)
        after = hs['after']
        if True:
            placed = False
            for d, x, y, limit in passes(target, hard):
                st = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=x)
                if st + dt.timedelta(minutes=LIGHT) > limit:
                    continue
                need = sum(u['min'] for u in left)
                length = DEEP if (can_deep(d, x) and y - x >= DEEP and need > LIGHT) else LIGHT
                if length == LIGHT and (light_used[d] >= MAX_LIGHT or y - x < LIGHT):
                    if can_deep(d, x) and y - x >= DEEP:
                        length = DEEP
                    else:
                        continue
                if st + dt.timedelta(minutes=length) > limit:
                    if length == DEEP and st + dt.timedelta(minutes=LIGHT) <= limit and light_used[d] < MAX_LIGHT:
                        length = LIGHT
                    else:
                        continue
                cap = DEEP_WORK if length == DEEP else LIGHT
                chunk, used = [], 0
                for u in left:
                    if used + u['min'] <= cap + 10 or not chunk:
                        chunk.append(u)
                        used += u['min']
                    else:
                        break
                if length == DEEP and used <= LIGHT and light_used[d] < MAX_LIGHT:
                    length = LIGHT
                for u in chunk:
                    left.remove(u)
                title, goal, steps, prep = homework_texts(w, chunk, length)
                late = st + dt.timedelta(minutes=length) > target
                blk = {'date': d.isoformat(), 'start': hm(x), 'end': hm(x + length), 'course': w['course'],
                       'kind': 'שיעורי בית', 'title': title, 'goal': goal,
                       'energy': 'גבוהה' if length == DEEP and x < 14 * 60 else 'בינונית' if x < 19 * 60 else 'נמוכה',
                       'target': w['note'], 'units': [u['u'] for u in chunk], 'prep': prep, 'steps': steps,
                       'auto': True,
                       'reason': 'נשארו %d דק׳ ב %s, הגשה %s%s' % (w['left_min'], wname(w),
                                                                  w['due'].strftime('%d.%m %H:%M'),
                                                                  ', צפוף: אחרי היעד של יום לפני' if late else '')}
                new.append(blk)
                take(d, x, length)
                if length >= DEEP - 15:
                    deep_used[d] += 1
                else:
                    light_used[d] += 1
                load[d] += length
                hs['after'] = st + dt.timedelta(minutes=length)
                placed = True
                break
            if not placed:
                mins = sum(u['min'] for u in left)
                beyond = target.date() > days[-1]
                alerts.append({'key': 'replanfit:%s:%s' % (w['course'], w['stem']),
                               'text': ('%d דק׳ של %s %s נשארות לימים שאחרי %s (ההגשה %s); אם השבוע לא יתפנה, זה יהיה צפוף' if beyond else
                                        'לא נכנסות %d דק׳ של %s %s לפני ההגשה (%s) בלי לשבור את כללי התכנון') % (
                                   (mins, short(w['course']), wname(w), days[-1].strftime('%d.%m'), w['due'].strftime('%d.%m %H:%M'))
                                   if beyond else (mins, short(w['course']), wname(w), w['due'].strftime('%d.%m %H:%M'))),
                               'path': w['note'], 'min': mins, 'beyond': beyond})
                left.clear()
            return placed

    def place_homework(pred):
        # same due day: one chunk at a time to the assignment with the most minutes left, so courses alternate
        while True:
            open_ = [hs for hs in hw_state.values() if hs['left'] and pred(hs['w'])]
            if not open_:
                return
            first = min((hs['w']['due'] - dt.timedelta(minutes=1)).date() for hs in open_)
            group = [hs for hs in open_ if (hs['w']['due'] - dt.timedelta(minutes=1)).date() == first]
            hs = max(group, key=lambda h: sum(u['min'] for u in h['left']))
            place_chunk(hs)

    soon = n0 + dt.timedelta(days=HORIZON_DAYS)
    # priority (planning.md): graded work due within 7 days, then quizzes and exams, then the rest
    place_homework(lambda w: w['due'] <= soon)
    # 4. in class quizzes and exams: spread over the days before
    for qz in quiz:
        if qz['kind'] not in QUIZ_PREP_MIN:
            continue
        tgt = 'quiz:%s|%s' % (qz['course'], qz['item'])
        total = int(float(qz['prep_hours']) * 60) if qz.get('prep_hours') else QUIZ_PREP_MIN[qz['kind']]
        # minutes done: the actual minutes if a block has them, else its length (בוצע) or half of it (חלקית)
        doneq = sum(int(b.get('actual') or 0) or ((tomin(b['end']) - tomin(b['start'])) // (1 if b.get('status') == 'בוצע' else 2)
                    if b.get('status') in ('בוצע', 'חלקית') else 0) for b in fixed if b.get('target') == tgt)
        plannedq = sum(tomin(b['end']) - tomin(b['start']) for b in kept + fixed
                       if b.get('target') == tgt and b_start(b) > n0 and str(b.get('status') or 'מתוכנן') == 'מתוכנן')
        need = total - doneq - plannedq
        qd = qz['when'].date()
        cand = [qd - dt.timedelta(days=i) for i in range(1, 7)]
        sample_day = qd - dt.timedelta(days=2)
        for d in cand:
            if need < 40:       # a shortfall under 40 minutes is not worth a block
                break
            if d not in prof:
                continue
            has_sample = any(b.get('target') == tgt and 'לדוגמה' in str(b.get('title')) for b in kept + new + fixed)
            want_sample = not has_sample and (qd - d).days <= 3
            for x, y in list(prof[d]['free']):
                length = DEEP if (want_sample and can_deep(d, x) and y - x >= DEEP) else LIGHT
                if length == LIGHT and light_used[d] >= MAX_LIGHT:
                    continue
                prep = quiz_prep_links(qz['course'])
                if want_sample:
                    title = '%s, %s: בוחן לדוגמה בזמן' % (short(qz['course']), qz['item'])
                    steps = (['45 דק׳: בוחן לדוגמה בזמן, בלי חומר עזר', '10 דק׳: הפסקה בלי מסך', '35 דק׳: בדיקה ותיקון הטעויות']
                             if length == DEEP else ['40 דק׳: בוחן לדוגמה בזמן, בלי חומר עזר', '5 דק׳: לסמן מה לבדוק בבלוק הבא'])
                    goal = 'בוחן לדוגמה פתור בזמן, והטעויות מסומנות'
                else:
                    spots = weak_spots({qz['course']}).get(qz['course']) or ['הנושאים של הבוחן']
                    used_n = sum(1 for b in kept + new + fixed if b.get('target') == tgt and 'לדוגמה' not in str(b.get('title')))
                    topic = spots[used_n % len(spots)]
                    title = '%s, %s: %s' % (short(qz['course']), qz['item'], short_topic(topic))
                    steps = ['5 דק׳: לקרוא את הנקודה ב Progress.md', '35 דק׳: שלוש שאלות על הנושא, על דף, בלי להציץ',
                             '5 דק׳: לבדוק מול הסיכום ולרשום מה עוד לא יושב']
                    goal = 'שלוש שאלות על %s פתורות ונבדקו' % short_topic(topic)
                new.append({'date': d.isoformat(), 'start': hm(x), 'end': hm(x + length), 'course': qz['course'],
                            'kind': 'הכנה לבוחן', 'title': title, 'goal': goal,
                            'energy': 'גבוהה' if length == DEEP else 'בינונית', 'target': tgt, 'prep': prep, 'steps': steps,
                            'check': 'מה הטעות שחזרה הכי הרבה בבלוק הזה, ואיך תזהה אותה בבוחן?',
                            'auto': True, 'reason': 'הכנה ל%s ב %s, חסרות %d דק׳ הכנה' % (qz['item'], qz['when'].strftime('%d.%m'), need)})
                take(d, x, length)
                if length == DEEP:
                    deep_used[d] += 1
                else:
                    light_used[d] += 1
                load[d] += length
                need -= length
                break
    # 4b. course site quizzes still open: one light block before the first one closes
    mq = [x for x in quiz if x['kind'] == 'מודל']
    if mq and not any(str(b.get('target') or '').startswith('quiz:') and 'מודל' in str(b.get('title')) for b in fixed + kept):
        first = min(x['when'] for x in mq)
        tgt = 'quiz:%s|%s' % (mq[0]['course'], mq[0]['item'])
        done_mq = False
        for d in days:
            for x, y in list(prof[d]['free']):
                st = dt.datetime.combine(d, dt.time()) + dt.timedelta(minutes=x)
                if st + dt.timedelta(minutes=LIGHT + 60) > first or light_used[d] >= MAX_LIGHT or load[d] >= DAY_SOFT:
                    continue
                names = sorted({'%s' % short(z['course']) for z in mq})
                new.append({'date': d.isoformat(), 'start': hm(x), 'end': hm(x + LIGHT), 'course': mq[0]['course'],
                            'kind': 'חזרה', 'title': 'בחני מודל: %s' % ' ו '.join(names),
                            'goal': 'כל בחני המודל הפתוחים הוגשו',
                            'energy': 'בינונית', 'target': tgt, 'prep': [],
                            'steps': ['%d דק׳: %s' % (LIGHT // len(mq), '%s %s' % (short(z['course']), z['item'])) for z in mq],
                            'auto': True, 'reason': 'בחני מודל פתוחים, הראשון נסגר %s' % first.strftime('%d.%m %H:%M')})
                take(d, x, LIGHT)
                light_used[d] += 1
                load[d] += LIGHT
                done_mq = True
                break
            if done_mq:
                break

    place_homework(lambda w: True)
    # a stalled block : its sections go first into the assignment's next blocks; those blocks keep
    # their time (pinned ones too), only their sections change, and what no longer fits is an alert
    for tgt in stalled_tg:
        w = by_note[tgt]
        lk = {x['u']: x for x in w['left']}
        order = [x['u'] for x in w['left'] if x['u'] not in covered_now.get(tgt, set())]
        slots = sorted([b for b in fixed + kept if str(b.get('target') or '') == tgt and b.get('kind') == 'שיעורי בית'
                        and b_start(b) > n0 and str(b.get('status') or 'מתוכנן') == 'מתוכנן']
                       + [b for b in new if b.get('target') == tgt], key=lambda b: (str(b['date']), str(b['start'])))
        for b in slots:
            ln = tomin(b['end']) - tomin(b['start'])
            cap = ln - 10 if ln >= DEEP - 15 else ln
            us, used = [], 0
            while order and (not us or used + lk[order[0]]['min'] <= cap + 10):
                used += lk[order[0]]['min']
                us.append(order.pop(0))
            if b in new:
                if us:
                    b['units'] = us
                    b['title'], b['goal'], b['steps'], b['prep'] = homework_texts(w, [lk[u] for u in us], ln)
                else:
                    new.remove(b)
                continue
            before = assigned.get(str(b['id'])) or [str(u) for u in (b.get('units') or [])]
            if us != before:
                changes.append({'op': 'reunit', 'id': b['id'], 'file': b['_file'], 'units': us,
                                'reason': 'בבלוק הקודם של המטלה עוד אין כתיבה, אז הבלוק הזה מתחיל מהסעיפים שלו'})
                assigned[str(b['id'])] = us
        alerts[:] = [a for a in alerts if a['path'] != tgt]
        if order:
            mins = sum(lk[u]['min'] for u in order)
            alerts.append({'key': 'replanfit:%s:%s' % (w['course'], w['stem']),
                           'text': 'לא נכנסות %d דק׳ של %s %s לפני ההגשה (%s) בלי לשבור את כללי התכנון' % (
                               mins, short(w['course']), wname(w), w['due'].strftime('%d.%m %H:%M')),
                           'path': tgt, 'min': mins})
    # the sections of one assignment in order through all its blocks that may still change, kept and new together
    # (a slot freed today got 4c while 1a to 3 stayed in later kept blocks). The first open
    # sections go to the earliest block, each block is filled up to its length (as when placing), what is left
    # after the last block is the alert, a block left empty is removed.
    # Running, marked and pinned blocks keep their sections; a stalled assignment was already handled above.
    for w in work:
        if w['note'] in stalled_tg or w.get('unknown_effort') or not w['left']:
            continue
        lk = {x['u']: x for x in w['left']}
        held = set()
        for b in fixed:
            if str(b.get('target') or '') == w['note'] and str(b['id']) in assigned:
                held.update(assigned[str(b['id'])])
        order = [x['u'] for x in w['left'] if x['u'] not in held]
        new_ids = {id(x) for x in new}
        mine = sorted([b for b in kept if str(b.get('target') or '') == w['note'] and b.get('kind') == 'שיעורי בית'
                       and str(b['id']) in assigned]
                      + [b for b in new if b.get('target') == w['note'] and b.get('units')],
                      key=lambda b: (str(b['date']), str(b['start'])))
        if not mine:
            continue
        had = [[u for u in (b['units'] if id(b) in new_ids else assigned[str(b['id'])]) if u in lk] for b in mine]
        pool = order
        i = 0
        for k, b in enumerate(mine):
            ln = tomin(b['end']) - tomin(b['start'])
            cap = DEEP_WORK if ln >= DEEP - 15 else ln
            us, used = [], 0
            while i < len(pool) and (not us or used + lk[pool[i]]['min'] <= cap + 10):
                used += lk[pool[i]]['min']
                us.append(pool[i])
                i += 1
            if id(b) in new_ids:
                if us:
                    b['units'] = us
                    b['title'], b['goal'], b['steps'], b['prep'] = homework_texts(w, [lk[u] for u in us], ln)
                else:
                    new[:] = [x for x in new if x is not b]
            elif not us:
                kept[:] = [x for x in kept if x is not b]
                assigned.pop(str(b['id']), None)
                changes.append({'op': 'drop', 'id': b['id'], 'file': b['_file'], 'title': b.get('title'),
                                'reason': 'הסעיפים של המטלה עברו לבלוקים מוקדמים יותר'})
            elif us != had[k]:
                changes.append({'op': 'reunit', 'id': b['id'], 'file': b['_file'], 'units': us,
                                'reason': 'הסעיפים של המטלה לפי הסדר: הבלוק המוקדם מקבל את הסעיפים הראשונים'})
                assigned[str(b['id'])] = us
        # what is left after the last block is what does not fit: the alert says exactly that
        rest = pool[i:]
        alerts[:] = [a for a in alerts if a.get('path') != w['note']]
        if rest:
            mins = sum(lk[u]['min'] for u in rest)
            beyond = (w['due'] - dt.timedelta(hours=24)).date() > days[-1]
            alerts.append({'key': 'replanfit:%s:%s' % (w['course'], w['stem']),
                           'text': ('%d דק׳ של %s %s נשארות לימים שאחרי %s (ההגשה %s); אם השבוע לא יתפנה, זה יהיה צפוף' % (
                               mins, short(w['course']), wname(w), days[-1].strftime('%d.%m'), w['due'].strftime('%d.%m %H:%M'))
                                    if beyond else 'לא נכנסות %d דק׳ של %s %s לפני ההגשה (%s) בלי לשבור את כללי התכנון' % (
                               mins, short(w['course']), wname(w), w['due'].strftime('%d.%m %H:%M'))),
                           'path': w['note'], 'min': mins, 'beyond': beyond})
    # 5. one reserve block per plan week in the window
    weeks = {}
    for d in days:
        weeks.setdefault(week_info(d)[0], []).append(d)
    for wk, ds in weeks.items():
        has = any(b.get('kind') == 'רזרבה' and week_info(pdate(b['date']))[0] == wk for b in fixed + kept + new)
        if has or len(ds) < 2:
            continue
        for d in reversed(ds):
            fr = prof[d]['free']
            if fr:
                x, y = fr[-1]
                if y - x >= 60:
                    st = max(x, y - 60 - 30)
                    new.append({'date': d.isoformat(), 'start': hm(st), 'end': hm(st + 60), 'course': '', 'kind': 'רזרבה',
                                'title': 'רזרבה', 'goal': 'זמן פנוי בכוונה, להשלמות אם צריך', 'energy': 'נמוכה',
                                'auto': True, 'reason': 'בלוק רזרבה אחד בשבוע'})
                    take(d, st, 60)
                    break
    new.sort(key=lambda b: (b['date'], b['start']))
    brief = {
        'now': n0.strftime('%Y-%m-%d %H:%M'),
        'window': [days[0].isoformat(), days[-1].isoformat()],
        'primary_calendar': 'fetched %s' % (state.get('primary') or {}).get('fetched') if have_primary else 'NOT fetched',
        'work': [{'note': w['note'], 'due': w['due'].strftime('%Y-%m-%d %H:%M'), 'left_min': w.get('left_min'),
                  'done': w.get('done'), 'doing': w.get('doing'), 'left': [x['u'] for x in w['left']],
                  'effort_unknown': bool(w.get('unknown_effort'))} for w in work],
        'quizzes': [{'course': x['course'], 'item': x['item'], 'kind': x['kind'], 'when': x['when'].strftime('%Y-%m-%d %H:%M')} for x in quiz],
        'days': {d.isoformat(): {'free': [hm(a) + '-' + hm(b) for a, b in day_profile(d, busy[d], n0)['free']],
                                 'class_min': prof[d]['class_min'], 'shift': prof[d]['shift'],
                                 'light_only_after': hm(prof[d]['light_after']) if prof[d]['light_after'] else None}
                 for d in days},
        'weak_spots': weak_spots({w['course'] for w in work} | {x['course'] for x in quiz}),
    }
    return {'brief': brief, 'keep': [b['id'] for b in kept], 'changes': changes, 'new': new, 'alerts': alerts,
            'assigned': assigned}


def short_topic(t):
    t = re.sub(r'^\d{4}-\d{2}-\d{2}[^:]*:\s*', '', t)
    t = re.sub(r'\*\*', '', t).split(':')[0].split('. ')[0].strip()
    t = re.sub(r'\$[^$]*\$', '', t).strip(' ,.')
    return (t[:40].rsplit(' ', 1)[0] if len(t) > 40 else t) or 'נקודה חלשה'


QUIZ_FILES = (   # the newest official file of each kind in the course folder (a link to the block's material)
    ('רשימת המשפטים', re.compile(r'theorem.?list|רשימת.?משפטים', re.I)),
    ('בוחן לדוגמה', re.compile(r'simulation(?!.*solution)|סימולציה(?!.*פתרון)', re.I)),
    ('פתרון הבוחן לדוגמה', re.compile(r'simulation.*solution|סימולציה.*פתרון|פתרון.*סימולציה', re.I)),
)


def quiz_prep_links(course):
    out = []
    files = [p for p in glob.glob(J(ROOT, 'Semester *', course, '**', '*.pdf'), recursive=True) if '/Inbox/' not in p and '/Notes/' not in p]   # official files only, not mocks in Notes
    for label, rx in QUIZ_FILES:
        hits = [p for p in files if rx.search(os.path.basename(p))]
        if hits:
            out.append({'label': label, 'path': rel(max(hits, key=os.path.getmtime))})
    for p in glob.glob(J(ROOT, 'Semester *', course, 'Notes', 'Progress.md')):
        out.append({'label': 'Progress.md, נקודות חלשות', 'path': rel(p)})
    for p in glob.glob(J(ROOT, 'Semester *', course, 'Summaries', 'סיכום הקורס.md')):
        out.append({'label': 'סיכום הקורס', 'path': rel(p)})
    return out


def legacy_units(b, rem):
    """The open units a block without a units list (made in a chat) is taken to cover: in order, by its working minutes."""
    ln = tomin(b['end']) - tomin(b['start'])
    if ln < 30 or re.search(r'הגשת|הגשה', str(b.get('title') or '')) and ln < 45:
        return []           # a short submission block: admin, not writing
    cap = ln - 10 if ln >= DEEP - 15 else ln
    out, used = [], 0
    for u, x in list(rem.items()):
        if used + x['min'] > cap + 10 and out:
            break
        out.append(u)
        used += x['min']
    return out


def weak_spots(courses):
    out = {}
    for c in courses:
        for p in glob.glob(J(ROOT, 'Semester *', c, 'Notes', 'Progress.md')):
            t = open(p, encoding='utf-8').read()
            m = re.search(r'^## Weak spots\s*\n(.*?)(?=^## |\Z)', t, re.M | re.S)
            if m:
                items = [re.sub(r'\s+', ' ', l.strip('-*# ‏'))[:70] for l in m.group(1).split('\n')
                         if re.match(r'^\s*(?:[-*]|###)\s+\S', l)]
                out[c] = items[:5]
    return out


# ---------------------------------------------------------------- apply
def next_id(y, wk):
    nums = [int(m.group(1)) for b in (y.get('blocks') or []) if isinstance(b, dict)
            for m in [re.match(r'w\d+-(\d+)$', str(b.get('id')))] if m]
    return max(nums + [int(y.get('last_id') or 0)]) + 1


def week_path(wk):
    return J(PLAN_DIR, 'Week %02d.md' % wk)


def new_week_text(wk, frm, to):
    return ('---\ntags:\n  - plan\ntitle: "שבוע %d"\nweek: %d\nfrom: %s\nto: %s\nblocks:\n---\n\n# תוכנית שבוע %d\n\n'
            '%sהבלוקים מוצגים בדשבורד, בלו״ז של כל יום, ושם מסמנים מה קרה בכל בלוק. הכללים בקובץ .lifeguard/runbook/planning.md.\n'
            % (wk, wk, frm.isoformat(), to.isoformat(), wk, RLM))


HW_FIELDS = ('title', 'goal', 'steps', 'prep', 'check')


def validate(plan, n0, state):
    """Rebuild homework texts from units, enforce the rules. Returns (blocks, problems)."""
    probs = []
    work = {w['note']: w for w in open_work(n0)}
    for w in work.values():
        if w.get('handwritten'):
            w['_units_q'] = spec_units(J(ROOT, w['note']))
    days = plan_days(n0, state)
    busy = busy_by_day(n0, days, state)
    out = []
    per_day = {}
    keep = set(map(str, plan.get('keep', [])))
    fixed = [b for b in all_blocks() if str(b['id']) in keep or frozen(b, n0)]
    for b in plan.get('new', []):
        d = pdate(b.get('date'))
        if not d or d not in busy:
            probs.append('block outside the window: %s' % b.get('title'))
            continue
        a, e = tomin(b['start']), tomin(b['end'])
        if a < day_start(d) or e > DAY_END or e <= a:
            probs.append('%s %s-%s: outside %s to %s' % (d, b['start'], b['end'], hm(day_start(d)), hm(DAY_END)))
            continue
        free = day_profile(d, busy[d], n0, strict=False)['free']
        if not any(x <= a and e <= y for x, y in free):
            probs.append('%s %s-%s %s: not in free time (classes, travel, events, shifts)' % (d, b['start'], b['end'], b.get('title')))
            continue
        clash = [f for f in fixed + out if pdate(f['date']) == d and tomin(f['start']) < e + GAP - 5 and a < tomin(f['end']) + GAP - 5
                 and str(f.get('status') or '') != 'בוטל']
        if clash:
            probs.append('%s %s-%s overlaps %s' % (d, b['start'], b['end'], clash[0].get('title')))
            continue
        b = dict(b)
        if '/Homework/' in str(b.get('target') or '') or b.get('units'):
            b['kind'] = 'שיעורי בית'      # anything aimed at graded homework is a homework block (integrity)
        if b.get('kind') == 'שיעורי בית':
            w = work.get(b.get('target'))
            if not w:
                probs.append('homework block for a note with no open work: %s' % b.get('target'))
                continue
            us = [str(u) for u in (b.get('units') or [])]
            left = {x['u']: x for x in w['left']}
            if not us or any(u not in left for u in us):
                probs.append('homework block units not open: %s %s' % (b.get('target'), us))
                continue
            title, goal, steps, prep = homework_texts(w, [left[u] for u in us], e - a)
            for k in HW_FIELDS:
                b.pop(k, None)
            b.update(title=title, goal=goal, steps=steps, prep=prep, units=us)
        per_day.setdefault(d, []).append(e - a)
        b['auto'] = True
        out.append(b)
    for d, ls in per_day.items():
        deep = sum(1 for l in ls if l >= DEEP - 15) + sum(1 for f in fixed if pdate(f['date']) == d and
                                                         tomin(f['end']) - tomin(f['start']) >= DEEP - 15 and f.get('kind') not in ('רזרבה', 'משמרת'))
        if deep > MAX_DEEP:
            probs.append('%s: %d deep blocks (at most %d)' % (d, deep, MAX_DEEP))
    return out, probs


def apply(plan, n0, state, dry=False, out_dir=None):
    blocks, probs = validate(plan, n0, state)
    if probs:
        return None, probs
    keep = set(map(str, plan.get('keep', [])))
    drop = {str(c['id']): c for c in plan.get('changes', []) if c['op'] in ('drop', 'cancel')}
    movedc = {str(c['id']): c for c in plan.get('changes', []) if c['op'] == 'moved'}
    reunit = {str(c['id']): c for c in plan.get('changes', []) if c['op'] == 'reunit'}
    hw = {w['note']: w for w in open_work(n0)}
    for w in hw.values():
        if w.get('handwritten'):
            w['_units_q'] = spec_units(J(ROOT, w['note']))
    by_week = {}
    for b in blocks:
        wk = week_info(pdate(b['date']))[0]
        by_week.setdefault(wk, []).append(b)
    files = set(by_week) | {int(re.search(r'Week (\d+)', c['file']).group(1)) for c in drop.values()} | \
        {int(re.search(r'Week (\d+)', c['file']).group(1)) for c in movedc.values()} | \
        {int(re.search(r'Week (\d+)', c['file']).group(1)) for c in reunit.values()}
    ops, log = [], []
    stamp = n0.strftime('%d.%m %H:%M')
    results = {}
    for wk in sorted(files):
        path = week_path(wk)
        _, frm, to = week_info(dt.date.fromisoformat(by_week[wk][0]['date'])) if wk in by_week else (None, None, None)
        text = open(path, encoding='utf-8').read() if os.path.exists(path) else new_week_text(wk, frm, to)
        mtime = os.path.getmtime(path) if os.path.exists(path) else None
        fm, body, _ = split_note(text)
        y = yaml_load(fm or '')
        old = [b for b in (y.get('blocks') or []) if isinstance(b, dict)]
        nid = next_id(y, wk)
        final = []
        for b in old:
            bid = str(b.get('id'))
            if bid in drop and not frozen(b, n0):
                c = drop[bid]
                if c['op'] == 'cancel':
                    b = dict(b, status='בוטל', reason=c['reason'])
                    final.append(b)
                log.append('%s, %s %s: %s' % (stamp, bid, 'בוטל' if c['op'] == 'cancel' else 'הוסר', c['reason']))
                if c['op'] == 'cancel':
                    continue
                continue
            if bid in movedc:
                c = movedc[bid]
                b = dict(b, date=c['date'], start=c['start'], end=c['end'], pinned=True, reason=c['reason'])
                log.append('%s, %s הוזז: %s' % (stamp, bid, c['reason']))
            if bid in reunit and b_start(b) > n0 and str(b.get('status') or 'מתוכנן') == 'מתוכנן':
                c, w = reunit[bid], hw.get(str(b.get('target') or ''))
                lk = {x['u']: x for x in (w or {}).get('left', [])}
                if w and c['units'] and all(u in lk for u in c['units']):
                    title, goal, steps, prep = homework_texts(w, [lk[u] for u in c['units']], tomin(b['end']) - tomin(b['start']))
                    b = dict(b, units=c['units'], title=title, goal=goal, steps=steps, prep=prep, auto=True, reason=c['reason'])
                    b.pop('check', None)
                    log.append('%s, %s: %s, %s' % (stamp, bid, title, c['reason']))
            final.append(b)
        for b in by_week.get(wk, []):
            bid = 'w%02d-%02d' % (wk, nid)
            nid += 1
            b = dict(b, id=bid, event='studyblock:' + bid, status='מתוכנן')
            final.append(b)
            log.append('%s, %s נוסף: %s, %s' % (stamp, bid, b['title'], b.get('reason', '')))
        for b in final:
            b.pop('_file', None)
        final.sort(key=lambda b: (str(b.get('date')), str(b.get('start'))))
        lines = ['---']
        for k, v in y.items():
            if k in ('blocks', 'last_id'):
                continue
            if k == 'tags':
                lines.append('tags:')
                lines += ['  - ' + str(t) for t in (v or [])]
            elif k in ('from', 'to', 'week'):
                lines.append('%s: %s' % (k, v))
            else:
                lines.append('%s: %s' % (k, q(v)))
        lines.append('last_id: %d' % (nid - 1))
        lines.append('blocks:')
        for b in final:
            lines += emit_block(b)
        lines.append('---')
        body = body.rstrip('\n')
        if log:
            head = '## יומן שינויים אוטומטיים'
            mine = [l for l in log if True]
            if head not in body:
                body += '\n\n' + head + '\n'
            prev = body.split(head, 1)[1].strip('\n').split('\n') if head in body else []
            prev = [p for p in prev if p.strip()]
            allog = (prev + [RLM + '* ' + l for l in mine])[-40:]
            body = body.split(head, 1)[0].rstrip('\n') + '\n\n' + head + '\n\n' + '\n'.join(allog)
        new_text = '\n'.join(lines) + '\n\n' + body.lstrip('\n') + '\n'
        results[path] = new_text
        if not dry:
            dest = J(out_dir, os.path.basename(path)) if out_dir else path
            if mtime is not None and os.path.exists(path) and os.path.getmtime(path) != mtime:
                return None, ['%s changed while the replan ran (the dashboard?), run apply again' % path]
            if os.path.exists(path) and not out_dir:
                bdir = J(os.path.expanduser('~'), '.lifeguard-backups', n0.strftime('%Y-%m-%d'))
                os.makedirs(bdir, exist_ok=True)
                with open(J(bdir, 'plan__%s.%s.bak' % (os.path.basename(path), n0.strftime('%H%M%S'))), 'w', encoding='utf-8') as f:
                    f.write(text)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            tmp = dest + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(new_text)
            os.replace(tmp, dest)
        # parse check
        chk = yaml_load(split_note(new_text)[0])
        if len([b for b in chk.get('blocks') or [] if isinstance(b, dict)]) != len(final):
            probs.append('%s: written frontmatter does not parse back to %d blocks' % (path, len(final)))
    ops = calendar_sync(results, n0, state)
    return {'files': results, 'ops': ops, 'log': log}, probs


def event_fields(b):
    return {'summary': b.get('title') or '', 'start': '%sT%s:00' % (b['date'], b['start']), 'end': '%sT%s:00' % (b['date'], b['end']),
            'description': '%s\nהפירוט בדשבורד, בלו״ז של היום.\n%s' % (b.get('goal', ''), 'studyblock:%s' % b['id'])}


def calendar_sync(new_files, n0, state):
    """The calendar changes that make the study block events match the plan, from the last fetch (desired state,
    so a change that failed is simply found again next time). Events of removed blocks are reused for new
    blocks; only the rest are deleted. Only inside the fetched window, only "studyblock:" events."""
    prim = state.get('primary') or {}
    until = pdt(prim.get('until') or '') or n0 + dt.timedelta(days=HORIZON_DAYS)
    sbk = prim.get('studyblocks', {})
    confirmed = set(state.get('confirmed', []))
    blocks = {}
    paths = set(plan_files()) | set(new_files)
    for path in paths:
        text = new_files.get(path) or open(path, encoding='utf-8').read()
        for b in (yaml_load(split_note(text)[0] or '').get('blocks') or []):
            if isinstance(b, dict) and b.get('id'):
                blocks[str(b['id'])] = b
    want = {bid: b for bid, b in blocks.items() if b_start(b) > n0 and b_start(b) <= until and b.get('kind') != 'משמרת'
            and str(b.get('status') or 'מתוכנן') == 'מתוכנן'}
    ops, need_new = [], []
    for bid, b in sorted(want.items(), key=lambda x: (str(x[1]['date']), str(x[1]['start']))):
        ev = sbk.get(bid)
        f = event_fields(b)
        if ev:
            same = (ev.get('start', '')[:16] == f['start'][:16] and
                    (ev.get('end', '')[-5:] == f['end'][11:16]) and (not ev.get('summary') or ev.get('summary') == f['summary']))
            if not same:
                ops.append(dict(f, op='update', id=bid, event_id=ev.get('event_id', '')))
        elif bid not in confirmed or b.get('auto'):
            need_new.append((bid, f))
    surplus = [(bid, ev) for bid, ev in sbk.items() if bid not in want and (pdt(ev.get('start')) or n0) > n0
               and str((blocks.get(bid) or {}).get('status') or 'מתוכנן') not in ('בוצע', 'חלקית', 'דילגתי')]
    for bid, f in need_new:
        if surplus:
            old, ev = surplus.pop(0)
            ops.append(dict(f, op='update', id=bid, event_id=ev.get('event_id', ''), reuses=old))
        else:
            ops.append(dict(f, op='create', id=bid))
    for bid, ev in surplus:
        ops.append({'op': 'delete', 'id': bid, 'event_id': ev.get('event_id', ''), 'title': (blocks.get(bid) or {}).get('title', '')})
    return ops


# ---------------------------------------------------------------- triggers (the hourly gate)
def snapshot(n0):
    return {w['note']: {'left': [x['u'] for x in w['left']], 'due': w['due'].isoformat(), 'status': w['status'],
                        'inked': list(w.get('done') or []) + ([w['doing']] if w.get('doing') else [])}
            for w in open_work(n0)}


def need(n0, state):
    """Reason for a replan now, or None. Mechanical, 0 tokens."""
    last = pdt(state.get('last_run') or '')
    mode = PL.get('replan') or 'daily'
    if mode == 'weekly':                      # light usage: one plan a week, and again only when the student asks
        wk = week_info(n0.date())[1].isoformat()
        if QUIET_TO <= n0.hour < QUIET_FROM and state.get('week_on') != wk:
            return 'weekly plan'
        return None
    if QUIET_TO <= n0.hour < QUIET_FROM and state.get('morning_on') != n0.date().isoformat():
        return 'morning'
    if not (QUIET_TO <= n0.hour < QUIET_FROM):
        return None
    limited = bool(last and n0 - last < dt.timedelta(hours=RATE_LIMIT_H))
    fired = set(state.get('fired') or [])
    snap, cur = state.get('snapshot') or {}, snapshot(n0)
    left_now = {k: set(v['left']) for k, v in cur.items()}
    inked = {k: set(v.get('inked') or []) for k, v in cur.items()}
    # a block running now that stalled: once per block, at any time of the day 
    for b in all_blocks():
        tgt = str(b.get('target') or '')
        if b.get('kind') != 'שיעורי בית' or str(b.get('status') or 'מתוכנן') != 'מתוכנן' or tgt not in left_now:
            continue
        us = [str(u) for u in (b.get('units') or [])] if isinstance(b.get('units'), list) else \
            (state.get('assigned') or {}).get(str(b.get('id')))
        # running now, or ended within the last hour (an hourly gate may only see it after it ended)
        if b_start(b) <= n0 < b_end(b) + dt.timedelta(minutes=BEHIND_GRACE) and us and str(b['id']) not in fired:
            b['_units'] = us
            if stalled(b, n0, inked.get(tgt, set())):
                return 'stalled: block %s is half over and its first section has no writing yet' % b['id']   # "half over" is matched in draft
    # a tick changed (dashboard or the checking chat): replan at the next run, outside the rate limit, once per change
    if ticks_sig() != (state.get('ticks_sig') or ''):
        return 'ticks changed: sections were ticked as finished'
    if limited:
        return None
    for k in cur:
        if k not in snap:
            return 'new open assignment: ' + k
        if cur[k]['due'] != snap[k]['due']:
            return 'due date changed: ' + k
    if mode != 'on_change':                   # daily: ahead and behind wait for the next morning
        return None
    for k in cur:
        if k not in snap:
            return 'new open assignment: ' + k
        if cur[k]['due'] != snap[k]['due']:
            return 'due date changed: ' + k
    for b in all_blocks():
        tgt = str(b.get('target') or '')
        us = [str(u) for u in (b.get('units') or [])] if isinstance(b.get('units'), list) else \
            (state.get('assigned') or {}).get(str(b.get('id')))      # a chat block: the sections the last replan gave it
        if b.get('kind') != 'שיעורי בית' or str(b.get('status') or 'מתוכנן') == 'בוטל':
            continue
        if b_start(b) > n0 and not frozen(b, n0):
            if tgt not in left_now:
                return 'a planned block is for work already finished or submitted: %s' % b.get('id')
            if us is not None and not all(u in left_now[tgt] for u in us):
                return 'ahead of plan: block %s is for sections already written' % b.get('id')
        elif last and last < b_end(b) + dt.timedelta(minutes=BEHIND_GRACE) <= n0 and us and tgt in left_now and any(u in left_now[tgt] for u in us):
            return 'behind plan: block %s ended and its sections are still open' % b.get('id')
    return None


def gate_work():
    """Lines for the admin gate's work list (empty: no replan now)."""
    n0 = now()
    state = jload(STATE, {})
    try:
        why = need(n0, state)
    except Exception as e:
        return ['replan check failed: %s: %s' % (type(e).__name__, e)]
    return ['replan: %s, read .lifeguard/runbook/planning.md first ("The sync step")' % why] if why else []


# ---------------------------------------------------------------- commands
def stdin_lines():
    return [l.rstrip('\n') for l in sys.stdin.read().split('\n') if l.strip()] if not sys.stdin.isatty() else []


def cmd(argv):
    n0 = now()
    state = jload(STATE, {})
    sub = argv[0] if argv else 'need'
    if sub == 'need':
        print(need(n0, state) or 'no')
    elif sub == 'busy':
        evs, sbk = [], {}
        for l in stdin_lines():
            parts = [p.strip() for p in l.split('|')]
            while len(parts) < 5:
                parts.append('')
            s, e, summ, eid, mk = parts[:5]
            if not pdt(s) and not pdate(s):
                continue
            evs.append({'start': s, 'end': e, 'summary': summ, 'id': eid, 'marker': mk})
            m = re.match(r'studyblock:(\S+)', mk)
            if m:
                sbk[m.group(1)] = {'start': s, 'end': e, 'event_id': eid, 'summary': summ}
        until = dt.datetime.combine(n0.date() + dt.timedelta(days=HORIZON_DAYS + 1), dt.time(23, 59))
        state['primary'] = {'fetched': n0.strftime('%Y-%m-%dT%H:%M'), 'until': until.strftime('%Y-%m-%dT%H:%M'),
                            'events': evs, 'studyblocks': sbk}
        state['confirmed'] = sorted(set(state.get('confirmed', [])) | set(sbk))
        jsave(STATE, state)
        print('primary calendar stored: %d events, %d study block events' % (len(evs), len(sbk)))
    elif sub == 'draft':
        f = pdt((state.get('primary') or {}).get('fetched') or '')
        if _cfg_file().get('modules', {}).get('calendar') and (not f or n0 - f > dt.timedelta(hours=2)):
            print('DRAFT REFUSED: fetch the primary calendar first (list_events, today to today plus 8 days) and pipe it to: lg.py replan busy')
            sys.exit(1)
        m = re.search(r'block (\S+) is half over', need(n0, state) or '')
        if m:                                   # a stalled block triggers once
            state['fired'] = sorted(set(state.get('fired') or []) | {m.group(1)})[-60:]
        state['last_run'] = n0.strftime('%Y-%m-%dT%H:%M')       # the attempt counts: a failed apply does not retrigger every hour
        if n0.hour >= QUIET_TO:
            state['morning_on'] = n0.date().isoformat()
            state['week_on'] = week_info(n0.date())[1].isoformat()
        state['snapshot'] = snapshot(n0)
        state['ticks_sig'] = ticks_sig()
        jsave(STATE, state)
        res = build(n0, state)
        state['assigned'] = res['assigned']
        jsave(STATE, state)
        out = argv[argv.index('--out') + 1] if '--out' in argv else J(SB, 'scratch.nosync', 'replan_draft.json')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'keep': res['keep'], 'changes': res['changes'], 'new': res['new'], 'alerts': res['alerts']}, f,
                      ensure_ascii=False, indent=1)
        print(json.dumps(res['brief'], ensure_ascii=False, indent=None, separators=(',', ':')))
        print('DRAFT %s: keep %d, change %d, new %d, alerts %d' % (out, len(res['keep']), len(res['changes']), len(res['new']), len(res['alerts'])))
        for c in res['changes']:
            print('  %s %s: %s' % (c['op'], c['id'], c['reason']))
        for b in res['new']:
            print('  + %s %s-%s %s | %s' % (b['date'], b['start'], b['end'], b['title'], ' / '.join(b.get('steps', []))))
        for a in res['alerts']:
            print('  ! ' + a['text'])
    elif sub == 'apply':
        dry = '--dry' in argv
        args = [a for a in argv[1:] if not a.startswith('--')]
        out_dir = argv[argv.index('--out-dir') + 1] if '--out-dir' in argv else None
        if out_dir in args:
            args.remove(out_dir)
        plan = json.load(open(args[0] if args else J(SB, 'scratch.nosync', 'replan_draft.json'), encoding='utf-8'))
        res, probs = apply(plan, n0, state, dry=dry, out_dir=out_dir)
        if probs:
            print('APPLY REFUSED, nothing written:')
            for p in probs:
                print('  ' + p)
            sys.exit(1)
        for l in res['log']:
            print('  ' + l)
        print('%s %d plan file(s)' % ('would write' if dry else 'wrote', len(res['files'])))
        if not dry:
            state['last_run'] = n0.strftime('%Y-%m-%dT%H:%M')
            if QUIET_TO <= n0.hour:
                state['morning_on'] = n0.date().isoformat()
            state['snapshot'] = snapshot(n0)
            state['alerts'] = plan.get('alerts', [])
            jsave(STATE, state)
        if not _cfg_file().get('modules', {}).get('calendar'):
            print('calendar module off: no calendar changes, the plan files and the dashboard are the plan')
            return
        print('CALENDAR CHANGES (%d), then: lg.py replan ok with "block id|event id" per change done:' % len(res['ops']))
        for o in res['ops']:
            print('  ' + json.dumps(o, ensure_ascii=False))
    elif sub == 'ok':
        ids = [l.split('|')[0].strip() for l in stdin_lines()]
        state['confirmed'] = sorted(set(state.get('confirmed', [])) | set(i for i in ids if i))
        jsave(STATE, state)
        print('calendar result stored for %d block(s). Changes not done are found again by the next replan.' % len(ids))
    elif sub == 'tick':
        args = [a for a in argv[1:] if not a.startswith('--')]
        if len(args) < 2:
            print('usage: lg.py replan tick "<note>" <unit>... [--off]')
            sys.exit(2)
        key, us = tick_key(args[0]), [str(u) for u in args[1:]]
        d = jload(TICKS, {})
        d = d if isinstance(d, dict) else {}
        cur = [str(u) for u in d.get(key) or []]
        cur = [u for u in cur if u not in us] if '--off' in argv else cur + [u for u in us if u not in cur]
        if cur:
            d[key] = cur
        else:
            d.pop(key, None)
        jsave(TICKS, d)
        print('%s: %s' % (key, ', '.join(cur) or 'nothing ticked'))
    elif sub == 'units':
        p = argv[1] if os.path.isabs(argv[1]) else J(ROOT, argv[1])
        print(json.dumps(units_progress(p), ensure_ascii=False))
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    cmd(sys.argv[1:])
