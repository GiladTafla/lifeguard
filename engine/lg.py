#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LifeGuard run helper (lg.py).

One small tool for the scheduled sync and for chat sessions, in any AI app. It answers "what is there to do
right now?" from the folder itself, keeps the state files, guards against overlapping runs, reads and renders
PDF pages, checks note health and writes the run log.

It never deletes files and never edits course material. The only vault files it writes are
"Homework Dashboard.md" (the sync time on the last line), new course folders (setup course) and files inside
".lifeguard/" (including alerts.json and schedule.json, which the dashboard reads; see board.py).

Run from the LifeGuard folder:  python3 .lifeguard/lg.py <command>   (Windows: py .lifeguard/lg.py <command>)
Setup and upkeep:
  env                   check this computer and folder (Python, packages, Obsidian plugins, settings, onboarding)
  setup show            all settings (the same ones the "הגדרות" page in Obsidian edits)
  setup set <key> <value>   one setting, for example: setup set style.tone playful (setup set lists the keys)
  setup timezone <IANA name> | name "<full name>" | semester "<Semester N>" YYYY-MM-DD
  setup course "<Semester N>" "<folder>" --short "<short name>" --label "<English label>" [--title "<official name>"]
               [--kind math|programming|writing|other] [--help default|never|on_request|hints] [--tag <slug>] [--lms-id <id>]
  setup lms --course-url "<url with {id}>" [--grades-url "<url with {id}>"] [--overview-url "<url>"]
  setup module <name> on|off      modules: planning, timetable, calendar, lms_download, recordings, submission_pdf
  setup usage light|standard|full  usage level presets (runs a day, automatic summaries, GIF, browser frequency)
  setup timetable show|clear | set   weekly classes on stdin, one per line "day|HH:MM|HH:MM|course folder|הרצאה|room"
  effort record "<note>" <hours> | effort show     the student's real hours, and the personal factor per course
  update [--check] [--force]   download the newest LifeGuard and replace the engine files only (never your notes)
  version
The sync:
  gate ["<task>"]       first command of a scheduled run: ends at once when there is nothing to do
  start "<task>"        take the run lock and print the plan for this run
  plan                  print a fresh plan (after filing, new notes or due/status changes)
  pdftext "<pdf>" [first [last]]   the text of PDF pages;  pdfinfo "<pdf>": pages and producer
  render "<pdf>" [first [last]] [--dpi N]    page images into the scratch folder, to look at
  move "<file>" "<folder/>" | backup "<file>" ... | unzip "<zip>" "<folder>"   safe file moves (never overwrite)
  notify check|add      keys one per line on stdin (or as arguments)
  lock take "<run id>" | lock release      the lecture lock
  cal ok [--full]       remember the calendar state after the calendar step (calendar module)
  check <files>         health check of specific notes (all problems)
  doctor [--full] [--all] [--baseline]       health check of changed notes / the whole vault
  finish --id <run id> [--quiet-end "<note>"]  progress, hubs, health check, sync time, notification candidates
  end --id <run id> [--sent 0|1] --note "<one line>"    record keys from stdin, write the run log, release the run lock
  week [YYYY-MM-DD] | now | log [N] | nosummary add "<path>" | set-week1 "<Semester N>" YYYY-MM-DD
  alert [list|all|add|done <id>|undo <id>]   the "דורש טיפול" board of the dashboard (board.py); add: "key || text || path" on stdin
  alert replies         unanswered replies on the board; alert respond: "id || Hebrew answer || done|keep" on stdin
  timetable set --from YYYY-MM-DD --to YYYY-MM-DD   class events "start|end|summary|type|location" on stdin (timetable module)
  schedule              rebuild and print the "היום" schedule of the dashboard
  replan need|busy|draft|apply|ok|units|tick   the weekly study plan (planning module, runbook/planning.md)
  browser start|done|seen|add lms|recordings   state of the browser steps (runbook/browser.md)
  intake [--since-start] | intake "<file>" ...    move downloaded files into the root Inbox
  dashboard-ref         after a design change of the dashboard: record it as the official version
