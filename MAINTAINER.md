# Maintainer notes

Version 0.2.0, 17.12.2026. Built from the engine of the author's own study vault, cleaned of everything personal and of everything tied to one university. This file is not in the release zip (.gitattributes export-ignore).

## What changed from the personal vault
* One scheduled task instead of two: `lg.py gate` with no flag does filing, lecture summaries and homework in one run, and ends within a minute when there is nothing to do (cheap on the student's plan). `--admin` and `--lectures` still split it.
* Courses, short names, labels, course website links and the semester start come from `.lifeguard/config.json`, written only by `lg.py setup` (the onboarding interview runs it). The dashboard, the course hubs and the plan read the same config; nothing is hard coded.
* No Claude Code hooks. The rules tell every AI to run `tools/rlm.py` and `lg.py check` after each edit, and to move and back up files with `lg.py move` and `lg.py backup`, which work the same on Mac and Windows and never overwrite.
* PDFs without poppler: `lg.py pdftext`, `pdfinfo` and `render` fall back to the pypdf and pypdfium2 Python packages, which the installer adds.
* No phone push: the scheduled run's final message is the notification.
* New commands: `env` (health of the computer and folder), `setup`, `update` (replaces engine files only, keeps notes, settings, taxonomy and the dashboard's sync time), `move`, `backup`, `unzip`, `version`.
* Stdin: some AI apps run commands with an open, empty stdin; lg.py waits at most 2 seconds for keys.

## Settings and onboarding
* One settings file, `.lifeguard/config.json`. The "הגדרות" page in Obsidian edits it (a dataviewjs form, writes only the keys it shows, keeps the rest), and `lg.py setup` edits it from chat. `lg.py setup show` prints it for the AI at the start of every session.
* Every run (plan, gate, start, env, setup show) calls `apply_settings`: a folder for every semester, folders and starter files for every course added on the page, a tag and timetable name per course. Nothing is ever moved or removed.
* Settings the rules follow: language, tone, analogies and background (AGENTS.md); homework help per course, never, on_request or hints, a full solution never (AGENTS.md); summary depth, diagrams, GIF, number of check questions (summaries.md, lecture_fast.md); which groups go into the notification (notify.md); runs per day and the AI app (onboarding).
* Onboarding: stage 1 is the settings page (the dashboard shows a welcome banner until it is saved); stage 2 is the AI skill `lifeguard-onboarding` (reads syllabi and AI policies into each course's Progress.md, sets up the scheduled task, first sync with the student). Flags: onboarding.form, onboarding.ai.

## New in 0.2.0
* One Inbox at the folder root. The student never sorts by course: filing and the fast lecture pass find the course from the first page (title, code, lecturer, topic, the class on now). Unclear files stay and get the board alert "inbox:_:<file>". Course Inboxes of older folders are still read; new courses get no Inbox folder.
* Usage levels (config "usage": light, standard, full; `lg.py setup usage`, a card on the settings page). A level only fills other settings: runs a day, automatic summaries (new "summaries.auto"), depth, GIF, questions, browser frequencies, replan frequency. RUNBOOK has a "Saving tokens" section.
* Effort: progress.py writes `effort_left`; the dashboard shows "נשארו". Typed homework gets one unit per question of effort_q, finished by ticks (dashboard checkboxes, or `lg.py replan tick` from the chat that checks work, which works without the planning module). After a submission the sync asks now and then how long it really took (board alert "effortask", at most one every 3 days and one per course a week); `lg.py effort record|show|factor` keeps effort_log.json, and the per course factor (median of the last 5, 0.5 to 2) multiplies new estimates (homework.md) and the planner's minutes.
* Weekly timetable on the settings page (config "timetable_weekly", or `lg.py setup timetable set` from a screenshot the AI reads). board.weekly_timetable writes timetable.json from it when the timetable module is off; the dashboard and the planner read it as before.
* Weekly planning (module "planning"): replan.py from the author's vault, with every personal rule moved to config "planning" (window, later start days, days off, max hours, block lengths, morning or evening, replan frequency weekly, daily or on_change, busy calendar words). Calendar events only with the calendar module. runbook/planning.md.
* Browser modules: "lms_download" (course site files through the student's signed in browser, `lg.py browser` state, `lg.py intake` from the downloads folder into the Inbox) and "recordings" (Panopto transcripts through tools/panopto.js, which works on any Panopto host). runbook/browser.md. Frequencies in config "browser".

## Modules
On by `lg.py setup module <name> on` or the settings page, all off by default: planning, timetable (classes from a class calendar instead of the weekly table), calendar, lms_download, recordings, submission_pdf. Dormant code paths: mail triage, handwritten homework templates, explainer videos.

## Tested (16.12.2026, Linux container)
* Fresh install from the release zip, with Python 3.13 and with Python 3.9 (the version macOS ships).
* Onboarding commands, a lecture and an assignment sheet in an Inbox, gate, filing with `move`, render and pdftext, homework note, finish, end, quiet gate, update twice, whole vault health check with 0 problems.
* All six dashboard blocks run without errors on an empty vault and on one with homework, quizzes, grades and course website links (a stand-in for Obsidian and Dataview, not Obsidian itself).

* The settings page: renders on an empty vault, refuses an empty save, saves a semester and a first course in one go, and lg.py then builds the course folders (a stand-in for Obsidian).

## Tested for 0.2.0 (17.12.2026, Linux container)
* Fresh install from a release zip; settings by command (semester, courses, usage light, weekly timetable with a bad line refused, planning settings with a bad time refused).
* Root Inbox: plan and gate list both files with the course left to the content; browser start, intake from a stand-in downloads folder (old and partial files left), seen, add, done; the daily browser line in the gate.
* Typed homework: a tick gives done [1], progress 33, effort_left 2.5; draft and apply of a week plan around the weekly classes, days off and later start; no calendar changes with the calendar module off.
* After submission: the effortask alert, `effort record`, the factor, the alert closing by itself.
* Dashboard (all blocks) and the settings page in the stand-in: renders, refuses a duplicate course, the "full" usage button fills the fields, save keeps the timetable and the downloads folder, lg.py reads it with no setting problems. Python 3.9 compiles every script.

## Not tested yet
* Windows (install.ps1 and lg.py on Windows) and a real Obsidian window. The first pilot is the first real test.
* The browser modules with a real course site, a real Panopto, and an AI app's browser tool; whether the app may read the downloads folder.
* The sync driven by ChatGPT or Gemini scheduled tasks.

## Distribution
* Source and releases: the public repo github.com/GiladTafla/lifeguard (one squashed commit before it went public, 17.12.2026).
* `release.txt` on main names the current version and the commit it was built from. The installers (`install.sh`, `install.ps1`, run straight from raw.githubusercontent.com) and `lg.py update` read it and download GitHub's archive of that commit (`/archive/<sha>.zip`). Commits, not tags: this session's git proxy refuses tag pushes. GitHub's archive honors `.gitattributes` export-ignore, so this file is not in it.
* `lg.py update` tries Python's own HTTPS first and falls back to the system curl (python.org installs on macOS often lack certificates).
* Until 0.2.1 the installers and the updater read a Google Doc manifest on Drive ("LifeGuard latest"). That page stays at 0.2.2, the first version that updates from GitHub, so old installs and old Drive install links still reach GitHub after one update. Do not change it again.

## Release
1. Bump `engine/VERSION`, commit, push main.
2. Scan for personal data and secrets: names, ID numbers, emails, university URLs, calendar ids, local paths, keys and tokens (`detect-secrets scan`).
3. Note the full sha of that commit (`git rev-parse HEAD`).
4. In `release.txt` set `version:` to the new version and `commit:` to that sha, commit and push. Students get it with `lg.py update`; new installs get it at once.
5. Check: `curl -fsSL https://raw.githubusercontent.com/GiladTafla/lifeguard/main/install.sh | LIFEGUARD_DIR=/tmp/lg-test LIFEGUARD_NO_OPEN=1 bash` ends with READY.