Keys on stdin to finish, end and notify may carry a text: "key || Hebrew line || vault path"; action keys then wait
on the dashboard board until the student ticks them or the folder shows they were handled.
"""
import sys, os, re, json, glob, shutil, subprocess, hashlib, time, io
import datetime as dt

sys.dont_write_bytecode = True  # no __pycache__ folders inside the vault
SB = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SB)
INBOX = os.path.join(ROOT, 'Inbox')   # the one Inbox at the folder root: the student drops every download here
HOME = os.path.expanduser('~')
J = os.path.join

RLM = '‏'
HEB = re.compile(r'[֐-׿]')
STD_DIRS = ['Course Info', 'Lectures', 'Recitations', 'Homework', 'Reading', 'Summaries', 'Notes']
CUMUL = {'סיכום הקורס.md', 'דף נוסחאות ומשפטים.md', 'סיכום קריאות.md'}
PRE_WORDS = ('template', 'תבנית', 'לפני', 'before')
VER_RE = re.compile(r'\s*[-_]?\s*(?:לפני|אחרי|before|after|template|תבנית|annotated|filled|final)(?:\s*\d+)?\s*$', re.I)
COPY_RE = re.compile(r'\s*\(\d+\)\s*$')
PLACEHOLDER_RE = re.compile(r'(יתווספו|תתווסף)\s+כש')
DONE = 'הוגש'
READY = 'מוכן להגשה'

RUN_LOCK = J(SB, 'run_lock.json')
LEC_LOCK = J(SB, 'lecture_lock.json')
MAIL_STATE = J(SB, 'mail_state.json')
MAIL_Q = J(SB, 'mail_questions.json')
NOTIFIED = J(SB, 'notified.json')
CAL_STATE = J(SB, 'calendar_state.json')
RUNLOG = J(SB, 'runlog.jsonl')
BASELINE = J(SB, 'doctor_baseline.json')
STATE = J(SB, 'sb_state.json')
CONFIG = J(SB, 'config.json')
SCRATCH = J(SB, 'scratch.nosync')

VERSION_FILE = J(SB, 'VERSION')
MODULES = ('calendar', 'timetable', 'submission_pdf', 'planning', 'lms_download', 'recordings', 'mail', 'handwriting')
USER_MODULES = ('planning', 'timetable', 'calendar', 'lms_download', 'recordings', 'submission_pdf')
DAYS = ('sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat')

DEFAULT_CFG = {
    "student": {"name": "", "call_me": "", "institution": "", "degree": "", "background": ""},
    "language": "he",
    "timezone": "",
    "week_starts": "sunday",
    "semesters": {},
    "courses": {},
    "style": {"tone": "friendly", "analogies": True},
    "homework_help": "on_request",
    "usage": "standard",
    "summaries": {"auto": True, "diagrams": True, "gif": False, "questions": 8, "depth": "full"},
    "notify": {"summaries": True, "deadlines": True, "grades": True, "filing": True, "questions": True},
    "sync": {"runs_per_day": 3, "app": ""},
    "modules": {m: False for m in MODULES},
    "lms": {"name": "", "course_url": "", "grades_url": "", "grades_overview_url": ""},
    "onboarding": {"form": False, "ai": False},
    "timetable_calendar": "",
    "timetable_weekly": [],
    "planning": {"day_start": "08:00", "day_end": "20:00", "late_days": [], "late_start": "10:00", "days_off": [],
                 "max_hours": 5, "deep_min": 90, "light_min": 45, "prefer": "morning", "replan": "daily",
                 "busy_words": "", "skip_reading": []},
    "browser": {"lms": "daily", "recordings": "manual"},
    "no_summary": [],
    "run_lock_minutes": 45,
    "lecture_lock_minutes": 40,
}

# allowed values of the settings (the settings page offers the same choices)
CHOICES = {
    "language": ("he", "en", "ar", "ru"),
    "week_starts": ("sunday", "monday"),
    "style.tone": ("neutral", "friendly", "playful"),
    "homework_help": ("never", "on_request", "hints"),
    "summaries.depth": ("full", "compact"),
    "sync.app": ("", "claude", "chatgpt", "gemini", "other"),
    "usage": ("light", "standard", "full"),
    "planning.prefer": ("morning", "evening", "any"),
    "planning.replan": ("weekly", "daily", "on_change"),
    "browser.lms": ("manual", "daily", "every_sync"),
    "browser.recordings": ("manual", "weekly", "after_lecture"),
}
# usage levels: one choice on the settings page sets how much the AI works for the student (and how many tokens
# that costs). The student can still change each setting by hand afterwards.
USAGE = {
    'light': {'sync.runs_per_day': 1, 'summaries.auto': False, 'summaries.depth': 'compact', 'summaries.gif': False,
              'summaries.questions': 5, 'browser.lms': 'manual', 'browser.recordings': 'manual', 'planning.replan': 'weekly'},
    'standard': {'sync.runs_per_day': 3, 'summaries.auto': True, 'summaries.depth': 'full', 'summaries.gif': False,
                 'summaries.questions': 8, 'browser.lms': 'daily', 'browser.recordings': 'manual', 'planning.replan': 'daily'},
    'full': {'sync.runs_per_day': 12, 'summaries.auto': True, 'summaries.depth': 'full', 'summaries.gif': True,
             'summaries.questions': 8, 'browser.lms': 'every_sync', 'browser.recordings': 'after_lecture', 'planning.replan': 'on_change'},
}
TIME_KEYS = ("planning.day_start", "planning.day_end", "planning.late_start")
DAYLIST_KEYS = ("planning.days_off", "planning.late_days")
BOOL_KEYS = ("style.analogies", "summaries.auto", "summaries.diagrams", "summaries.gif", "notify.summaries", "notify.deadlines",
             "notify.grades", "notify.filing", "notify.questions", "onboarding.form", "onboarding.ai")
INT_KEYS = {"summaries.questions": (3, 15), "sync.runs_per_day": (1, 24), "planning.max_hours": (1, 12),
            "planning.deep_min": (50, 120), "planning.light_min": (20, 60)}
TEXT_KEYS = ("student.name", "student.call_me", "student.institution", "student.degree", "student.background",
             "planning.busy_words")
COURSE_KINDS = ("math", "programming", "writing", "other")
COURSE_HELP = ("default", "never", "on_request", "hints")


# ---------------------------------------------------------------- basics
def jload(p, default):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def jsave(p, obj, indent=1):
    data = json.dumps(obj, ensure_ascii=False, indent=indent)
    tmp = p + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(data)
        os.replace(tmp, p)
    except Exception:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(data)


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    disk = jload(CONFIG, {})
    for k, v in disk.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return cfg


CFG = load_cfg()


def mod(name):
    """True when the optional module is switched on in config.json ("modules")."""
    return bool((CFG.get('modules') or {}).get(name))


def py_cmd():
    return 'py' if os.name == 'nt' else 'python3'


def BOARD():
    """board.py: data for the dashboard sections "היום" and "דורש טיפול"."""
    import board
    return board


S_SELF = sys.modules[__name__]


def tzinfo():
    try:
        from zoneinfo import ZoneInfo
        if CFG.get('timezone'):
            return ZoneInfo(CFG['timezone'])
    except Exception:
        pass
    return dt.datetime.now().astimezone().tzinfo   # the computer's own time zone


TZ = tzinfo()


def now():
    return dt.datetime.now(TZ)


def utc_iso(d=None):
    d = d or dt.datetime.now(dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_utc(s):
    try:
        s = s.strip().replace('Z', '+00:00')
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d
    except Exception:
        return None


def parse_local(s):
    """'2026-11-15T23:00' or '2026-11-15' (frontmatter values) -> aware datetime, or None."""
    if s is None:
        return None
    s = str(s).strip().strip('"\'')
    if not s:
        return None
    for fmt in ('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
        try:
            return dt.datetime.strptime(s, fmt).replace(tzinfo=TZ)
        except ValueError:
            continue
    return None


def rel(p):
    return os.path.relpath(p, ROOT)


def read(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def backup(p):
    """Copy a file to a backup folder before the script edits it (same rule the run follows).
    Cloud runs: $HOME/sb_backup. On the Mac: ~/.lifeguard-backups/<date>/ (outside iCloud)."""
    try:
        d = J(HOME, 'sb_backup') if is_vm_home() else J(HOME, '.lifeguard-backups', now().strftime('%Y-%m-%d'))
        os.makedirs(d, exist_ok=True)
        shutil.copy(p, J(d, os.path.basename(p) + '.' + now().strftime('%m%d-%H%M%S') + '.bak'))
    except Exception:
        pass


def files_in(d, recursive=True):
    out = []
    if not os.path.isdir(d):
        return out
    for base, dirs, fs in os.walk(d):
        dirs[:] = sorted(x for x in dirs if not x.startswith('.'))
        for f in sorted(fs):
            if f.startswith('.') or f.endswith('.icloud'):
                continue
            out.append(J(base, f))
        if not recursive:
            break
    return out


FM_RE = re.compile(r'\A---\n(.*?)\n---[ \t]*(?:\n|\Z)', re.S)


def split_note(text):
    m = FM_RE.match(text)
    return (m.group(1), text[m.end():]) if m else (None, text)


def unq(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in '"\'':
        v = v[1:-1]
    return v


def fm_scalar(fm, key):
    if fm is None:
        return ''
    m = re.search(r'^%s:[ \t]*(.*)$' % re.escape(key), fm, re.M)
    return unq(m.group(1)) if m else ''


def fm_list(fm, key):
    if fm is None:
        return []
    m = re.search(r'^%s:[ \t]*(.*)$' % re.escape(key), fm, re.M)
    if not m:
        return []
    inline = m.group(1).strip()
    if inline.startswith('['):
        return [unq(x) for x in inline.strip('[]').split(',') if x.strip()]
    if inline:
        return [unq(inline)]
    out = []
    for line in fm[m.end():].split('\n')[1:]:
        lm = re.match(r'^[ \t]+-[ \t]+(.*)$', line)
        if lm:
            out.append(unq(lm.group(1)))
        elif line.strip() == '':
            continue
        else:
            break
    return out


def courses():
    out = []
    for sem in sorted(glob.glob(J(ROOT, 'Semester *'))):
        if not os.path.isdir(sem):
            continue
        for c in sorted(os.listdir(sem)):
            p = J(sem, c)
            if os.path.isdir(p) and not c.startswith(('_', '.')):
                out.append((os.path.basename(sem), c, p))
    return out


def ccfg(course):
    return CFG['courses'].get(course, {})


def short(course):
    return ccfg(course).get('short', course)


def week_of(date, semester):
    w1 = CFG['semesters'].get(semester, {}).get('week1')
    if not w1:
        return None
    d0 = dt.date.fromisoformat(w1)
    return (date - d0).days // 7 + 1


def week_name(date, semester):
    w = week_of(date, semester)
    return None if w is None else 'Week %02d' % w


def norm(s):
    return re.sub(r'\s+', ' ', s).strip().casefold()


def lecture_id(stem):
    s = stem
    while True:
        t = VER_RE.sub('', COPY_RE.sub('', s))
        if t == s:
            return s.strip()
        s = t


def is_pre(name):
    n = os.path.splitext(name)[0].casefold()
    return any(w in n for w in PRE_WORDS)


def ver_rank(name):
    stem = os.path.splitext(name)[0]
    if is_pre(stem):
        return (0, 0)
    m = re.search(r'(?:אחרי|after)\s*(\d+)', stem, re.I)
    return (1, int(m.group(1)) if m else 0)


def first_num(s):
    m = re.search(r'(\d+)', s)
    return int(m.group(1)) if m else 9999


def tail(mid):
    return mid.strip()[-16:]


# ---------------------------------------------------------------- state files
def load_notified():
    d = jload(NOTIFIED, {"notified": []})
    return d.get('notified', []) if isinstance(d, dict) else list(d)


def save_notified(keys):
    if os.path.exists(NOTIFIED):
        backup(NOTIFIED)
    jsave(NOTIFIED, {"notified": keys})


def fresh_keys(keys, known=None):
    known = set(known if known is not None else load_notified())
    out = []
    for k in keys:
        k = k.strip()
        if not k or k in out:
            continue
        base = k[:-6] if k.endswith(':incal') else k
        if k in known or base in known or base + ':incal' in known:
            continue
        out.append(k)
    return out


def add_keys(keys):
    cur = load_notified()
    known = set(cur)
    new = [k.strip() for k in keys if k.strip() and k.strip() not in known]
    new = list(dict.fromkeys(new))
    if new:
        save_notified(cur + new)
    return new


def stdin_lines():
    """Lines given on stdin. Some AI apps run commands with stdin open and empty: wait at most 2 seconds for data."""
    if sys.stdin is None or sys.stdin.isatty():
        return []
    data = ''
    if os.name != 'nt':
        try:
            import select
            r, _, _ = select.select([sys.stdin], [], [], 2.0)
            if not r:
                return []
        except Exception:
            pass
        data = sys.stdin.read()
    else:
        import threading
        box = []
        th = threading.Thread(target=lambda: box.append(sys.stdin.read()), daemon=True)
        th.start()
        th.join(2.0)
        data = box[0] if box else ''
    return [l.strip() for l in data.split('\n') if l.strip()]


def is_vm_home():
    """True in a cloud run or cloud chat (the device shell): every such session has its own home folder."""
    return bool(re.match(r'^[A-Za-z]+-[0-9A-Za-z]{12,}$', os.path.basename(HOME.rstrip('/'))))


def local_session():
    """On a Mac or Linux computer: the nearest ancestor process that is the AI app's agent (Claude, Codex/ChatGPT,
    Gemini) tells sessions apart. Empty when none is found (and always on Windows)."""
    try:
        pid = os.getppid()
        for _ in range(15):
            if pid <= 1:
                break
            out = subprocess.run(['ps', '-o', 'ppid=,command=', '-p', str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()
            if not out:
                break
            parts = out.split(None, 1)
            ppid, cmd = int(parts[0]), (parts[1] if len(parts) > 1 else '')
            exe = os.path.basename(cmd.split(' ')[0]).lower()
            if any(x in cmd.lower() for x in ('claude', 'codex', 'chatgpt', 'gemini', 'antigravity')) and exe not in ('python', 'python3', 'bash', 'zsh', 'sh', 'osascript'):
                return 'local-%d' % pid
            pid = ppid
    except Exception:
        pass
    return ''


def session_id():
    """Every cloud run and cloud chat has its own home folder on the device, so its name tells runs apart.
    On the Mac: $SB_SESSION if set, otherwise the Claude Code process of the session."""
    if is_vm_home():
        return os.path.basename(HOME.rstrip('/'))
    return os.environ.get('SB_SESSION', '').strip() or local_session()


SESSION = session_id()


def _utcnow():
    return dt.datetime.now(dt.timezone.utc)


def lock_minutes(lock):
    """(minutes since the run started, minutes since its last sign of life)."""
    since = parse_utc(lock.get('since') or '')
    seen = parse_utc(lock.get('last_seen') or '') or since
    if not since:
        return 999, 999
    return (_utcnow() - since).total_seconds() / 60, (_utcnow() - seen).total_seconds() / 60


def lock_is_active(lock):
    """A run lock counts while its run shows signs of life. Every lg.py command of the holder is a sign of life.
    A run whose plan was empty and that never came back after start is taken for dead after 5 minutes
    (such a run normally ends within a minute); any other run after 25 quiet minutes, or 90 minutes in all."""
    if not (lock.get('holder') and lock.get('since')):
        return False
    age, quiet = lock_minutes(lock)
    if age > 90:
        return False
    idle_plan = not any((lock.get('plan') or {}).values())
    no_beat = (lock.get('last_seen') or lock.get('since')) == lock.get('since')
    return quiet < (5 if (idle_plan and no_beat) else 25)


def is_mine(lock):
    return bool(SESSION) and bool(lock.get('holder')) and lock.get('session') == SESSION


def heartbeat():
    lock = jload(RUN_LOCK, {})
    if is_mine(lock):
        seen = parse_utc(lock.get('last_seen') or '')
        if not seen or (_utcnow() - seen).total_seconds() > 45:
            lock['last_seen'] = utc_iso()
            jsave(RUN_LOCK, lock)


def load_state():
    return jload(STATE, {})


def save_state(st):
    jsave(STATE, st)


# ---------------------------------------------------------------- scanning
def scan_course(sem, course, cpath, today):
    """Everything the plan needs to know about one course."""
    r = {'sem': sem, 'course': course, 'inbox': [], 'loose': [], 'partial': [], 'recent': [], 'backlog': [],
         'update': [], 'needfull': [], 'not_embedded': [], 'no_formula': [], 'read_todo': [], 'read_not_embedded': [],
         'sheet_no_note': [], 'placeholder_ready': [], 'tpl_missing': [], 'needpdf': [], 'nodue': [], 'no_progress_row': [],
         'unfiled': [], 'notes': [], 'new_dirs': [], 'dup_summaries': []}
    # standard subfolders
    for d in STD_DIRS:
        p = J(cpath, d)
        if not os.path.isdir(p):
            try:
                os.makedirs(p, exist_ok=True)
                r['new_dirs'].append(d)
            except Exception:
                pass
    # .md files are the student's own notes (or the generated hub): never filed, so never listed
    r['inbox'] = [os.path.relpath(f, J(cpath, 'Inbox')) for f in files_in(J(cpath, 'Inbox')) if not f.endswith('.md')]
    r['loose'] = [f for f in (os.path.basename(x) for x in files_in(cpath, recursive=False)) if not f.endswith('.md')]

    # ---- lectures and lecture summaries
    sums = []
    sdir = J(cpath, 'Summaries')
    for p in files_in(sdir):
        if not p.endswith('.md'):
            continue
        rp = os.path.relpath(p, sdir)
        if rp.split(os.sep)[0] in ('Readings', 'assets') or os.path.basename(p) in CUMUL:
            continue
        fm, _ = split_note(read(p))
        src = fm_scalar(fm, 'source')
        cov = {os.path.basename(x) for x in [src] + fm_list(fm, 'sources') + fm_list(fm, 'versions_done') if x}
        sums.append({'path': p, 'stem': os.path.basename(p)[:-3], 'source': os.path.basename(src) if src else '',
                     'done': {os.path.basename(x) for x in fm_list(fm, 'versions_done')}, 'cover': cov,
                     'build': fm_scalar(fm, 'build'), 'date': fm_scalar(fm, 'date'),
                     'pages': fm_scalar(fm, 'covered_pages'), 'total': fm_scalar(fm, 'total_pages')})
    seen = {}
    for s in sums:
        k = norm(lecture_id(s['stem']))
        if k in seen:
            r['dup_summaries'].append((os.path.relpath(seen[k], cpath), os.path.relpath(s['path'], cpath)))
        else:
            seen[k] = s['path']
    nosum = {norm(x) for x in CFG.get('no_summary', [])}
    groups = {}
    ldir = J(cpath, 'Lectures')
    for p in files_in(ldir):
        if norm(rel(p)) in nosum:
            continue
        gid = norm(lecture_id(os.path.splitext(os.path.basename(p))[0]))
        groups.setdefault(gid, []).append(p)
    inbox_ids = {}
    for f in r['inbox'] + r['loose']:
        b = os.path.basename(f)
        inbox_ids.setdefault(norm(lecture_id(os.path.splitext(b)[0])), []).append(b)
    used = set()
    for gid, fs in groups.items():
        names = [os.path.basename(f) for f in fs]
        s = next((x for x in sums if x['cover'] & set(names)), None) or \
            next((x for x in sums if norm(lecture_id(x['stem'])) == gid), None)
        best = max(names, key=ver_rank)
        newest = max(os.path.getmtime(f) for f in fs)
        if s is None:
            item = {'files': [os.path.relpath(f, cpath) for f in sorted(fs)], 'best': best,
                    'age_days': round((time.time() - newest) / 86400, 1)}
            (r['recent'] if item['age_days'] <= 14 else r['backlog']).append(item)
            continue
        used.add(s['path'])
        sp = os.path.relpath(s['path'], cpath)
        if s['source'] and is_pre(s['source']) and max(ver_rank(n) for n in names)[0] == 0:
            full_in_inbox = [b for b in inbox_ids.get(gid, []) if not is_pre(b)]
            if not full_in_inbox:
                r['needfull'].append({'summary': sp, 'stem': s['stem'], 'date': s['date']})
        if s['build']:
            continue  # a partial summary belongs to the fast pass until it is complete
        if s['source'] and best != s['source'] and best not in s['done'] and ver_rank(best) > ver_rank(s['source']):
            r['update'].append({'summary': sp, 'new': os.path.relpath(next(f for f in fs if os.path.basename(f) == best), cpath)})
    for s in sums:
        if s['build']:
            r['partial'].append({'summary': os.path.relpath(s['path'], cpath), 'build': s['build'],
                                 'pages': s['pages'], 'total': s['total']})
    r['recent'].sort(key=lambda x: x['age_days'])
    r['backlog'].sort(key=lambda x: (first_num(x['best']), -x['age_days']))
    cs = J(sdir, 'סיכום הקורס.md')
    cs_text = read(cs) if os.path.exists(cs) else None
    fs_path = J(sdir, 'דף נוסחאות ומשפטים.md')
    fs_text = read(fs_path) if os.path.exists(fs_path) else None
    for s in sums:
        sp = os.path.relpath(s['path'], cpath)
        if cs_text is None or '![[%s]]' % s['stem'] not in cs_text:
            r['not_embedded'].append(sp)
        if not s['build'] and (fs_text is None or not re.search(r'\[\[%s[#|\]]' % re.escape(s['stem']), fs_text)):
            r['no_formula'].append(sp)

    # ---- homework notes
    hdir = J(cpath, 'Homework')
    hfiles = files_in(hdir)
    hdirs = []
    for base, dirs, _ in os.walk(hdir):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        hdirs += [J(base, d) for d in dirs]
    notes = {}
    for p in hfiles:
        if not p.endswith('.md'):
            continue
        fm, body = split_note(read(p))
        if fm is None or 'homework' not in fm:
            continue
        n = {'path': p, 'file': os.path.basename(p), 'stem': os.path.basename(p)[:-3], 'course': course,
             'hw': fm_scalar(fm, 'hw'), 'title': fm_scalar(fm, 'title'), 'type': fm_scalar(fm, 'type'),
             'due': fm_scalar(fm, 'due'), 'status': fm_scalar(fm, 'status'), 'progress': fm_scalar(fm, 'progress'),
             'lecture': fm_scalar(fm, 'lecture'), 'placeholder': bool(PLACEHOLDER_RE.search(body)),
             'effort_hours': fm_scalar(fm, 'effort_hours'), 'submitted': fm_scalar(fm, 'submitted')}
        notes[p] = n
        r['notes'].append(n)
    auto = ccfg(course).get('auto_hw_notes', True)
    sheet_stems = {}
    for p in hfiles:
        m = re.match(r'^((?:HW|Assignment )\d+ .+?) assignment\.[A-Za-z0-9]+$', os.path.basename(p))
        if m:
            sheet_stems.setdefault(J(os.path.dirname(p), m.group(1)), os.path.basename(p))
    for d in hdirs:
        m = re.match(r'^(HW\d+ .+?) questions$', os.path.basename(d))
        if m:
            sheet_stems.setdefault(J(os.path.dirname(d), m.group(1)), os.path.basename(d) + '/')
    for stem_path, sheet in sorted(sheet_stems.items()):
        if auto and not os.path.exists(stem_path + '.md'):
            r['sheet_no_note'].append(os.path.relpath(J(os.path.dirname(stem_path), sheet), cpath))
    for p, n in notes.items():
        open_ = n['status'] != DONE
        has_sheet = J(os.path.dirname(p), n['stem']) in sheet_stems
        if n['placeholder'] and open_:
            if has_sheet:
                r['placeholder_ready'].append(os.path.relpath(p, cpath))
            else:
                r['needpdf'].append(n)
        if open_ and not n['due']:
            r['nodue'].append(n)
        # handwritten courses: a GoodNotes template for every assignment from config "handwritten_from"
        hw_from = ccfg(course).get('handwritten_from')
        try:
            hand = hw_from is not None and int(n['hw'] or -1) >= int(hw_from)
        except ValueError:
            hand = False
        if hand and open_ and has_sheet and not os.path.exists(J(os.path.dirname(p), n['stem'] + ' template.pdf')):
            r['tpl_missing'].append(os.path.relpath(p, cpath))
    # ---- readings
    rnotes = [n for n in r['notes'] if n['type'] == 'reading']
    rtexts = {n['path']: read(n['path']) for n in rnotes}
    rsdir = J(sdir, 'Readings')
    rsums = [p for p in files_in(rsdir) if p.endswith('.md')]
    summarized = set()
    for p in rsums:
        fm, _ = split_note(read(p))
        src = fm_scalar(fm, 'source')
        if src:
            summarized.add(os.path.basename(src))
    for f in files_in(J(cpath, 'Reading')):
        b = os.path.basename(f)
        if b in summarized:
            continue
        listed = [n for n in rnotes if b in rtexts[n['path']]]
        if listed:
            lec = min(first_num(n['lecture'] or n['stem']) for n in listed)
            r['read_todo'].append({'file': 'Reading/' + os.path.relpath(f, J(cpath, 'Reading')), 'lecture': lec})
    r['read_todo'].sort(key=lambda x: x['lecture'])
    rc = J(sdir, 'סיכום קריאות.md')
    rc_text = read(rc) if os.path.exists(rc) else None
    for p in rsums:
        if rc_text is None or '![[%s]]' % os.path.basename(p)[:-3] not in rc_text:
            r['read_not_embedded'].append(os.path.relpath(p, cpath))

    # ---- files that are not inside a week folder
    for sub in ('Homework', 'Lectures', 'Summaries', J('Summaries', 'Readings')):
        for f in files_in(J(cpath, sub), recursive=False):
            if os.path.basename(f) in CUMUL:
                continue
            r['unfiled'].append(os.path.relpath(f, cpath))
    return r


def calendar_desired(all_notes, n0):
    """marker -> what the calendar should hold, for notes with a due date in the future."""
    want = {}
    for n in all_notes:
        due = parse_local(n['due'])
        if not due or due <= n0:
            continue
        marker = 'lifeguard:%s:%s' % (n['course'], n['stem'])
        if n['title']:
            summary = n['title'] if n['type'] == 'reading' else 'הגשה: ' + n['title']
        else:
            summary = 'הגשה: %s, תרגיל %s' % (short(n['course']), n['hw'])
        want[marker] = {'end': due.strftime('%Y-%m-%dT%H:%M'), 'start': (due - dt.timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M'),
                        'state': 'submitted' if n['status'] == DONE else 'open', 'summary': summary,
                        'file': n['stem'], 'reading': n['type'] == 'reading'}
    return want


def deadline_items(all_notes, n0):
    due2, overdue = [], []
    for n in all_notes:
        if n['status'] == DONE:
            continue
        due = parse_local(n['due'])
        if not due:
            continue
        duestr = due.strftime('%Y-%m-%dT%H:%M')
        delta = due - n0
        name = n['title'] or '%s תרגיל %s' % (short(n['course']), n['hw'])
        info = '%s | הגשה %s | התקדמות %s%%' % (name, due.strftime('%d.%m %H:%M'), n['progress'] or '0')
        if dt.timedelta(0) <= delta <= dt.timedelta(days=2):
            hours = int(delta.total_seconds() // 3600)
            left = 'נשארו %d שעות' % hours if hours >= 2 else 'נשארה פחות משעתיים'
            due2.append(('due2:%s:%s:%s' % (n['course'], n['file'], duestr), info + ' | ' + left +
                         (' | קריאה: ' + rel(n['path']) if n['type'] == 'reading' else '')))
        elif dt.timedelta(0) < -delta <= dt.timedelta(hours=24):
            overdue.append(('overdue:%s:%s:%s' % (n['course'], n['file'], duestr), info + ' | עבר המועד'))
    return due2, overdue


def build_plan():
    apply_settings()
    n0 = now()
    today = n0.date()
    plan = {'now': n0, 'courses': [], 'errors': [], 'notes': []}
    for sem, course, cpath in courses():
        try:
            c = scan_course(sem, course, cpath, today)
            plan['courses'].append(c)
            plan['notes'] += c['notes']
        except Exception as e:
            plan['errors'].append('%s: %s: %s' % (course, type(e).__name__, e))
    os.makedirs(INBOX, exist_ok=True)
    plan['root_inbox'] = [os.path.relpath(f, INBOX) for f in files_in(INBOX) if not f.endswith('.md')]
    plan['cal_want'] = calendar_desired(plan['notes'], n0)
    plan['due2'], plan['overdue'] = deadline_items(plan['notes'], n0)
    return plan


def needfull_status(item, n0):
    """'yes' when 24 hours have certainly passed since the lecture, 'no', 'check' or 'nodate'."""
    d = parse_local(item['date'])
    if not d:
        return 'nodate'
    days = (n0.date() - d.date()).days
    return 'yes' if days >= 2 else 'check' if days == 1 else 'no'


def lecture_hint(name):
    """'lecture', 'other' or 'unknown', by file name only. The run decides by the first page."""
    n = name.casefold()
    if re.search(r'hw\s*\d|homework|assignment|exercise|quiz|תרגיל|בוחן|recitation|tirgul|תרגול|syllabus|סילבוס|solution|פתרון'
                 r'|^week[_ ]?\d|moed|exam|מבחן|בחינה|guidelines|הנחיות|נוסחאות|formula'
                 r'|\.(zip|py|xlsx?|csv|png|jpe?g|heic|txt|md|docx?)$', n):
        return 'other'
    if re.search(r'lecture|lesson|הרצאה|שיעור|lec[\s_\-]*\d', n) or is_pre(name) or re.search(r'אחרי|after', n):
        return 'lecture'
    return 'unknown'


HINT_TEXT = {'lecture': ' (looks like a lecture)', 'unknown': ' (unclear by name, check the first page)', 'other': ''}


def cal_todo(plan):
    st = jload(CAL_STATE, {})
    want = plan['cal_want']
    full = st.get('verified_on') != plan['now'].strftime('%Y-%m-%d')
    cached = st.get('events', {})
    diff = [m for m, w in want.items() if cached.get(m) != [w['end'], w['state']]]
    return full, diff


def print_plan(plan, header=None, only_fast=False):
    n0 = plan['now']
    out = []
    P = out.append
    sems = sorted({c['sem'] for c in plan['courses']})
    wk = ', '.join('%s %s' % (s, week_name(n0.date(), s) or 'week 1 date not set') for s in sems)
    P('LIFEGUARD PLAN  %s (%s)  %s' % (n0.strftime('%Y-%m-%d %H:%M %a'), CFG.get('timezone') or 'local time', wk))
    if header:
        out += header
    sections_idle = []

    def sec(title, lines, readme=None):
        if lines:
            P('')
            P('[%s]%s' % (title, '  read first: ' + readme if readme else ''))
            out.extend('  ' + l for l in lines)
        else:
            sections_idle.append(title)

    # questions
    q = jload(MAIL_Q, {'questions': []}).get('questions', [])
    ql = ['apply now, then mark "applied": …%s | %s | answer: %s' % (tail(x.get('id', '')), x.get('question', ''), x.get('answer', ''))
          for x in q if x.get('status') == 'answered']
    if not only_fast:
        if mod('mail'):
            sec('answered questions', ql, '.lifeguard/runbook/mail.md')
        try:
            rl = BOARD().reply_plan_lines(S_SELF)
        except Exception as e:
            rl = ['replies could not be read (%s: %s); skip them this run' % (type(e).__name__, e)]
        sec('replies on the board', rl, '.lifeguard/runbook/replies.md')

    # fast pass
    fl, maybe_lectures, waiting = [], [], []
    reported = set(load_notified())
    for f in plan.get('root_inbox', []):
        if 'inbox:_:%s' % os.path.basename(f) in reported and not plan.get('recheck_inbox'):
            waiting.append('Inbox/' + f)
            continue
        h = lecture_hint(os.path.basename(f))
        line = 'inbox file, course by content: Inbox/%s%s' % (f, HINT_TEXT[h])
        fl.append(line)
        if h != 'other':
            maybe_lectures.append(line)
    for c in plan['courses']:
        for kind, names in (('inbox file: %s/Inbox/%s', c['inbox']), ('loose file in course root: %s/%s', c['loose'])):
            for f in names:
                if 'inbox:%s:%s' % (c['course'], os.path.basename(f)) in reported and not plan.get('recheck_inbox'):
                    # could not be filed and the student was already asked: looked at again only in the first run of each day
                    waiting.append((kind % (c['course'], f)).split(': ', 1)[1])
                    continue
                h = lecture_hint(os.path.basename(f))
                line = kind % (c['course'], f) + HINT_TEXT[h]
                fl.append(line)
                if h != 'other':
                    maybe_lectures.append(line)
    fp = []
    for c in plan['courses']:
        for x in c['partial']:
            fp.append('partial summary, finish it first: %s/%s (build: %s, pages %s of %s)' % (c['course'], x['summary'], x['build'], x['pages'] or '?', x['total'] or '?'))
    for c in plan['courses']:
        for x in (c['recent'] if CFG['summaries'].get('auto', True) else []):   # summaries only on request: nothing to write by itself
            fp.append('lecture without a summary (%s days old): %s: %s' % (x['age_days'], c['course'], ' + '.join(x['files'])))
    lock = jload(LEC_LOCK, {})
    lock_line = []
    if lock.get('holder'):
        d = parse_utc(lock.get('since', ''))
        age = (dt.datetime.now(dt.timezone.utc) - d).total_seconds() / 60 if d else 999
        lock_line = ['lecture lock: held by "%s" for %d min%s' % (lock['holder'], age, '' if age < CFG['lecture_lock_minutes'] else ' (stale, may be taken)')]
    if fp or maybe_lectures:
        sec('fast lecture pass', lock_line + maybe_lectures + fp, '.lifeguard/lecture_fast.md')
    else:
        sections_idle.append('fast lecture pass')
    if only_fast:
        if sections_idle:
            P('')
            P('no lecture work: end the run now.')
        print('\n'.join(out))
        return
    sec('filing', fl, '.lifeguard/runbook/conventions.md and .lifeguard/runbook/filing.md')

    # summaries
    sl = []
    for c in plan['courses']:
        for x in c['update']:
            sl.append('update in place from the newer version: %s/%s  <-  %s' % (c['course'], x['summary'], x['new']))
    for c in plan['courses']:
        for x in c['needfull']:
            stt = needfull_status(x, n0)
            key = 'needfull:%s:%s:%s' % (c['course'], x['stem'], n0.strftime('%Y-%m-%d'))
            if stt == 'yes':
                continue  # reported by finish as a notification candidate
            if stt == 'check':
                sl.append('full version missing: %s/%s, lecture date %s. Ask for it only if the lecture started 24 hours ago or more; then use key %s' % (c['course'], x['summary'], x['date'], key))
            elif stt == 'nodate':
                sl.append('full version missing and lecture date unknown: %s/%s. Find the lecture date (slides, file date, or the class calendar when the timetable module is on), write it into the frontmatter date field (not for a partial summary); 24 hours after the lecture use key %s' % (c['course'], x['summary'], key))
    for c in plan['courses']:
        for x in (c['backlog'][:1] if CFG['summaries'].get('auto', True) else []):
            sl.append('backlog, lecture older than 14 days without a summary (at most 1 per run, oldest first; if it is a reference sheet and not a lecture: lg.py nosummary add "<path>"): %s: %s' % (c['course'], ' + '.join(x['files'])))
        for x in c['not_embedded']:
            sl.append('lecture summary not embedded in "Summaries/סיכום הקורס.md": %s/%s' % (c['course'], x))
        for x in c['no_formula']:
            sl.append('lecture summary without a section in "Summaries/דף נוסחאות ומשפטים.md": %s/%s' % (c['course'], x))
        for a, b in c['dup_summaries']:
            sl.append('two summaries for the same lecture: %s: "%s" and "%s"' % (c['course'], a, b))
    sec('lecture summaries', sl, '.lifeguard/runbook/conventions.md and .lifeguard/runbook/summaries.md')

    # readings
    rl = []
    for c in plan['courses']:
        todo = c['read_todo']
        for x in todo[:2]:
            rl.append('reading listed in a reading note, no summary yet (class %s): %s/%s' % (x['lecture'], c['course'], x['file']))
        if len(todo) > 2:
            rl.append('(%d more readings wait for later runs in %s)' % (len(todo) - 2, c['course']))
        for x in c['read_not_embedded']:
            rl.append('reading summary not embedded in "Summaries/סיכום קריאות.md": %s/%s' % (c['course'], x))
    sec('reading summaries', rl, '.lifeguard/runbook/conventions.md and .lifeguard/runbook/readings.md')

    # homework
    hl = []
    for c in plan['courses']:
        for x in c['sheet_no_note']:
            hl.append('assignment sheet without a homework note: %s/%s' % (c['course'], x))
        for x in c['placeholder_ready']:
            hl.append('assignment sheet arrived, replace the placeholder body once: %s/%s' % (c['course'], x))
        for x in c['tpl_missing']:
            hl.append('GoodNotes template missing (build it, homework.md "Handwritten homework"): %s/%s' % (c['course'], x))
        for x in c['unfiled']:
            hl.append('not inside a week folder, move it: %s/%s' % (c['course'], x))
        if c['course'] not in CFG['courses']:
            hl.append('new course folder "%s" is not registered: run lg.py setup course "%s" "%s" --short "<short Hebrew name>" --label "<short English label>" and mention it in the report' % (c['course'], c['sem'], c['course']))
    for s in sems:
        if not CFG['semesters'].get(s, {}).get('week1'):
            hl.append('%s has no start date: ask the student for the first day of the semester (or take the first class on the class calendar when the timetable module is on), run: lg.py setup semester "%s" YYYY-MM-DD, and mention the date in the report' % (s, s))
    sec('homework notes and folders', hl, '.lifeguard/runbook/conventions.md and .lifeguard/runbook/homework.md')

    # calendar (module)
    full, diff = cal_todo(plan)
    want = plan['cal_want'] if mod('calendar') else {}
    diff = diff if mod('calendar') else []
    cl = []
    if full and want:
        cl.append('first check today: list_events once (fullText "lifeguard") and verify all %d markers below, then run: lg.py cal ok --full' % len(want))
        show = sorted(want)
    else:
        show = sorted(diff)
        if show:
            cl.append('changed since the last calendar check, fix these, then run: lg.py cal ok')
    for m in show:
        w = want[m]
        cl.append('%s | %s | %s -> %s | %s' % (m, w['summary'], w['start'].replace('T', ' '), w['end'][11:],
                                              'submitted: event must have no reminders' if w['state'] == 'submitted' else 'open: event with reminders'))
    sec('calendar', cl, '.lifeguard/runbook/calendar.md')
    if mod('timetable'):
        try:
            sec('timetable', BOARD().plan_lines(S_SELF), '.lifeguard/runbook/schedule.md')
        except Exception as e:
            plan['errors'].append('timetable: %s: %s' % (type(e).__name__, e))

    # deadlines (for information; finish reports the notification candidates)
    dl = ['%s' % info for _, info in plan['due2']] + ['%s' % info for _, info in plan['overdue']]
    if dl:
        P('')
        P('[deadlines, for information] ' + ' ;; '.join(dl))
    made = ['%s (%s)' % (c['course'], ', '.join(c['new_dirs'])) for c in plan['courses'] if c['new_dirs']]
    if made:
        P('')
        P('[for information] created missing subfolders: ' + '; '.join(made))
    if waiting:
        P('')
        P('[for information] still waiting for the student, already reported as unclear, leave them: ' + '; '.join(waiting))
    if plan['errors']:
        P('')
        P('[script errors, mention them in the report]')
        out.extend('  ' + e for e in plan['errors'])
    P('')
    P('nothing to do in: ' + (', '.join(sections_idle) if sections_idle else '(every section has work)') + '. Skip those sections and their files.')
    print('\n'.join(out))


def plan_counts(plan):
    cs = plan['courses']
    return {'inbox': sum(len(c['inbox']) + len(c['loose']) for c in cs) + len(plan.get('root_inbox', [])),
            'partial': sum(len(c['partial']) for c in cs), 'lectures': sum(len(c['recent']) + len(c['backlog']) for c in cs),
            'updates': sum(len(c['update']) for c in cs), 'readings': sum(len(c['read_todo']) for c in cs),
            'hw': sum(len(c['sheet_no_note']) + len(c['placeholder_ready']) + len(c['tpl_missing']) for c in cs)}


# ---------------------------------------------------------------- commands: run
def cmd_start(argv):
    task = argv[0] if argv else 'manual'
    n0 = now()
    lock = jload(RUN_LOCK, {})
    again = is_mine(lock) and bool(lock.get('id'))  # the same run called start again (for example a retried call)
    busy = (not again) and lock_is_active(lock)
    age = lock_minutes(lock)[0]
    rid = lock['id'] if again else n0.strftime('%m%d-%H%M') + '-' + hashlib.sha1(os.urandom(8)).hexdigest()[:4]
    plan = build_plan()
    ms = jload(MAIL_STATE, None) if mod('mail') else {}
    if ms is None:
        ms = {'last_checked': utc_iso(dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)), 'processed': [],
              'rules': {'skip_senders': []}}
        jsave(MAIL_STATE, ms)
    lc = parse_utc(ms.get('last_checked', '')) or dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
    after = utc_iso(lc - dt.timedelta(minutes=15))
    if busy:
        header = ['run id: %s   ANOTHER RUN IS ACTIVE ("%s", started %d min ago).' % (rid, lock.get('holder'), age),
                  'Do ONLY the fast lecture pass below if it lists work and the lecture lock is free. No mail, filing, notes, calendar or finish.',
                  'When done: python3 .lifeguard/lg.py end --id %s --note "<one Hebrew line>"' % rid]
        print_plan(plan, header, only_fast=True)
        return
    mail_line = ('mail: search afterDateTime %s | skip senders: %s | open questions: %d' % (
        after, ', '.join(ms.get('rules', {}).get('skip_senders', [])) or 'none',
        sum(1 for x in jload(MAIL_Q, {'questions': []}).get('questions', []) if x.get('status') == 'open'))) if mod('mail') else 'mail: module off'

    if again:
        lock['last_seen'] = utc_iso()
        jsave(RUN_LOCK, lock)
        print_plan(plan, ['run id: %s   (this run already holds the run lock: start was called again, carry on as the same run)' % rid, mail_line])
        return
    if lock.get('holder'):   # a lock that is still held here belongs to a run that died
        log_abandoned(lock, n0)
    stamp = utc_iso()
    jsave(RUN_LOCK, {'holder': task, 'since': stamp, 'last_seen': stamp, 'session': SESSION, 'id': rid,
                     'start_local': n0.strftime('%Y-%m-%dT%H:%M:%S'),
                     'notified_at_start': len(load_notified()), 'plan': plan_counts(plan)})
    st = load_state()
    if st.get('inbox_recheck_on') != n0.strftime('%Y-%m-%d'):
        st['inbox_recheck_on'] = n0.strftime('%Y-%m-%d')
        save_state(st)
        plan['recheck_inbox'] = True
    print_plan(plan, ['run id: %s   (run lock taken)' % rid, mail_line])


def cmd_plan(argv):
    print_plan(build_plan())


def run_script(name, args, timeout):
    try:
        r = subprocess.run([sys.executable, J(SB, name)] + args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, '', 'timeout after %ds' % timeout
    except Exception as e:
        return 1, '', '%s: %s' % (type(e).__name__, e)


DASH_REF = J(SB, 'dashboard_ref.md')        # the current official dashboard note, whole
DASH_HIST = J(SB, 'dashboard_hist.json')    # md5 of the bodies of earlier official versions
SYNC_LINE_RE = r'<p class="hw-sync">[^<]*</p>'


def dash_body(t):
    return hashlib.md5(re.sub(SYNC_LINE_RE, '', t).encode('utf-8')).hexdigest()


def heal_dashboard(t):
    """Obsidian on the phone or iPad can push an old copy of the dashboard back through iCloud
    (03.12.2026: the copy of 02.12 07:41 replaced the current one at 08:03, when the phone opened it).
    When the note equals an earlier official version, the current official one goes back.
    Any other difference (an edit of the student's) is left alone."""
    if not os.path.exists(DASH_REF):
        return t, None
    ref = read(DASH_REF)
    cur = dash_body(t)
    if cur == dash_body(ref) or cur not in jload(DASH_HIST, {}).get('old', []):
        return t, None
    return ref, 'dashboard: an older copy (Obsidian on the phone or iPad, through iCloud) had replaced it; the current version was put back'


def cmd_dashboard_ref(argv):
    """Record the dashboard as it is now as the official version; argv: older copies to recognize."""
    p = J(ROOT, 'Homework Dashboard.md')
    t = read(p)
    now_b = dash_body(t)
    h = jload(DASH_HIST, {})
    old = h.get('old', [])
    olds = [read(DASH_REF)] if os.path.exists(DASH_REF) else []
    for b in argv:
        try:
            olds.append(read(b))
        except Exception as e:
            print('skipped %s: %s' % (b, e))
    for o in olds:
        x = dash_body(o)
        if x != now_b and x not in old:
            old.append(x)
    old = [x for x in old if x != now_b]
    with open(DASH_REF, 'w', encoding='utf-8') as f:
        f.write(t)
    jsave(DASH_HIST, {'old': old})
    print('dashboard reference saved; %d older version(s) will be put right if they come back' % len(old))


def update_sync_line():
    p = J(ROOT, 'Homework Dashboard.md')
    try:
        t0 = read(p)
        t, healed = heal_dashboard(t0)
        line = '<p class="hw-sync">סנכרון אוטומטי אחרון: %s</p>' % now().strftime('%d.%m.%Y %H:%M')
        ms = list(re.finditer(r'<p class="hw-sync">[^<]*</p>', t))
        if not ms:
            return 'dashboard: sync line not found, nothing changed'
        m = ms[-1]
        t2 = t[:m.start()] + line + t[m.end():]
        if t2 != t0:
            backup(p)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(t2)
        return healed
    except Exception as e:
        return 'dashboard: %s: %s' % (type(e).__name__, e)


def cmd_finish(argv):
    quiet_note, rid = None, ''
    if '--quiet-end' in argv:
        i = argv.index('--quiet-end')
        quiet_note = argv[i + 1] if i + 1 < len(argv) else ''
    if '--id' in argv:
        i = argv.index('--id')
        rid = argv[i + 1] if i + 1 < len(argv) else ''
    extra_lines = stdin_lines()
    extra = BOARD().keys_only(extra_lines)
    lock = jload(RUN_LOCK, {})
    if is_mine(lock) and lock.get('id'):
        rid = lock['id']  # this session holds the lock, a mistyped id does not matter
    if not rid or lock.get('id') != rid:
        print('finish refused: run id "%s" does not hold the run lock (holder id: "%s"). A second run never runs finish; '
              'it only ends with: lg.py end --id <its own id> --note "..."' % (rid, lock.get('id', '')))
        sys.exit(1)
    out = []
    problems = 0
    # 1. progress
    rc, so, se = run_script('progress.py', ['.'], 900)
    changed = [l.strip() for l in so.split('\n') if 'STATUS' in l]
    if rc != 0:
        out.append('progress.py FAILED: ' + (se.strip().split('\n')[-1] if se.strip() else 'exit %d' % rc))
        problems += 1
    for l in changed:
        out.append('status moved: ' + l)
    # 2. hubs
    rc, so, se = run_script('build_hubs.py', [], 300)
    hubfail = None
    if rc != 0:
        hubfail = 'hubfail:' + now().strftime('%Y-%m-%d')
        out.append('build_hubs.py FAILED: ' + (se.strip().split('\n')[-1] if se.strip() else 'exit %d' % rc))
        problems += 1
    else:
        out += ['hubs: ' + l for l in so.strip().split('\n') if l.strip()]
    # 3. health check
    start = parse_local(lock.get('start_local', '')) if lock.get('start_local') else None
    since = (start.timestamp() - 5) if start else time.time() - 3600
    st = load_state()
    today = now().strftime('%Y-%m-%d')
    full = st.get('doctor_full_on') != today
    probs = doctor(None if full else since, new_only=True)
    if full:
        st['doctor_full_on'] = today
        save_state(st)
    if probs:
        problems += len(probs)
        out.append('health check, %d new problem(s)%s. Each is reported once. Fix the ones in summaries, hubs and notes that the sync writes '
                   '(then: lg.py check "<file>"); never edit the student\'s own text, mention those in the report as one line:' % (len(probs), ' (daily full check)' if full else ''))
        out += ['  ' + p for p in probs[:25]]
        if len(probs) > 25:
            out.append('  ... and %d more (lg.py doctor --all)' % (len(probs) - 25))
        base = jload(BASELINE, {})
        base['known'] = base.get('known', []) + probs
        jsave(BASELINE, base)
    # 4. dashboard sync time
    err = update_sync_line()
    if err:
        out.append(err)
    # 5. notification candidates
    plan = build_plan()
    n0 = plan['now']
    cands = list(plan['due2']) + list(plan['overdue'])
    for c in plan['courses']:
        for n in c['nodue']:
            if n['hw']:
                cands.append(('nodue:%s:HW%s' % (c['course'], n['hw']), '%s תרגיל %s, אין מועד הגשה בפתק' % (short(c['course']), n['hw'])))
        for n in c['needpdf']:
            item = 'HW' + n['hw'] if n['hw'] else n['stem']
            cands.append(('needpdf:%s:%s:%s' % (c['course'], item, today), '%s %s: דף המטלה עוד לא ב Inbox, צריך להוריד אותו לשם' % (short(c['course']), item)))
        for x in c['needfull']:
            if needfull_status(x, n0) == 'yes':
                cands.append(('needfull:%s:%s:%s' % (c['course'], x['stem'], today), '%s %s: הסיכום נבנה מגרסת טרום שיעור (הרצאה מ %s), לבקש את הגרסה המלאה ל Inbox' % (short(c['course']), x['stem'], x['date'])))
    if hubfail:
        cands.append((hubfail, 'build_hubs.py נכשל'))
    try:
        ea = effort_ask_line(plan, n0)
    except Exception:
        ea = None
    if ea:
        extra_lines = list(extra_lines) + [ea]
        k, _, t = ea.partition(' || ')
        cands.append((k, t.split(' || ')[0]))
    # dashboard: the "דורש טיפול" board and the "היום" schedule
    try:
        n_open = BOARD().sync_alerts(S_SELF, plan, hub_ok=hubfail is None, extra_lines=extra_lines)
        out.append('dashboard board: %d open item(s) waiting for the student' % n_open)
    except Exception as e:
        out.append('dashboard board FAILED: %s: %s' % (type(e).__name__, e))
        problems += 1
    err = BOARD().build_schedule(S_SELF, plan)
    if err:
        out.append(err)
    tt_open = mod('timetable') and BOARD().timetable_stale(S_SELF)
    if tt_open:
        out.append('timetable step still open: the class timetable was not fetched today. Do it now (lg.py plan prints the call, '
                   'rules in .lifeguard/runbook/schedule.md)')
    known = load_notified()
    keys = fresh_keys([k for k, _ in cands], known)
    info = dict(cands)
    fresh_extra = fresh_keys(extra, known)
    full_c, diff = cal_todo(plan)
    cal_open = mod('calendar') and bool((full_c and plan['cal_want']) or diff)
    if cal_open:
        out.append('calendar step still open: %s. Do it now (lg.py plan lists the markers, rules in .lifeguard/runbook/calendar.md), then lg.py cal ok%s' % ('daily full check' if full_c else '%d marker(s) changed' % len(diff), ' --full' if full_c else ''))
    print('FINISH  %s' % n0.strftime('%Y-%m-%d %H:%M'))
    for l in out:
        print(l)
    if extra:
        print('your keys that are new (not yet notified): ' + (' ;; '.join(fresh_extra) if fresh_extra else 'none'))
    if keys:
        print('NOTIFICATION CANDIDATES from the folder (new, not yet notified):')
        for k in keys:
            print('  %s  ||  %s' % (k, info[k]))
    else:
        print('no new notification candidates from the folder (deadlines, missing files).')
    if quiet_note is not None and not keys and not fresh_extra and not problems and not cal_open and not tt_open:
        end_run(rid, quiet_note, sent=0, keys=[])
        print('RUN ENDED quietly (logged, lock released). Send no notification; finish with one Hebrew line.')
    else:
        print('run still open. If anything above or from your own steps is worth telling the student, read .lifeguard/runbook/notify.md and write ONE notification as it says. Then: lg.py end --id %s --sent 0|1 --note "<one line>" with every key of this run on stdin.' % rid)


def append_log(entry):
    try:
        lines = []
        if os.path.exists(RUNLOG):
            lines = [l for l in read(RUNLOG).split('\n') if l.strip()]
        lines.append(json.dumps(entry, ensure_ascii=False))
        with open(RUNLOG, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines[-600:]) + '\n')
    except Exception as e:
        print('run log not written: %s' % e)


def log_abandoned(lock, n0):
    """A run that took the run lock and never ended (its session died, or the computer went offline):
    leave a trace of it in the run log when the next run takes the lock over."""
    append_log({'end': n0.strftime('%Y-%m-%dT%H:%M'), 'start': lock.get('start_local', '')[:16], 'id': lock.get('id'),
                'task': lock.get('holder'), 'min': None, 'plan': lock.get('plan'), 'sent': '?',
                'new_keys': max(len(load_notified()) - lock.get('notified_at_start', 0), 0),
                'note': 'הריצה לא הסתיימה: היא נקטעה אחרי ההתחלה, והנעילה עברה לריצה הבאה'})


def end_run(rid, note, sent, keys):
    lock = jload(RUN_LOCK, {})
    added = add_keys(keys) if keys else []
    n0 = now()
    if rid and rid.startswith('L-'):
        return end_lecture_run(rid, note, sent, added, n0)
    mine = (bool(rid) and lock.get('id') == rid) or (is_mine(lock) and bool(lock.get('id')))
    if mine:
        rid = lock.get('id')
    start = parse_local(lock.get('start_local', '')) if mine else None
    entry = {'end': n0.strftime('%Y-%m-%dT%H:%M'), 'id': rid, 'task': lock.get('holder') if mine else 'second run (fast pass only)',
             'min': round((n0 - start).total_seconds() / 60, 1) if start else None,
             'plan': lock.get('plan') if mine else None, 'sent': sent, 'new_keys': len(added), 'note': note}
    if mine:
        entry['start'] = lock.get('start_local', '')[:16]
        total_new = len(load_notified()) - lock.get('notified_at_start', 0)
        entry['new_keys'] = max(total_new, len(added))
    append_log(entry)
    if mine:
        jsave(RUN_LOCK, {'holder': '', 'since': '', 'id': ''})
    return added


def cmd_end(argv):
    rid, note, sent = '', '', 0
    i = 0
    while i < len(argv):
        if argv[i] == '--id' and i + 1 < len(argv):
            rid = argv[i + 1]; i += 2
        elif argv[i] == '--note' and i + 1 < len(argv):
            note = argv[i + 1]; i += 2
        elif argv[i] == '--sent' and i + 1 < len(argv):
            sent = 1 if argv[i + 1] in ('1', 'true', 'yes') else 0; i += 2
        else:
            i += 1
    lines = stdin_lines()
    keys = BOARD().keys_only(lines)
    try:
        BOARD().add_lines(S_SELF, lines)
    except Exception as e:
        print('dashboard board not updated: %s: %s' % (type(e).__name__, e))
    added = end_run(rid, note, sent, keys)
    print('run ended and logged. keys recorded: %d new of %d.' % (len(added), len(keys)))


def cmd_log(argv):
    n = int(argv[0]) if argv and argv[0].isdigit() else 15
    if not os.path.exists(RUNLOG):
        print('no runs logged yet')
        return
    for l in [x for x in read(RUNLOG).split('\n') if x.strip()][-n:]:
        try:
            e = json.loads(l)
            p = e.get('plan') or {}
            work = ' '.join('%s=%s' % (k, v) for k, v in p.items() if v)
            print('%s  %5s min  sent=%s keys=%s  %s  | %s' % (e.get('start') or e.get('end'), e.get('min'), e.get('sent'), e.get('new_keys'), work or 'idle', e.get('note', '')))
        except Exception:
            print(l)


# ---------------------------------------------------------------- commands: state
def cmd_mail(argv):
    if not argv:
        print('usage: lg.py mail since | mail new <tails> | mail done --newest <ISO> <tails>')
        return
    ms = jload(MAIL_STATE, {'last_checked': '', 'processed': [], 'rules': {'skip_senders': []}})
    if argv[0] == 'since':
        lc = parse_utc(ms.get('last_checked', '')) or dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
        print('afterDateTime %s | skip senders: %s' % (utc_iso(lc - dt.timedelta(minutes=15)), ', '.join(ms.get('rules', {}).get('skip_senders', [])) or 'none'))
        return
    proc = ms.get('processed', [])
    args = argv[1:]
    newest = None
    if '--newest' in args:
        i = args.index('--newest')
        newest = args[i + 1] if i + 1 < len(args) else None
        args = args[:i] + args[i + 2:]
    ids = [a.strip() for a in args + stdin_lines() if a.strip()]

    def seen(a, extra=()):
        t = tail(a)
        return any(p.endswith(t) for p in proc) or any(p.endswith(t) or t.endswith(tail(p)) for p in extra)

    if argv[0] == 'new':
        new = [a for a in ids if not seen(a)]
        print('new: ' + (' '.join(new) if new else 'none') + '   (already seen: %d)' % (len(ids) - len(new)))
    elif argv[0] == 'done':
        add = []
        for a in ids:
            if not seen(a, add):
                add.append(a)
        ms['processed'] = (proc + add)[-400:]
        if newest:
            d = parse_utc(newest)
            old = parse_utc(ms.get('last_checked', ''))
            if d and (old is None or d > old):
                ms['last_checked'] = utc_iso(d)
        if os.path.exists(MAIL_STATE):
            backup(MAIL_STATE)
        jsave(MAIL_STATE, ms)
        print('mail state saved: %d new id(s), last_checked %s' % (len(add), ms.get('last_checked')))
    else:
        print('unknown mail command')


def cmd_notify(argv):
    if not argv:
        print('usage: lg.py notify check|add|incal  (keys one per line on stdin)')
        return
    keys = BOARD().keys_only([a for a in argv[1:]] + stdin_lines())
    if argv[0] == 'check':
        f = fresh_keys(keys)
        print('new (not yet notified):')
        for k in f:
            print('  ' + k)
        if not f:
            print('  none')
    elif argv[0] == 'add':
        print('recorded %d new key(s)' % len(add_keys(keys)))
    elif argv[0] == 'incal':
        print('recorded %d key(s) as already on the calendar' % len(add_keys([k if k.endswith(':incal') else k + ':incal' for k in keys])))
    else:
        print('unknown notify command')


def cmd_lock(argv):
    if not argv:
        print(json.dumps(jload(LEC_LOCK, {}), ensure_ascii=False))
        return
    lock = jload(LEC_LOCK, {})
    if argv[0] == 'take':
        # pass the run id (unique per run), so two runs of the same task never share the lock
        task = argv[1] if len(argv) > 1 else 'session'
        if lock.get('holder') and lock.get('holder') != task:
            d = parse_utc(lock.get('since', ''))
            age = (dt.datetime.now(dt.timezone.utc) - d).total_seconds() / 60 if d else 999
            if age < CFG['lecture_lock_minutes']:
                print('HELD by "%s" for %d min: skip the lecture work' % (lock['holder'], age))
                sys.exit(1)
        if lock.get('holder') == task and lock.get('start_local'):
            lock['since'] = utc_iso()   # the gate already took it for this run: keep its start time and plan for the log
            jsave(LEC_LOCK, lock, indent=None)
        else:
            jsave(LEC_LOCK, {'holder': task, 'since': utc_iso()}, indent=None)
        print('TAKEN')
    elif argv[0] == 'release':
        jsave(LEC_LOCK, {'holder': '', 'since': ''}, indent=None)
        print('RELEASED')


def cmd_cal(argv):
    if argv and argv[0] == 'ok':
        plan = build_plan()
        st = jload(CAL_STATE, {})
        st['events'] = {m: [w['end'], w['state']] for m, w in plan['cal_want'].items()}
        if '--full' in argv:
            st['verified_on'] = plan['now'].strftime('%Y-%m-%d')
        jsave(CAL_STATE, st)
        print('calendar state saved (%d markers%s)' % (len(st['events']), ', full check done today' if '--full' in argv else ''))
    else:
        plan = build_plan()
        full, diff = cal_todo(plan)
        print('full check needed today: %s; changed markers: %s' % (full, ', '.join(diff) or 'none'))


def cmd_week(argv):
    d = dt.date.fromisoformat(argv[0]) if argv else now().date()
    for s in sorted(CFG['semesters']):
        print('%s: %s (%s)' % (s, week_name(d, s), d.isoformat()))


def cmd_now(argv):
    n0 = now()
    print(n0.strftime('%Y-%m-%d %H:%M %A') + ' ' + (CFG.get('timezone') or 'local time') + ' | UTC ' + utc_iso())
    cmd_week([])


def cmd_nosummary(argv):
    if len(argv) >= 2 and argv[0] == 'add':
        disk = jload(CONFIG, {})
        lst = disk.get('no_summary', [])
        p = argv[1]
        if os.path.isabs(p):
            p = rel(p)
        if p not in lst:
            lst.append(p)
        disk['no_summary'] = lst
        jsave(CONFIG, disk)
        print('will not ask for a summary of: ' + p)
    else:
        print('\n'.join(CFG.get('no_summary', [])) or 'empty')


def cmd_set_week1(argv):
    if len(argv) == 2:
        dt.date.fromisoformat(argv[1])
        disk = jload(CONFIG, {})
        disk.setdefault('semesters', {}).setdefault(argv[0], {})['week1'] = argv[1]
        jsave(CONFIG, disk)
        print('%s week 1 starts %s' % (argv[0], argv[1]))
    else:
        print('usage: lg.py set-week1 "Semester 2" YYYY-MM-DD')


def _pdf_pages(pdf):
    try:
        import pypdf
        return len(pypdf.PdfReader(pdf).pages)
    except Exception:
        pass
    if shutil.which('pdfinfo'):
        out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'^Pages:\s+(\d+)', out, re.M)
        if m:
            return int(m.group(1))
    return None


def _abs(p):
    return p if os.path.isabs(p) else J(ROOT, p)


def cmd_render(argv):
    """Page images into .lifeguard/scratch.nosync/ (names are reused, so the folder stays small).
    Uses pdftoppm when it is installed, otherwise the pypdfium2 Python package."""
    dpi = 100
    if '--dpi' in argv:
        i = argv.index('--dpi')
        dpi = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if not argv:
        print('usage: lg.py render "<pdf>" [first [last]] [--dpi N]')
        return
    pdf = _abs(argv[0])
    first = int(argv[1]) if len(argv) > 1 else 1
    last = int(argv[2]) if len(argv) > 2 else None
    os.makedirs(SCRATCH, exist_ok=True)
    before = {f: os.stat(f).st_mtime_ns for f in glob.glob(J(SCRATCH, 'p-*.png'))}
    if shutil.which('pdftoppm'):
        cmd = ['pdftoppm', '-r', str(dpi), '-png', '-f', str(first)]
        if last:
            cmd += ['-l', str(last)]
        r = subprocess.run(cmd + [pdf, J(SCRATCH, 'p')], capture_output=True, text=True)
        if r.returncode != 0:
            print('pdftoppm failed: ' + r.stderr.strip())
            sys.exit(1)
    else:
        try:
            import pypdfium2 as pdfium
        except ImportError:
            print('render needs pdftoppm or the Python package pypdfium2: %s -m pip install --user pypdfium2' % py_cmd())
            sys.exit(1)
        doc = pdfium.PdfDocument(pdf)
        n = len(doc)
        last = min(last or n, n)
        width = len(str(n))
        for i in range(first, last + 1):
            img = doc[i - 1].render(scale=dpi / 72).to_pil()
            img.save(J(SCRATCH, 'p-%0*d.png' % (width, i)))
    made = sorted(f for f in glob.glob(J(SCRATCH, 'p-*.png')) if before.get(f) != os.stat(f).st_mtime_ns)
    print('%d page image(s) in .lifeguard/scratch.nosync (names are reused by the next render). Open them to read the pages:' % len(made))
    for f in made:
        print(f)


def cmd_pdftext(argv):
    """The text of PDF pages, with a marker line before every page."""
    if not argv:
        print('usage: lg.py pdftext "<pdf>" [first [last]]')
        return
    pdf = _abs(argv[0])
    first = int(argv[1]) if len(argv) > 1 else 1
    last = int(argv[2]) if len(argv) > 2 else None
    if shutil.which('pdftotext'):
        n = _pdf_pages(pdf) or 0
        last = min(last or n, n) if n else last
        for i in range(first, (last or first) + 1):
            out = subprocess.run(['pdftotext', '-layout', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True, timeout=120).stdout
            print('=== page %d ===' % i)
            print(out.rstrip())
        return
    try:
        import pypdf
    except ImportError:
        print('pdftext needs pdftotext or the Python package pypdf: %s -m pip install --user pypdf' % py_cmd())
        sys.exit(1)
    rd = pypdf.PdfReader(pdf)
    n = len(rd.pages)
    last = min(last or n, n)
    for i in range(first, last + 1):
        try:
            txt = rd.pages[i - 1].extract_text(extraction_mode='layout')
        except Exception:
            txt = rd.pages[i - 1].extract_text() or ''
        print('=== page %d ===' % i)
        print((txt or '').rstrip())


def cmd_pdfinfo(argv):
    if not argv:
        print('usage: lg.py pdfinfo "<pdf>"')
        return
    pdf = _abs(argv[0])
    try:
        import pypdf
        rd = pypdf.PdfReader(pdf)
        meta = rd.metadata or {}
        print('Pages: %d' % len(rd.pages))
        for k in ('/Title', '/Producer', '/Creator', '/CreationDate', '/ModDate'):
            if meta.get(k):
                print('%s: %s' % (k[1:], meta.get(k)))
        return
    except ImportError:
        pass
    if shutil.which('pdfinfo'):
        print(subprocess.run(['pdfinfo', pdf], capture_output=True, text=True, timeout=30).stdout.rstrip())
    else:
        print('pdfinfo needs the Python package pypdf: %s -m pip install --user pypdf' % py_cmd())


# ---------------------------------------------------------------- health check
def strip_code_math(text, keep_math=False):
    """Blank out fenced code, inline code and (unless keep_math) math, keeping line structure."""
    def blank(m):
        return re.sub(r'[^\n]', ' ', m.group(0))
    text = re.sub(r'^(```|~~~).*?^\1[^\n]*$', blank, text, flags=re.S | re.M)
    text = re.sub(r'`[^`\n]*`', blank, text)
    if not keep_math:
        text = re.sub(r'\$\$.*?\$\$', blank, text, flags=re.S)
        text = re.sub(r'(?<![\\$])\$(?!\$)[^$\n]*?(?<!\\)\$', blank, text)
    return text


def math_segments(text):
    t = strip_code_math(text, keep_math=True)
    for m in re.finditer(r'\$\$.*?\$\$', t, re.S):
        yield m.start(), m.group(0)
    t2 = re.sub(r'\$\$.*?\$\$', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), t, flags=re.S)
    for m in re.finditer(r'(?<![\\$])\$(?!\$)[^$\n]*?(?<!\\)\$', t2):
        yield m.start(), m.group(0)


def hnorm(s):
    s = re.sub(r'[#|^:%\[\]*_`‏‎]', '', s)
    return re.sub(r'\s+', ' ', s).strip().casefold()


class Vault:
    def __init__(self):
        self.paths = set()
        self.names = {}
        self.heads = {}
        for base, dirs, fs in os.walk(ROOT):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in fs:
                if f.startswith('.'):
                    continue
                rp = os.path.relpath(J(base, f), ROOT)
                self.paths.add(rp)
                self.names.setdefault(f.casefold(), []).append(rp)
                if f.endswith('.md'):
                    self.names.setdefault(f[:-3].casefold(), []).append(rp)

    def resolve(self, target, from_rel):
        t = target.strip()
        if not t:
            return from_rel
        for cand in (t, t + '.md', os.path.normpath(J(os.path.dirname(from_rel), t)), os.path.normpath(J(os.path.dirname(from_rel), t)) + '.md'):
            if cand in self.paths:
                return cand
        if '/' in t:
            # Obsidian also accepts a partial path that ends a real path
            for p in self.paths:
                if p.endswith('/' + t) or p.endswith('/' + t + '.md'):
                    return p
            return None
        hit = self.names.get(t.casefold())
        return hit[0] if hit else None

    def headings(self, rp):
        if rp not in self.heads:
            try:
                txt = strip_code_math(read(J(ROOT, rp)), keep_math=True)
                self.heads[rp] = {hnorm(m.group(1)) for m in re.finditer(r'^#{1,6}[ \t]+(.+?)[ \t]*$', txt, re.M)}
            except Exception:
                self.heads[rp] = set()
        return self.heads[rp]


_rlm_mod = None
RLM_PREFIX = re.compile(r'^(\s*(?:>\s*)?(?:\[!question\]-\s*)?(?:[-*]\s+|\d+\.\s+)?(?:\[[ x]\]\s+)?)(.*)$')


def rlm_mod():
    global _rlm_mod
    if _rlm_mod is None:
        saved = sys.argv
        try:
            import importlib.util
            src = read(J(SB, 'tools', 'rlm.py'))
            if 'def fix_text' not in src or '__main__' not in src:
                raise RuntimeError('old rlm.py')
            sys.argv = saved[:1]
            spec = importlib.util.spec_from_file_location('sb_rlm', J(SB, 'tools', 'rlm.py'))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _rlm_mod = mod
        except Exception:
            _rlm_mod = False
        finally:
            sys.argv = saved
    return _rlm_mod


def check_file(path, vault):
    """Problems of one note as (kind, detail) pairs."""
    probs = []
    rp = rel(path)
    try:
        text = read(path)
    except Exception as e:
        return [('read', str(e))]
    fm, body = split_note(text)
    if text.startswith('---\n') and fm is None:
        probs.append(('frontmatter', 'opening --- without a closing ---'))
    if fm is not None:
        try:
            import yaml
            try:
                d = yaml.safe_load(fm)
                if d is not None and not isinstance(d, dict):
                    probs.append(('frontmatter', 'not a key: value mapping'))
            except Exception as e:
                probs.append(('frontmatter', 'does not parse: ' + str(e).split('\n')[0][:120]))
        except ImportError:
            pass
        if 'homework' in fm and '/Homework/' in '/' + rp:
            due = fm_scalar(fm, 'due')
            if due and not parse_local(due):
                probs.append(('frontmatter', 'due is not YYYY-MM-DDTHH:MM: ' + due))
            stt = fm_scalar(fm, 'status')
            if stt and stt not in ('לא התחלתי', 'בעבודה', READY, DONE):
                probs.append(('frontmatter', 'unknown status: ' + stt))
    # links and embeds (frontmatter up/related included). A link may hold math in its heading part,
    # so math stays in place and only links that start inside a math segment are skipped.
    clean = strip_code_math(text, keep_math=True)
    spans = [(pos, pos + len(seg)) for pos, seg in math_segments(text)]
    for m in re.finditer(r'!?\[\[([^\[\]\n]+?)\]\]', clean):
        if any(a <= m.start() < b for a, b in spans):
            continue
        inner = m.group(1).replace('\\|', '|')
        target = inner.split('|')[0]
        fpart, _, hpart = target.partition('#')
        dest = vault.resolve(fpart, rp)
        if dest is None:
            probs.append(('link', 'target not found: [[%s]]' % target[:90]))
        elif hpart and not hpart.startswith('^') and dest.endswith('.md'):
            if hnorm(hpart.split('#')[-1]) not in vault.headings(dest):
                probs.append(('anchor', 'heading not found: [[%s]]' % target[:110]))
    in_summ = '/Summaries/' in '/' + rp
    is_reading_note = bool(re.search(r'/Homework/.*Reading \d+\.md$', '/' + rp))
    if in_summ:
        for pos, seg in math_segments(text):
            if HEB.search(seg):
                line = text.count('\n', 0, pos) + 1
                probs.append(('hebrew-in-math', 'line %d: %s' % (line, re.sub(r'\s+', ' ', seg)[:70])))
    if in_summ or is_reading_note:
        mod = rlm_mod()
        if mod:
            fixed = mod.fix_text(text)
            if fixed != text:
                # only lines where a mark is really missing count (rlm.py also tidies redundant marks, which is harmless)
                n = 0
                for a, b in zip(text.split('\n'), fixed.split('\n')):
                    if a != b and RLM_PREFIX.match(b).group(2).startswith(RLM) and not RLM_PREFIX.match(a).group(2).startswith(RLM):
                        n += 1
                if n:
                    probs.append(('rtl', '%d line(s) need a right to left mark: run python3 .lifeguard/tools/rlm.py "<file>"' % n))
    return probs


def doctor_files(since=None):
    out = []
    for p in glob.glob(J(ROOT, '*.md')) + glob.glob(J(ROOT, 'Semester *', '**', '*.md'), recursive=True):
        rp = rel(p)
        if '/_to_delete/' in '/' + rp or '/.' in '/' + rp:
            continue
        if since is not None and os.path.getmtime(p) < since:
            continue
        out.append(p)
    return sorted(out)


def structure_problems():
    probs = []
    for name, key in (('ציונים.md', 'grades'), ('בחנים.md', 'quizzes')):
        p = J(ROOT, name)
        if not os.path.exists(p):
            continue
        try:
            import yaml
            fm, _ = split_note(read(p))
            items = (yaml.safe_load(fm) or {}).get(key) or []
            seen = set()
            for it in items:
                k = (str(it.get('course')), str(it.get('item')))
                if not it.get('course') or not it.get('item'):
                    probs.append((name, 'list', 'item without course or item: %s' % json.dumps(it, ensure_ascii=False, default=str)[:80]))
                if k in seen:
                    probs.append((name, 'list', 'listed twice: %s, %s' % k))
                seen.add(k)
        except ImportError:
            pass
        except Exception as e:
            probs.append((name, 'frontmatter', str(e).split('\n')[0][:120]))
    return probs


def doctor(since=None, new_only=True, files=None):
    vault = Vault()
    found = []
    for p in (files if files is not None else doctor_files(since)):
        for kind, detail in check_file(p, vault):
            found.append((rel(p), kind, detail))
    if files is None:
        found += structure_problems()
    sigs = ['%s|%s|%s' % (a, b, c) for a, b, c in found]
    if new_only:
        base = set(jload(BASELINE, {}).get('known', []))
        sigs = [s for s in sigs if s not in base]
    return sigs


def cmd_doctor(argv):
    if '--baseline' in argv:
        sigs = doctor(None, new_only=False)
        jsave(BASELINE, {'recorded': now().strftime('%Y-%m-%d %H:%M'), 'known': sigs})
        print('baseline recorded: %d known problem(s). Later checks report only new ones.' % len(sigs))
        return
    everything = '--all' in argv
    sigs = doctor(None, new_only=not everything)
    print('health check, whole vault, %s: %d problem(s)' % ('including already known ones' if everything else 'new problems only', len(sigs)))
    for s in sigs:
        print('  ' + s)


def cmd_check(argv):
    files = [a if os.path.isabs(a) else J(ROOT, a) for a in argv]
    missing = [f for f in files if not os.path.exists(f)]
    for f in missing:
        print('  not found: ' + f)
    sigs = doctor(files=[f for f in files if f not in missing], new_only=False)
    print('check: %d problem(s) in %d file(s)' % (len(sigs), len(files) - len(missing)))
    for s in sigs:
        print('  ' + s)


# ---------------------------------------------------------------- local tasks on the Mac: the gate
# A local scheduled task starts with `lg.py gate`. With nothing to do, the gate itself does the mechanical
# end of the run and the task stops after one command. Two scopes:
#   admin    (LifeGuard admin, Sonnet):    mail, filing, homework notes, calendar, timetable, finish, notification
#   lectures (LifeGuard lectures, Opus):   the fast lecture pass, lecture summaries, reading summaries

SECTION_RE = re.compile(r'^\[([^\]]+)\](.*)$')


def plan_sections(text):
    """The printed plan as {section title: [lines]}; info sections keep their one line."""
    secs, cur = {}, None
    for l in text.split('\n'):
        m = SECTION_RE.match(l)
        if m:
            cur = m.group(1).strip()
            secs[cur] = []
            rest = m.group(2).strip()
            if rest and not rest.startswith('read first'):
                secs[cur].append(rest)
            continue
        if cur and l.startswith('  '):
            secs[cur].append(l.strip())
        elif not l.strip():
            cur = None
    return secs


def capture(fn, *args):
    """Run a command function, return (its printed text, exit code). stdin is empty for it."""
    import contextlib
    buf = io.StringIO()
    old_in = sys.stdin
    code = 0
    try:
        sys.stdin = io.StringIO('')
        with contextlib.redirect_stdout(buf):
            try:
                fn(*args)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
    finally:
        sys.stdin = old_in
    return buf.getvalue(), code


TIMETABLE_MATCH = {}   # course folder -> words of its name on the class calendar (setup course --title)


def needfull_due(line):
    """A "full version missing" plan line is work for the admin run only when its reminder was not sent yet and,
    for a lecture from yesterday, 24 hours have passed since the class started (timetable). Unknown: work."""
    m = re.search(r'use key (needfull:.+)$', line)
    if m and not fresh_keys([m.group(1).strip()]):
        return False
    if 'Ask for it only if the lecture started 24 hours ago' not in line:
        return True
    md = re.search(r'lecture date (\d{4}-\d{2}-\d{2})', line)
    course = line.split(': ', 1)[1].split('/', 1)[0] if ': ' in line else ''
    pat = CFG.get('timetable_match', TIMETABLE_MATCH).get(course)
    if not (md and pat):
        return True
    tt = jload(J(SB, 'timetable.json'), {})
    starts = [e.get('start', '') for e in (tt.get('events', []) if isinstance(tt, dict) else [])
              if isinstance(e, dict) and e.get('type') == 'שיעור' and pat in (e.get('title') or '') and (e.get('start') or '').startswith(md.group(1))]
    if not starts:
        return True
    st = parse_local(min(starts))
    return bool(st) and now() >= st + dt.timedelta(hours=24)


def admin_work(secs):
    w = []
    for t in ('answered questions', 'replies on the board', 'homework notes and folders', 'calendar', 'timetable'):
        w += ['%s: %s' % (t, l) for l in secs.get(t, [])]
    w += ['filing: ' + l for l in secs.get('filing', []) if '(looks like a lecture)' not in l]
    w += ['lecture summaries: ' + l for l in secs.get('lecture summaries', []) if l.startswith('full version missing') and needfull_due(l)]
    for t in secs:
        if t.startswith('script errors'):
            w += ['script errors: ' + l for l in secs[t]]
    return w


def lecture_work(secs):
    w = []
    for l in secs.get('fast lecture pass', []):
        if l.startswith('lecture lock:') or '(unclear by name' in l:
            continue
        w.append('fast lecture pass: ' + l)
    w += ['lecture summaries: ' + l for l in secs.get('lecture summaries', []) if not l.startswith('full version missing')]
    w += ['reading summaries: ' + l for l in secs.get('reading summaries', [])]
    return w


def local_mail(after):
    """New university mail from Apple Mail on this Mac: (status, reason, new messages, skipped messages).
    status: ok | unavailable | stale. Anything but ok means: use the Microsoft 365 connector this run."""
    tool = J(SB, 'tools', 'mail_local.py')
    if not os.path.exists(tool):
        return 'unavailable', 'mail_local.py missing', [], []
    try:
        r = subprocess.run([sys.executable, tool, 'new', '--since', after], cwd=ROOT, capture_output=True, text=True, timeout=180)
        res = json.loads(r.stdout or '{}')
    except Exception as e:
        return 'unavailable', '%s: %s' % (type(e).__name__, e), [], []
    status = res.get('status', 'unavailable')
    if status != 'ok':
        return status, res.get('reason', ''), [], []
    ms = jload(MAIL_STATE, {'processed': [], 'rules': {'skip_senders': []}})
    proc = ms.get('processed', [])
    skip = [x.lower() for x in ms.get('rules', {}).get('skip_senders', [])]
    new, skipped = [], []
    for m in res.get('messages', []):
        t = tail(m['key'])
        if any(p.endswith(t) for p in proc):
            continue
        frm = (m.get('from') or '').lower()
        (skipped if any(s in frm for s in skip) else new).append(m)
    return 'ok', '', new, skipped


def mail_mark_done(msgs):
    if not msgs:
        return
    newest = max(m['received'] for m in msgs)
    capture(cmd_mail, ['done', '--newest', newest] + [m['key'] for m in msgs])


def gate_admin(task, scope='admin'):
    n0 = now()
    lock = jload(RUN_LOCK, {})
    if lock_is_active(lock) and not is_mine(lock):
        append_log({'end': n0.strftime('%Y-%m-%dT%H:%M'), 'start': n0.strftime('%Y-%m-%dT%H:%M'), 'id': '', 'task': task,
                    'min': 0, 'plan': None, 'sent': 0, 'new_keys': 0,
                    'note': 'דילוג: ריצה אחרת מחזיקה את נעילת הריצה (%s)' % lock.get('holder', '')})
        print('GATE BUSY: another run holds the run lock ("%s"). Stop now: no notification, final message one Hebrew line.' % lock.get('holder'))
        return
    text, _ = capture(cmd_start, [task])
    m = re.search(r'run id: (\S+)', text)
    rid = m.group(1) if m else ''
    if 'ANOTHER RUN IS ACTIVE' in text or not rid:
        print('GATE BUSY: the run lock could not be taken. Stop now: no notification, final message one Hebrew line.')
        return
    secs = plan_sections(text)
    work = admin_work(secs)
    if scope == 'all':
        work += lecture_work(secs)
    if mod('planning'):
        try:
            run_script('progress.py', ['.'], 900)
            import replan
            work += replan.gate_work()
        except Exception as e:
            work.append('replan check failed: %s: %s' % (type(e).__name__, e))
    for kind in ('lms', 'recordings'):
        if mod('lms_download' if kind == 'lms' else 'recordings'):
            line = browser_due(kind)
            if line:
                work.append(line)
    if mod('submission_pdf'):
        try:
            r = subprocess.run([sys.executable, J(SB, 'tools', 'export_hw.py'), '--pending'], cwd=ROOT, capture_output=True, text=True, timeout=120)
            pend = r.stdout.strip()
        except Exception as e:
            pend = ''
            work.append('submission PDF check failed: %s' % e)
        if pend:
            work.append('submission PDF: ' + pend.replace('\n', ' ;; '))
    mstat, mreason, mnew, mskip = 'off', '', [], []
    if mod('mail'):
        ms = jload(MAIL_STATE, {})
        lc = parse_utc(ms.get('last_checked', '')) or dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=24)
        after = utc_iso(lc - dt.timedelta(minutes=15))
        mstat, mreason, mnew, mskip = local_mail(after)
        if mstat == 'ok' and not mnew:
            mail_mark_done(mskip)
    mail_lines = []
    if mstat == 'off':
        pass
    elif mstat != 'ok':
        work.append('mail: Apple Mail %s (%s), use the Microsoft 365 connector this run' % (mstat, mreason))
        mail_lines = ['Apple Mail is %s: %s.' % (mstat, mreason),
                      'Do RUNBOOK step 4 with the Microsoft 365 connector this run (search afterDateTime %s), exactly as written there.' % after]
    elif mnew:
        work.append('mail: %d new message(s)' % len(mnew))
        mail_lines = ['%d new message(s) from Apple Mail (the search is done; do not search Outlook). Triage them as RUNBOOK step 4 says.' % len(mnew),
                      'Full text of one message: python3 .lifeguard/tools/mail_local.py read <key>',
                      'Afterwards record ALL of these keys, the skipped ones too: lg.py mail done --newest <received of the newest> <keys>']
        for x in mnew:
            mail_lines.append('%s | %s | %s | %s | %s' % (x['key'], x['received'], x.get('from', ''), x.get('subject', ''),
                                                       (x.get('preview') or '')[:300].replace('\n', ' ')))
        for x in mskip:   # skip senders: listed only so their keys get recorded, no content
            mail_lines.append('%s | %s | %s | (skip sender, do not open)' % (x['key'], x['received'], x.get('from', '')))
    if not work:
        ftext, _ = capture(cmd_finish, ['--id', rid, '--quiet-end', 'אין עבודה, הסתיים בבדיקה המקדימה'])
        if 'RUN ENDED quietly' in ftext:
            print('GATE IDLE: nothing to do. The gate did the mechanical finish and ended the run (logged, lock released).')
            print('Stop now: no notification. Final message: one Hebrew line.')
            return
        print('GATE WORK  run id: %s   scope: %s' % (rid, scope))
        print('The folder has nothing to file or write, but finish found something. finish ALREADY RAN, do not run it again:')
        print(ftext.strip())
        print('Go to the last RUNBOOK step: read .lifeguard/runbook/notify.md if anything is worth telling the student, then lg.py end --id %s.' % rid)
        return
    print('GATE WORK  run id: %s   scope: %s' % (rid, scope))
    print('Work for this run:')
    for w in work:
        print('  - ' + w)
    if mail_lines:
        print('')
        print('[mail]')
        for l in mail_lines:
            print('  ' + l)
    print('')
    if scope == 'admin':
        print('Not for this task (the lecture task does them): files marked "(looks like a lecture)", the fast lecture pass, '
              'lecture summaries (except "full version missing" lines) and reading summaries.')
    print('Continue with .lifeguard/RUNBOOK.md from step 2. The full plan:')
    print('')
    print(text.strip())


def gate_lectures(task):
    n0 = now()
    rid = 'L-' + n0.strftime('%m%d-%H%M') + '-' + hashlib.sha1(os.urandom(8)).hexdigest()[:4]
    lock = jload(LEC_LOCK, {})
    if lock.get('holder'):
        d = parse_utc(lock.get('since', ''))
        age = (dt.datetime.now(dt.timezone.utc) - d).total_seconds() / 60 if d else 999
        if age < CFG['lecture_lock_minutes']:
            print('GATE BUSY: the lecture lock is held by "%s" for %d min. Stop now: no notification, final message one Hebrew line.' % (lock['holder'], age))
            return
    plan = build_plan()
    text, _ = capture(print_plan, plan)
    work = lecture_work(plan_sections(text))
    counts = plan_counts(plan)
    if not work:
        append_log({'end': n0.strftime('%Y-%m-%dT%H:%M'), 'start': n0.strftime('%Y-%m-%dT%H:%M'), 'id': rid, 'task': task,
                    'min': 0, 'plan': counts, 'sent': 0, 'new_keys': 0, 'note': 'אין עבודת הרצאות'})
        print('GATE IDLE: no lecture work. Logged. Stop now: no notification, final message one Hebrew line.')
        return
    jsave(LEC_LOCK, {'holder': rid, 'since': utc_iso(), 'start_local': n0.strftime('%Y-%m-%dT%H:%M:%S'),
                     'task': task, 'plan': counts, 'notified_at_start': len(load_notified())}, indent=None)
    print('GATE WORK  run id: %s   scope: lectures (local task). The lecture lock is taken for this run id.' % rid)
    print('Work for this run:')
    for w in work:
        print('  - ' + w)
    print('')
    print('Read .lifeguard/lecture_fast.md, section "The lecture task", and follow it. End with: lg.py end --id %s --sent 0|1 --note "<one Hebrew line>" (keys on stdin).' % rid)
    print('The full plan, for reference (filing other files, mail, homework and calendar belong to the admin task):')
    print('')
    print(text.strip())


def end_lecture_run(rid, note, sent, added, n0):
    lock = jload(LEC_LOCK, {})
    mine = lock.get('holder') == rid
    start = parse_local(lock.get('start_local', '')) if mine and lock.get('start_local') else None
    entry = {'end': n0.strftime('%Y-%m-%dT%H:%M'), 'id': rid, 'task': lock.get('task') or 'LifeGuard lectures',
             'min': round((n0 - start).total_seconds() / 60, 1) if start else None,
             'plan': lock.get('plan') if mine else None, 'sent': sent, 'new_keys': len(added), 'note': note}
    if start:
        entry['start'] = lock.get('start_local', '')[:16]
        entry['new_keys'] = max(len(load_notified()) - lock.get('notified_at_start', 0), len(added))
    append_log(entry)
    if mine:
        jsave(LEC_LOCK, {'holder': '', 'since': ''}, indent=None)
    return added


def cmd_gate(argv):
    """lg.py gate ["<task name>"]: the first command of a scheduled run. One task does all the work.
    (--admin and --lectures split it into two tasks, for a computer that runs the sync very often.)"""
    names = [a for a in argv if not a.startswith('--')]
    if '--lectures' in argv:
        gate_lectures(names[0] if names else 'LifeGuard lectures')
    else:
        gate_admin(names[0] if names else 'LifeGuard sync', scope='admin' if '--admin' in argv else 'all')


def cmd_push(argv):
    """No phone push channel is built in: the scheduled run's final message is the notification
    (Claude, ChatGPT and Gemini all show it, and their phone apps notify about it)."""
    print('lg.py push is not used in this version. Write the notification as the final message of the run '
          '(.lifeguard/runbook/notify.md), and count it as sent (--sent 1).')


def cmd_whoami(argv):
    print('session: %s | cloud device shell: %s | home: %s | backups: %s' % (
        SESSION or '(none)', is_vm_home(), HOME,
        J(HOME, 'sb_backup') if is_vm_home() else J(HOME, '.lifeguard-backups', '<date>')))


# ---------------------------------------------------------------- file helpers (the same on Mac and Windows)
def _same(a, b):
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, 'rb') as fa, open(b, 'rb') as fb:
            while True:
                x, y = fa.read(1 << 20), fb.read(1 << 20)
                if x != y:
                    return False
                if not x:
                    return True
    except Exception:
        return False


BROWSER_STATE = J(SB, 'browser_state.json')


def browser_due(kind):
    """A work line when the browser step of this kind is due by the settings ("browser.lms": manual | daily |
    every_sync; "browser.recordings": manual | weekly | after_lecture), else ''. The step marks itself done
    with: lg.py browser done <kind>."""
    freq = (CFG.get('browser') or {}).get(kind) or 'manual'
    if freq == 'manual':
        return ''
    n0 = now()
    if not 7 <= n0.hour < 23:
        return ''
    st = jload(BROWSER_STATE, {})
    last = parse_local((st.get('done') or {}).get(kind) or '')
    tag = 'course site downloads' if kind == 'lms' else 'lecture recordings (many tokens)'
    why = ''
    if freq == 'daily' and (not last or last.date() < n0.date()):
        why = 'once a day'
    elif freq == 'every_sync' and (not last or n0 - last >= dt.timedelta(hours=3)):
        why = 'every sync, at most every 3 hours'
    elif freq == 'weekly' and (not last or n0 - last >= dt.timedelta(days=7)):
        why = 'once a week'
    elif freq == 'after_lecture':
        # a class of today ended at least 2 hours ago (recordings are published after class) and was not checked yet
        tt = jload(J(SB, 'timetable.json'), {})
        ended = [e for e in tt.get('events', []) if e.get('start', '')[:10] == n0.strftime('%Y-%m-%d')
                 and parse_local(e['start'][:11] + (e.get('end') or '00:00'))
                 and parse_local(e['start'][:11] + (e.get('end') or '00:00')) <= n0 - dt.timedelta(hours=2)]
        if ended and (not last or last < parse_local(ended[-1]['start'][:11] + ended[-1]['end'])):
            why = 'a class ended today'
    if not why:
        return ''
    return 'browser: %s (%s), read .lifeguard/runbook/browser.md first' % (tag, why)


def cmd_browser(argv):
    """lg.py browser start|done lms|recordings | seen lms|recordings [<course>] | add lms|recordings <course> (names on stdin)"""
    sub = argv[0] if argv else ''
    kind = argv[1] if len(argv) > 1 else ''
    if kind not in ('lms', 'recordings') or sub not in ('start', 'done', 'seen', 'add'):
        print(cmd_browser.__doc__)
        sys.exit(2)
    st = jload(BROWSER_STATE, {})
    st = st if isinstance(st, dict) else {}
    t = now().strftime('%Y-%m-%dT%H:%M:%S')
    if sub == 'start':
        st.setdefault('started', {})[kind] = t
        jsave(BROWSER_STATE, st)
        dl = downloads_dir()
        print('browser step %s started %s' % (kind, t[:16]))
        if kind == 'lms':
            print('downloads folder: %s (%s)' % (dl, 'readable' if dl and os.access(dl, os.R_OK) else 'NOT readable from here, see browser.md "Downloads"'))
        for c, names in sorted((st.get('seen', {}).get(kind) or {}).items()):
            print('already brought in, %s: %d item(s) (lg.py browser seen %s "%s")' % (c, len(names), kind, c))
        return
    if sub == 'done':
        st.setdefault('done', {})[kind] = t
        jsave(BROWSER_STATE, st)
        print('browser step %s done' % kind)
        return
    seen = st.setdefault('seen', {}).setdefault(kind, {})
    if sub == 'seen':
        for c in ([argv[2]] if len(argv) > 2 else sorted(seen)):
            for n in seen.get(c, []):
                print('%s | %s' % (c, n))
        return
    if len(argv) < 3:
        print('usage: lg.py browser add lms|recordings "<course>"   (names or recording ids on stdin, one per line)')
        sys.exit(2)
    cur = seen.setdefault(argv[2], [])
    new = [n for n in stdin_lines() if n.strip() and n not in cur]
    cur += new
    seen[argv[2]] = cur[-500:]
    jsave(BROWSER_STATE, st)
    print('%s, %s: %d new item(s) remembered' % (kind, argv[2], len(new)))


def downloads_dir():
    d = (CFG.get('browser') or {}).get('downloads') or J(HOME, 'Downloads')
    return d if os.path.isdir(d) else ''


def cmd_intake(argv):
    """lg.py intake [--since-start] | intake "<file>" ...: move downloaded files into the root Inbox (never overwrite).
    --since-start takes every file in the downloads folder changed after "lg.py browser start lms"."""
    files = [a for a in argv if not a.startswith('--')]
    if '--since-start' in argv:
        dl = downloads_dir()
        since = parse_local(((jload(BROWSER_STATE, {}).get('started') or {}).get('lms') or '')[:16])
        if not dl or not since:
            print('NOTHING TAKEN: %s' % ('the downloads folder is not readable from here (browser.md, "Downloads")' if not dl else 'run lg.py browser start lms first'))
            sys.exit(1)
        cut = since.timestamp() - 60
        files = [J(dl, f) for f in sorted(os.listdir(dl)) if not f.startswith('.') and not f.endswith(('.crdownload', '.part', '.download', '.tmp'))
                 and os.path.isfile(J(dl, f)) and os.path.getmtime(J(dl, f)) >= cut]
    if not files:
        print('no files to take in')
        return
    os.makedirs(INBOX, exist_ok=True)
    for f in files:
        src = f if os.path.isabs(f) else _abs(f)
        if not os.path.isfile(src):
            print('MISSING: ' + f)
            continue
        dst = J(INBOX, os.path.basename(src))
        if os.path.exists(dst):
            print('EXISTS %s: Inbox/%s (left in place: %s)' % ('identical' if _same(src, dst) else 'different', os.path.basename(src), src))
            continue
        shutil.move(src, dst)
        print('INBOX: ' + os.path.basename(src))


def cmd_move(argv):
    """lg.py move "<file>" "<destination folder or new path>": never overwrites, creates missing folders.
    If the destination exists it moves nothing and says whether the two files are identical."""
    if len(argv) != 2:
        print('usage: lg.py move "<file>" "<folder/ or new path>"')
        sys.exit(2)
    src, dst = _abs(argv[0]), _abs(argv[1])
    if not os.path.exists(src):
        print('MISSING: ' + rel(src))
        sys.exit(1)
    if argv[1].endswith(('/', '\\')) or os.path.isdir(dst):
        dst = J(dst, os.path.basename(src))
    if os.path.exists(dst):
        print('EXISTS %s: %s' % ('identical' if _same(src, dst) else 'different', rel(dst)))
        sys.exit(3)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)
    print('MOVED: %s -> %s' % (rel(src), rel(dst)))


def cmd_backup(argv):
    """lg.py backup "<file>" ...: copy files to ~/.lifeguard-backups/<date>/ before editing them."""
    for f in argv:
        backup(_abs(f))
    d = J(HOME, '.lifeguard-backups', now().strftime('%Y-%m-%d'))
    print('backed up %d file(s) to %s' % (len(argv), d))


def cmd_unzip(argv):
    """lg.py unzip "<zip>" "<folder>": extract without overwriting existing files."""
    import zipfile
    if len(argv) != 2:
        print('usage: lg.py unzip "<zip>" "<folder>"')
        sys.exit(2)
    z, d = _abs(argv[0]), _abs(argv[1])
    os.makedirs(d, exist_ok=True)
    n = skipped = 0
    with zipfile.ZipFile(z) as zf:
        for m in zf.infolist():
            name = m.filename
            if name.startswith(('/', '\\')) or '..' in name.replace('\\', '/').split('/') or '__MACOSX' in name:
                continue
            out = J(d, name)
            if m.is_dir():
                os.makedirs(out, exist_ok=True)
                continue
            if os.path.exists(out):
                skipped += 1
                continue
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with zf.open(m) as s, open(out, 'wb') as o:
                shutil.copyfileobj(s, o)
            n += 1
    print('extracted %d file(s) into %s%s' % (n, rel(d), ', %d existing file(s) left as they were' % skipped if skipped else ''))


# ---------------------------------------------------------------- setup, environment, update
def _version():
    try:
        return read(VERSION_FILE).strip()
    except Exception:
        return 'dev'


def cmd_version(argv):
    print('LifeGuard ' + _version())


def _graph_group(course_path):
    """One color group per course in the Obsidian graph (the only .obsidian file lg.py ever writes)."""
    p = J(ROOT, '.obsidian', 'graph.json')
    g = jload(p, None)
    if not isinstance(g, dict):
        return
    groups = g.setdefault('colorGroups', [])
    q = 'path:"%s"' % course_path.replace(os.sep, '/')
    if any(x.get('query') == q for x in groups):
        return
    palette = [14701138, 4886754, 10181046, 2600544, 15105570, 3066993, 9807270, 16750592]
    groups.append({'query': q, 'color': {'a': 1, 'rgb': palette[len(groups) % len(palette)]}})
    jsave(p, g, indent=2)


PROGRESS_MD = """---
course: {course}
tags:
  - progress
up: "[[{sem}/{course}/Summaries/סיכום הקורס|{short}, סיכום הקורס]]"
---

# {short}: התקדמות

## מדיניות הקורס
‏מדיניות AI, כללי הגשה ומועדים קבועים של הקורס (למשל באיזה יום ושעה מגישים). LifeGuard קורא את זה לפני כל עזרה ולפני שהוא קובע מועד הגשה.

## נקודות חולשה
‏נושאים שחוזרים על עצמם בטעויות. LifeGuard מעדכן אחרי כל בוחן ותרגול.

## בחנים ותרגולים
| תאריך | מה | ציון | הערות |
|---|---|---|---|

## Assignments
```dataview
TABLE WITHOUT ID file.link AS "מטלה", due AS "הגשה", status AS "סטטוס", progress AS "התקדמות"
FROM "{sem}/{course}/Homework"
WHERE contains(tags, "homework")
SORT due ASC
```
"""

COURSE_SUM_MD = """---
course: {course}
tags:
  - summary
  - course-summary
  - {tag}
up: "[[{sem}/{course}/{course}|{short}]]"
---
**{short}, סיכום מצטבר**

‏הקובץ נבנה אוטומטית מסיכומי ההרצאות. עריכות נעשות בקבצי ההרצאות עצמם.

## תוכן עניינים

---

![[דף נוסחאות ומשפטים]]
"""

FORMULA_MD = """---
course: {course}
tags:
  - summary
  - formula-sheet
  - {tag}
up: "[[{sem}/{course}/Summaries/סיכום הקורס|{short}, סיכום הקורס]]"
---
**{short}, דף נוסחאות ומשפטים**

> [!info] איך לקרוא את הדף
> ‏כל פריט: שם, הניסוח כמו בהרצאה, והנוסחה. החץ ↗ פותח את המקום בסיכום ההרצאה.
"""

FLASH_MD = """---
course: {course}
tags:
  - flashcards
---

# {short}: כרטיסיות

‏כרטיס בכל שורה: שאלה::תשובה
"""


def _opts(argv, names):
    """--name value pairs out of argv: (positional args, {name: value})."""
    pos, out, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a.startswith('--') and a[2:] in names and i + 1 < len(argv):
            out[a[2:]] = argv[i + 1]
            i += 2
        else:
            pos.append(a)
            i += 1
    return pos, out


def _week_start(d):
    """The first day of the week that holds d (Sunday or Monday, config week_starts)."""
    mon = CFG.get('week_starts', 'sunday') == 'monday'
    back = d.weekday() if mon else (d.weekday() + 1) % 7
    return d - dt.timedelta(days=back)


BAD_NAME = re.compile(r'[\\/:*?"<>|#^\[\]]')


def make_course(sem, folder, entry):
    """Create the folders and starter files of a registered course (nothing that exists is touched).
    Returns the files created."""
    cpath = J(ROOT, sem, folder)
    for d in STD_DIRS:
        os.makedirs(J(cpath, d), exist_ok=True)
    os.makedirs(J(cpath, 'Summaries', 'assets'), exist_ok=True)
    fmt = {'course': folder, 'sem': sem, 'short': entry.get('short') or folder, 'tag': entry.get('tag') or 'course'}
    made = []
    for name, tpl in ((J('Notes', 'Progress.md'), PROGRESS_MD), (J('Notes', 'Flashcards.md'), FLASH_MD),
                      (J('Summaries', 'סיכום הקורס.md'), COURSE_SUM_MD), (J('Summaries', 'דף נוסחאות ומשפטים.md'), FORMULA_MD)):
        f = J(cpath, name)
        if not os.path.exists(f):
            with open(f, 'w', encoding='utf-8') as fh:
                fh.write(tpl.format(**fmt))
            made.append(f)
    if made:
        run_script(J('tools', 'rlm.py'), made, 60)
    _graph_group(os.path.relpath(cpath, ROOT))
    return made


def _course_tag(entry, folder):
    return entry.get('tag') or re.sub(r'[^a-z0-9]+', '-', (entry.get('label') or folder).casefold()).strip('-') or 'course'


def apply_settings(quiet=True):
    """Bring the folder in line with config.json (the settings page writes it): a folder for every semester,
    folders and starter files for every registered course, a tag and a timetable name for each.
    Safe to run any time; never moves, renames or removes anything."""
    disk = jload(CONFIG, None)
    if not isinstance(disk, dict):
        return []
    changed, out = False, []
    for sem in (disk.get('semesters') or {}):
        if re.match(r'^Semester \d+$', sem) and not os.path.isdir(J(ROOT, sem)):
            os.makedirs(J(ROOT, sem), exist_ok=True)
            out.append('semester folder created: ' + sem)
    for folder, e in list((disk.get('courses') or {}).items()):
        if not isinstance(e, dict):
            continue
        if not e.get('tag'):
            e['tag'] = _course_tag(e, folder)
            changed = True
        if e.get('title') and (disk.get('timetable_match') or {}).get(folder) != e['title']:
            disk.setdefault('timetable_match', {})[folder] = e['title']
            changed = True
        sem = e.get('semester')
        if not sem:
            found = [s for s, c, _ in courses() if c == folder]
            if found:
                e['semester'] = found[0]
                changed = True
            continue
        if BAD_NAME.search(folder) or not re.match(r'^Semester \d+$', sem):
            out.append('course skipped, bad name: %s/%s' % (sem, folder))
            continue
        if not os.path.isdir(J(ROOT, sem, folder)) or not os.path.exists(J(ROOT, sem, folder, 'Notes', 'Progress.md')):
            make_course(sem, folder, e)
            out.append('course folder created: %s/%s' % (sem, folder))
    if changed:
        jsave(CONFIG, disk)
    if out:
        CFG.clear()
        CFG.update(load_cfg())
        if not quiet:
            print('\n'.join(out))
    return out


def _get(d, key):
    for k in key.split('.'):
        d = (d or {}).get(k) if isinstance(d, dict) else None
    return d


EFFORT_LOG = J(SB, 'effort_log.json')


def effort_records():
    d = jload(EFFORT_LOG, {})
    return [r for r in (d.get('records') or []) if isinstance(r, dict)] if isinstance(d, dict) else []


def effort_factors():
    """{course: (factor, n)}: the median of actual / estimated hours over the last 5 finished assignments,
    kept between 0.5 and 2. New estimates are multiplied by it (runbook/homework.md, "Effort estimate")."""
    by = {}
    for r in effort_records():
        try:
            est, act = float(r.get('est') or 0), float(r.get('actual') or 0)
        except (TypeError, ValueError):
            continue
        if est > 0 and act > 0:
            by.setdefault(r.get('course'), []).append(act / est)
    out = {}
    for c, xs in by.items():
        xs = sorted(xs[-5:])
        n = len(xs)
        med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
        out[c] = (round(min(2.0, max(0.5, med)), 2), n)
    return out


def _find_note(arg):
    p = arg if os.path.isabs(arg) else J(ROOT, arg)
    if os.path.isfile(p):
        return p
    stem = os.path.splitext(os.path.basename(arg))[0]
    hits = [x for x in glob.glob(J(ROOT, 'Semester *', '*', 'Homework', '**', stem + '.md'), recursive=True)]
    return hits[0] if len(hits) == 1 else None


def cmd_effort(argv):
    sub = argv[0] if argv else 'show'
    if sub == 'record' and len(argv) >= 3:
        p = _find_note(argv[1])
        if not p:
            print('note not found (or more than one with that name): %s' % argv[1])
            sys.exit(1)
        try:
            actual = float(argv[2].replace(',', '.'))
        except ValueError:
            print('hours as a number, for example 4.5')
            sys.exit(1)
        if not 0 < actual < 200:
            print('hours between 0 and 200')
            sys.exit(1)
        fm, _ = split_note(read(p))
        try:
            est = float(fm_scalar(fm, 'effort_hours') or 0)
        except ValueError:
            est = 0
        course = os.path.relpath(p, ROOT).split(os.sep)[1]
        d = jload(EFFORT_LOG, {})
        d = d if isinstance(d, dict) else {}
        recs = [r for r in (d.get('records') or []) if isinstance(r, dict) and r.get('note') != rel(p)]
        recs.append({'note': rel(p), 'stem': os.path.basename(p)[:-3], 'course': course, 'est': est, 'actual': actual,
                     'date': now().strftime('%Y-%m-%d')})
        d['records'] = recs[-200:]
        jsave(EFFORT_LOG, d)
        f = effort_factors().get(course)
        print('recorded: %s took %s h (estimate %s h). %s: personal factor %s from %d assignment(s)' % (
            os.path.basename(p)[:-3], actual, est or '?', course, f[0] if f else '-', f[1] if f else 0))
        return
    if sub == 'factor' and len(argv) >= 2:
        f = effort_factors().get(argv[1])
        print(f[0] if f else 1.0)
        return
    fs = effort_factors()
    if not fs:
        print('no real hours recorded yet: every factor is 1.0. The sync asks the student now and then after a submission.')
    for c, (f, n) in sorted(fs.items()):
        print('%s: factor %s from %d assignment(s): multiply new estimates by it' % (c, f, n))


def effort_ask_line(plan, n0):
    """Now and then, after a submission, ask the student how long it really took (one question at a time,
    at most one every 3 days and one per course a week). Returns a board line or None."""
    st = load_state()
    last = st.get('effortask_on')
    if last and (n0.date() - dt.date.fromisoformat(last)).days < 3:
        return None
    done = {r.get('note') for r in effort_records()}
    asked = set(st.get('effortask_asked') or [])
    per_course = st.get('effortask_course') or {}
    best = None
    for c in plan['courses']:
        lc = per_course.get(c['course'])
        if lc and (n0.date() - dt.date.fromisoformat(lc)).days < 7:
            continue
        for n in c['notes']:
            r = rel(n['path'])
            if n['status'] not in (DONE, READY) or r in done or r in asked:
                continue
            try:
                est = float(n.get('effort_hours') or 0)
            except ValueError:
                est = 0
            when = parse_local(n.get('submitted') or '') or parse_local(n.get('due') or '')
            if not est or not when or not dt.timedelta(0) <= n0 - when <= dt.timedelta(days=14):
                continue
            if best is None or when > best[0]:
                best = (when, c['course'], n, est)
    if not best:
        return None
    _, course, n, est = best
    st['effortask_on'] = n0.strftime('%Y-%m-%d')
    st['effortask_asked'] = (list(asked) + [rel(n['path'])])[-100:]
    per_course[course] = n0.strftime('%Y-%m-%d')
    st['effortask_course'] = per_course
    save_state(st)
    name = 'תרגיל %s' % n['hw'] if n.get('hw') else n['stem']
    est_t = ('%g' % est)
    return 'effortask:%s:%s || %s, %s: כמה שעות זה לקח לך בערך? ההערכה הייתה %s ש׳. התשובה מכיילת את ההערכות הבאות || %s' % (
        course, n['stem'], short(course), name, est_t, rel(n['path']))


def _set(d, key, val):
    ks = key.split('.')
    for k in ks[:-1]:
        d = d.setdefault(k, {})
    d[ks[-1]] = val


def settings_problems(c):
    """Values in config.json that are not allowed (the settings page or a hand edit can write anything)."""
    bad = []
    for k, ok in CHOICES.items():
        v = _get(c, k)
        if v is not None and v not in ok:
            bad.append('%s = %r (allowed: %s)' % (k, v, ', '.join(x or '""' for x in ok)))
    for k, (lo, hi) in INT_KEYS.items():
        v = _get(c, k)
        if not isinstance(v, int) or not lo <= v <= hi:
            bad.append('%s = %r (a whole number %d to %d)' % (k, v, lo, hi))
    for folder, e in (c.get('courses') or {}).items():
        if not isinstance(e, dict):
            bad.append('course %s is not an object' % folder)
            continue
        if e.get('kind', 'math') not in COURSE_KINDS:
            bad.append('course %s: kind %r' % (folder, e.get('kind')))
        if e.get('help', 'default') not in COURSE_HELP:
            bad.append('course %s: help %r' % (folder, e.get('help')))
        if not e.get('short') or not e.get('label'):
            bad.append('course %s: short name and label are needed' % folder)
        if BAD_NAME.search(folder):
            bad.append('course folder name %r has a character that is not allowed' % folder)
    return bad


HELP_TEXT = {'never': 'never helps with graded homework, even when asked',
             'on_request': 'helps with graded homework only when explicitly asked, after confirming, the minimum asked for',
             'hints': 'gives hints for graded homework when asked, never solutions'}


def cmd_setup(argv):
    disk = jload(CONFIG, {})
    sub = argv[0] if argv else 'show'
    rest = argv[1:]
    if sub == 'show':
        apply_settings(quiet=False)
        c = load_cfg()
        s = c['student']
        print('LifeGuard %s | folder %s' % (_version(), ROOT))
        print('student: %s (call them: %s) | %s %s' % (s.get('name') or '(no name)', s.get('call_me') or s.get('name') or '-', s.get('institution') or '', s.get('degree') or ''))
        print('language: %s | time zone: %s | week starts: %s' % (c.get('language'), c.get('timezone') or '(computer time)', c.get('week_starts')))
        print('tone: %s | analogies from their world: %s | background: %s' % (c['style'].get('tone'), 'yes' if c['style'].get('analogies') else 'no', s.get('background') or '-'))
        print('homework help (default): %s: %s' % (c.get('homework_help'), HELP_TEXT.get(c.get('homework_help'), '?')))
        sm = c['summaries']
        print('summaries: depth %s, diagrams %s, GIF %s, %s check questions' % (sm.get('depth'), 'on' if sm.get('diagrams') else 'off', 'on' if sm.get('gif') else 'off', sm.get('questions')))
        print('notify about: ' + (', '.join(k for k, v in c['notify'].items() if v) or 'nothing') + ' | not: ' + (', '.join(k for k, v in c['notify'].items() if not v) or '-'))
        print('sync: %s runs a day in %s' % (c['sync'].get('runs_per_day'), c['sync'].get('app') or '(app not set)'))
        print('onboarding: form %s, AI interview %s' % ('done' if c['onboarding'].get('form') else 'not done', 'done' if c['onboarding'].get('ai') else 'not done'))
        for sem, v in sorted(c['semesters'].items()):
            print('semester: %s, week 1 starts %s' % (sem, v.get('week1') or '(not set)'))
        for k, v in sorted(c['courses'].items()):
            h = v.get('help', 'default')
            print('course: %s/%s | short %s | label %s | kind %s | tag %s | homework help %s%s' % (
                v.get('semester', '?'), k, v.get('short'), v.get('label'), v.get('kind', 'math'), v.get('tag', ''),
                h if h != 'default' else 'default (%s)' % c.get('homework_help'), ' | lms %s' % v['lms_id'] if v.get('lms_id') else ''))
        print('usage level: %s (light, standard, full: how much the AI does on its own, and how many tokens that costs)' % c.get('usage'))
        print('summaries automatic: %s' % ('yes, every new lecture' if sm.get('auto', True) else 'no, only when the student asks in chat'))
        print('modules on: ' + (', '.join(m for m in MODULES if c['modules'].get(m)) or 'none') + '  (available: %s)' % ', '.join(USER_MODULES))
        pl = c['planning']
        print('planning: %s to %s%s%s, at most %s h a day, deep %s min, light %s min, prefers %s, replan %s%s' % (
            pl.get('day_start'), pl.get('day_end'),
            ', later start %s on %s' % (pl.get('late_start'), ','.join(pl.get('late_days'))) if pl.get('late_days') else '',
            ', no study on %s' % ','.join(pl.get('days_off')) if pl.get('days_off') else '', pl.get('max_hours'),
            pl.get('deep_min'), pl.get('light_min'), pl.get('prefer'), pl.get('replan'),
            ', busy calendar words: ' + pl['busy_words'] if pl.get('busy_words') else ''))
        print('weekly timetable: %d class(es) a week%s' % (len(c.get('timetable_weekly') or []), ' (lg.py setup timetable show)' if c.get('timetable_weekly') else ' (none yet; recommended)'))
        print('browser modules: course site downloads %s, lecture recordings %s' % (c['browser'].get('lms'), c['browser'].get('recordings')))
        for sem, course, _ in courses():
            if course not in c['courses']:
                print('NOT REGISTERED: %s/%s (lg.py setup course, or add it on the settings page)' % (sem, course))
        for b in settings_problems(c):
            print('SETTING PROBLEM: ' + b)
        return
    if sub == 'set' and len(rest) >= 2:
        key, val = rest[0], ' '.join(rest[1:])
        if key in CHOICES:
            if val not in CHOICES[key]:
                print('%s: one of %s' % (key, ', '.join(CHOICES[key])))
                sys.exit(1)
        elif key in BOOL_KEYS:
            if val not in ('on', 'off', 'true', 'false', 'yes', 'no'):
                print('%s: on or off' % key)
                sys.exit(1)
            val = val in ('on', 'true', 'yes')
        elif key in INT_KEYS:
            lo, hi = INT_KEYS[key]
            if not val.isdigit() or not lo <= int(val) <= hi:
                print('%s: a whole number %d to %d' % (key, lo, hi))
                sys.exit(1)
            val = int(val)
        elif key in TIME_KEYS:
            if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', val):
                print('%s: a time as HH:MM, for example 08:00' % key)
                sys.exit(1)
        elif key in DAYLIST_KEYS:
            val = [d.strip().lower()[:3] for d in re.split(r'[,\s]+', val) if d.strip() and d.strip().lower() != 'none']
            if any(d not in DAYS for d in val):
                print('%s: day names separated by commas (%s), or none' % (key, ', '.join(DAYS)))
                sys.exit(1)
        elif key not in TEXT_KEYS:
            print('unknown setting %r. Settings: %s' % (key, ', '.join(list(CHOICES) + list(BOOL_KEYS) + list(INT_KEYS) + list(TEXT_KEYS) + list(TIME_KEYS) + list(DAYLIST_KEYS))))
            sys.exit(1)
        _set(disk, key, val)
        jsave(CONFIG, disk)
        print('%s = %r' % (key, val))
        return
    if sub == 'timezone' and rest:
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(rest[0])
        except Exception as e:
            print('unknown time zone %r (%s). Use an IANA name such as Asia/Jerusalem. On Windows: %s -m pip install --user tzdata' % (rest[0], e, py_cmd()))
            sys.exit(1)
        disk['timezone'] = rest[0]
        jsave(CONFIG, disk)
        print('timezone set: ' + rest[0])
        return
    if sub == 'name' and rest:
        disk.setdefault('student', {})['name'] = ' '.join(rest).strip()
        jsave(CONFIG, disk)
        print('student name set')
        return
    if sub == 'semester' and len(rest) >= 2:
        sem = rest[0]
        if not re.match(r'^Semester \d+$', sem):
            print('the semester folder must be named "Semester N", for example "Semester 1"')
            sys.exit(1)
        d = dt.date.fromisoformat(rest[1])
        w1 = _week_start(d)
        os.makedirs(J(ROOT, sem), exist_ok=True)
        disk.setdefault('semesters', {}).setdefault(sem, {})['week1'] = w1.isoformat()
        jsave(CONFIG, disk)
        print('%s: week 1 starts %s (the week of %s)' % (sem, w1.isoformat(), d.isoformat()))
        return
    if sub == 'course' and len(rest) >= 2:
        pos, o = _opts(rest, ('short', 'label', 'title', 'kind', 'tag', 'lms-id', 'help'))
        sem, folder = pos[0], pos[1]
        if not re.match(r'^Semester \d+$', sem):
            print('the semester must be "Semester N"; create it first with: lg.py setup semester "Semester N" YYYY-MM-DD')
            sys.exit(1)
        if BAD_NAME.search(folder):
            print('a course folder name cannot contain \\ / : * ? " < > | # ^ [ ]')
            sys.exit(1)
        entry = disk.setdefault('courses', {}).setdefault(folder, {})
        short, label = o.get('short') or entry.get('short'), o.get('label') or entry.get('label')
        if not short or not label:
            print('give --short "<short Hebrew name>" and --label "<short English label for file names>"')
            sys.exit(1)
        kind = o.get('kind') or entry.get('kind') or 'math'
        hlp = o.get('help') or entry.get('help') or 'default'
        if kind not in COURSE_KINDS or hlp not in COURSE_HELP:
            print('--kind is %s; --help is %s' % (', '.join(COURSE_KINDS), ', '.join(COURSE_HELP)))
            sys.exit(1)
        entry.update({'semester': sem, 'short': short, 'label': label, 'kind': kind, 'help': hlp})
        entry['tag'] = o.get('tag') or entry.get('tag') or _course_tag(entry, folder)
        if o.get('title'):
            entry['title'] = o['title']
            disk.setdefault('timetable_match', {})[folder] = o['title']
        if o.get('lms-id'):
            entry['lms_id'] = o['lms-id']
        jsave(CONFIG, disk)
        CFG.clear()
        CFG.update(load_cfg())
        make_course(sem, folder, entry)
        rc, so, se = run_script('build_hubs.py', [], 300)
        if rc != 0:
            print('course hub not built yet (%s); the next sync builds it' % (se.strip().split('\n')[-1] if se.strip() else rc))
        print('course ready: %s/%s (short "%s", label "%s", kind %s, tag %s, homework help %s)' % (sem, folder, short, label, kind, entry['tag'], hlp))
        return
    if sub == 'lms':
        _, o = _opts(rest, ('course-url', 'grades-url', 'overview-url', 'name'))
        lms = disk.setdefault('lms', {})
        for k, key in (('course-url', 'course_url'), ('grades-url', 'grades_url'), ('overview-url', 'grades_overview_url'), ('name', 'name')):
            if k in o:
                lms[key] = o[k]
        jsave(CONFIG, disk)
        print('lms links saved')
        return
    if sub == 'usage' and len(rest) == 1 and rest[0] in USAGE:
        disk['usage'] = rest[0]
        for k, v in USAGE[rest[0]].items():
            _set(disk, k, v)
        jsave(CONFIG, disk)
        print('usage level %s: %s' % (rest[0], ', '.join('%s=%s' % (k, v) for k, v in USAGE[rest[0]].items())))
        return
    if sub == 'timetable' and rest and rest[0] in ('show', 'set', 'clear'):
        if rest[0] == 'clear':
            disk['timetable_weekly'] = []
            jsave(CONFIG, disk)
            print('weekly timetable cleared')
            return
        if rest[0] == 'set':
            rows, bad = [], []
            for ln in stdin_lines():
                f = [x.strip() for x in ln.split('|')]
                if len(f) < 4:
                    bad.append(ln)
                    continue
                f += [''] * (6 - len(f))
                day, start, end, course, typ, room = f[:6]
                day = day.lower()[:3]
                if day not in DAYS or not re.match(r'^\d{1,2}:\d\d$', start) or not re.match(r'^\d{1,2}:\d\d$', end):
                    bad.append(ln)
                    continue
                if course not in (disk.get('courses') or {}):
                    bad.append(ln + '   (unknown course folder)')
                    continue
                rows.append({'day': day, 'start': start.zfill(5), 'end': end.zfill(5), 'course': course,
                             'type': typ if typ in ('הרצאה', 'תרגול', 'מעבדה') else 'הרצאה', 'room': room})
            if bad:
                print('NOT SAVED, fix these lines ("day|HH:MM|HH:MM|course folder|הרצאה or תרגול|room"):')
                print('\n'.join('  ' + b for b in bad))
                sys.exit(1)
            disk['timetable_weekly'] = sorted(rows, key=lambda r: (DAYS.index(r['day']), r['start']))
            jsave(CONFIG, disk)
            print('weekly timetable saved: %d class(es) a week' % len(rows))
            return
        for r in (disk.get('timetable_weekly') or []):
            print('%s %s-%s %s (%s) %s' % (r.get('day'), r.get('start'), r.get('end'), r.get('course'), r.get('type'), r.get('room') or ''))
        return
    if sub == 'module' and len(rest) == 2 and rest[0] in USER_MODULES and rest[1] in ('on', 'off'):
        disk.setdefault('modules', {})[rest[0]] = rest[1] == 'on'
        jsave(CONFIG, disk)
        print('module %s: %s' % (rest[0], rest[1]))
        return
    print(__doc__)
    sys.exit(2)


def cmd_env(argv):
    """Is this computer and folder ready? Plain lines: OK, WARN (works, but less well) or FIX (must be fixed)."""
    res = []
    ok = lambda m: res.append('OK    ' + m)
    warn = lambda m: res.append('WARN  ' + m)
    fix = lambda m: res.append('FIX   ' + m)
    v = sys.version_info
    (ok if v >= (3, 9) else fix)('Python %d.%d.%d%s' % (v[0], v[1], v[2], '' if v >= (3, 9) else ' (needs 3.9 or newer)'))
    pipcmd = '%s -m pip install --user ' % py_cmd()
    for mod_name, pkg, need in (('yaml', 'pyyaml', 'note health check'), ('pypdf', 'pypdf', 'reading PDF text'),
                                ('pypdfium2', 'pypdfium2', 'page images'), ('PIL', 'pillow', 'images and GIFs')):
        try:
            __import__(mod_name)
            ok('Python package %s' % pkg)
        except ImportError:
            (fix if mod_name in ('yaml', 'pypdf') else warn)('Python package %s missing (%s): %s%s' % (pkg, need, pipcmd, pkg))
    try:
        from zoneinfo import ZoneInfo
        ZoneInfo(CFG.get('timezone') or 'UTC')
        ok('time zone: %s' % (CFG.get('timezone') or 'computer time (set one with: lg.py setup timezone Asia/Jerusalem)'))
    except Exception:
        fix('time zone data missing: %stzdata' % pipcmd)
    for tool in ('pdftotext', 'pdftoppm'):
        if not shutil.which(tool):
            warn('%s not installed (optional, the Python packages cover it)' % tool)
    for f, what in (('Homework Dashboard.md', 'dashboard'), (J('.obsidian', 'plugins', 'dataview', 'main.js'), 'Obsidian plugin Dataview'),
                    (J('.obsidian', 'plugins', 'homepage', 'main.js'), 'Obsidian plugin Homepage'),
                    ('AGENTS.md', 'AI instructions'), (J('.lifeguard', 'RUNBOOK.md'), 'sync rules')):
        (ok if os.path.exists(J(ROOT, f)) else fix)('%s: %s' % (what, f))
    apply_settings()
    if not os.path.exists(CONFIG):
        fix('settings file missing: .lifeguard/config.json')
    ob = CFG.get('onboarding') or {}
    (ok if ob.get('form') else warn)('settings page: %s' % ('done' if ob.get('form') else 'not filled in yet (open "הגדרות" in Obsidian)'))
    (ok if ob.get('ai') else warn)('onboarding interview: %s' % ('done' if ob.get('ai') else 'not done yet'))
    for b in settings_problems(CFG):
        fix('setting: ' + b)
    sems = CFG.get('semesters', {})
    if not sems:
        warn('no semester yet: lg.py setup semester "Semester 1" YYYY-MM-DD')
    for s, val in sems.items():
        (ok if val.get('week1') else warn)('%s week 1: %s' % (s, val.get('week1') or 'not set'))
    reg = CFG.get('courses', {})
    found = courses()
    (ok if reg else warn)('%d course(s) registered, %d course folder(s) found' % (len(reg), len(found)))
    for sem, course, _ in found:
        if course not in reg:
            warn('course folder not registered: %s/%s' % (sem, course))
    try:
        t0 = os.path.join(SCRATCH, '.write-test')
        os.makedirs(SCRATCH, exist_ok=True)
        with open(t0, 'w') as fh:
            fh.write('ok')
        ok('the folder is writable')
    except Exception as e:
        fix('cannot write in .lifeguard: %s' % e)
    print('LifeGuard %s, %s' % (_version(), ROOT))
    print('\n'.join(res))
    print('READY' if not any(r.startswith('FIX') for r in res) else 'NOT READY: fix the FIX lines first')


RELEASE_URL = 'https://raw.githubusercontent.com/GiladTafla/lifeguard/main/release.txt'
ZIP_URL = 'https://github.com/GiladTafla/lifeguard/archive/%s.zip'


def _fetch(url, dest=None, timeout=120):
    """GET a URL into bytes (or a file). Python first; if its certificates fail (a common python.org install
    on macOS without "Install Certificates"), the system curl."""
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            data = r.read()
    except Exception:
        if not shutil.which('curl'):
            raise
        r = subprocess.run(['curl', '-fsSL', url], capture_output=True, timeout=timeout)
        if r.returncode != 0:
            raise RuntimeError('curl exit %d' % r.returncode)
        data = r.stdout
    if dest:
        with open(dest, 'wb') as fh:
            fh.write(data)
    return data


def _manifest():
    """(version, zip url) of the newest release, from release.txt on GitHub."""
    txt = _fetch(RELEASE_URL, timeout=60).decode('utf-8', 'replace')
    v = re.search(r'version:\s*([0-9][0-9.]*)', txt)
    c = re.search(r'commit:\s*([0-9a-f]{40})', txt)
    return (v.group(1) if v else '?'), (ZIP_URL % c.group(1) if c else None)
STUDENT_FILES = {'config.json', 'taxonomy.md', 'course_plan.json', 'ticks.json'}


def cmd_update(argv):
    """Replace the engine files with the newest version. Never touches notes, records, settings or state."""
    import tempfile, zipfile, urllib.request
    src = os.environ.get('LIFEGUARD_ZIP')   # a local zip, for testing
    tmp = tempfile.mkdtemp(prefix='lifeguard-')
    try:
        zp = J(tmp, 'sb.zip')
        if src:
            shutil.copy(src, zp)
        else:
            try:
                newest, zid = _manifest()
            except Exception as e:
                print('update failed: could not reach the release page (%s). Check the internet connection and try again.' % (getattr(e, 'reason', None) or e))
                sys.exit(1)
            if '--check' in argv:
                print('installed %s, newest %s' % (_version(), newest))
                return
            if not zid:
                print('update failed: could not read the release information')
                sys.exit(1)
            vt = lambda s: tuple(int(x) for x in re.findall(r'\d+', s or '0'))
            if vt(newest) <= vt(_version()) and '--force' not in argv:
                print('LifeGuard %s is the newest version' % newest)
                return
            try:
                _fetch(zid, zp)
            except Exception as e:
                print('update failed: the download did not finish (%s). Try again.' % (getattr(e, 'reason', None) or e))
                sys.exit(1)
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp)
        roots = [d for d in glob.glob(J(tmp, '*')) if os.path.isdir(J(d, 'engine'))]
        if not roots:
            print('update failed: the download has no engine folder')
            sys.exit(1)
        new = roots[0]
        newv = read(J(new, 'engine', 'VERSION')).strip() if os.path.exists(J(new, 'engine', 'VERSION')) else '?'
        if '--check' in argv:
            print('installed %s, newest %s' % (_version(), newv))
            return
        bdir = J(HOME, '.lifeguard-backups', now().strftime('%Y-%m-%d'), 'update-' + _version())
        n = 0
        pairs = []
        for base, _, files in os.walk(J(new, 'engine')):
            for f in files:
                s = J(base, f)
                pairs.append((s, J(SB, os.path.relpath(s, J(new, 'engine')))))
        for f in ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md'):
            pairs.append((J(new, f), J(ROOT, f)))
        for base, _, files in os.walk(J(new, '.agents')):
            for f in files:
                s = J(base, f)
                pairs.append((s, J(ROOT, os.path.relpath(s, new))))
        pairs.append((J(new, 'template', 'Homework Dashboard.md'), J(ROOT, 'Homework Dashboard.md')))
        pairs.append((J(new, 'template', 'הגדרות.md'), J(ROOT, 'הגדרות.md')))
        pairs.append((J(new, 'template', 'פרטיות ותנאי שימוש.md'), J(ROOT, 'פרטיות ותנאי שימוש.md')))
        for base, _, files in os.walk(J(new, 'template', '.obsidian', 'snippets')):
            for f in files:
                pairs.append((J(base, f), J(ROOT, '.obsidian', 'snippets', f)))
        dash = J(ROOT, 'Homework Dashboard.md')
        old_sync = re.findall(SYNC_LINE_RE, read(dash)) if os.path.exists(dash) else []
        for s, d in pairs:
            if not os.path.exists(s) or os.path.basename(d) in STUDENT_FILES:
                continue
            if os.path.exists(d):
                if open(s, 'rb').read() == open(d, 'rb').read():
                    continue
                os.makedirs(os.path.dirname(J(bdir, os.path.relpath(d, ROOT))), exist_ok=True)
                shutil.copy2(d, J(bdir, os.path.relpath(d, ROOT)))
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(s, d)
            n += 1
        if not os.path.exists(J(SB, 'taxonomy.md')) and os.path.exists(J(SB, 'taxonomy.template.md')):
            shutil.copy2(J(SB, 'taxonomy.template.md'), J(SB, 'taxonomy.md'))
        apply_settings()
        # the dashboard keeps its sync line and becomes the official version again
        if old_sync and os.path.exists(dash):
            dt_ = read(dash)
            ms = list(re.finditer(SYNC_LINE_RE, dt_))
            if ms:
                dt_ = dt_[:ms[-1].start()] + old_sync[-1] + dt_[ms[-1].end():]
                with open(dash, 'w', encoding='utf-8') as fh:
                    fh.write(dt_)
        capture(cmd_dashboard_ref, [])
        print('updated to %s: %d file(s) replaced%s' % (newv, n, ' (old copies in %s)' % bdir if n else ''))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


COMMANDS = {'dashboard-ref': cmd_dashboard_ref, 'start': cmd_start, 'plan': cmd_plan, 'finish': cmd_finish, 'end': cmd_end, 'log': cmd_log,
            'mail': cmd_mail, 'notify': cmd_notify, 'lock': cmd_lock, 'cal': cmd_cal, 'week': cmd_week, 'now': cmd_now,
            'nosummary': cmd_nosummary, 'set-week1': cmd_set_week1, 'render': cmd_render, 'doctor': cmd_doctor,
            'check': cmd_check, 'gate': cmd_gate, 'whoami': cmd_whoami, 'push': cmd_push,
            'alert': lambda a: BOARD().cmd_alert(S_SELF, a), 'timetable': lambda a: BOARD().cmd_timetable(S_SELF, a),
            'schedule': lambda a: BOARD().cmd_schedule(S_SELF, a),
            'replan': lambda a: __import__('replan').cmd(a) if (mod('planning') or (a and a[0] in ('tick', 'units'))) else print('the planning module is off (lg.py setup module planning on, or the settings page)'),
            'env': cmd_env, 'setup': cmd_setup, 'update': cmd_update, 'version': cmd_version,
            'pdftext': cmd_pdftext, 'pdfinfo': cmd_pdfinfo, 'move': cmd_move, 'backup': cmd_backup, 'unzip': cmd_unzip,
            'effort': cmd_effort, 'browser': cmd_browser, 'intake': cmd_intake}

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(0 if len(sys.argv) < 2 else 2)
    os.chdir(ROOT)
    if hasattr(sys.stdout, 'reconfigure'):
        try:   # Hebrew output on a Windows console
            sys.stdout.reconfigure(encoding='utf-8')
        except Exception:
            pass
    if sys.argv[1] not in ('start', 'end', 'log', 'gate', 'whoami', 'env', 'setup', 'update', 'version', 'pdftext', 'pdfinfo', 'render', 'backup'):
        try:
            heartbeat()
        except Exception:
            pass
    COMMANDS[sys.argv[1]](sys.argv[2:])
