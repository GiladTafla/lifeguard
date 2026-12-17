# Weekly study plan (module "planning")

Read this when the student asks to plan their study (a week, a day, an exam), asks how the week went, or when the gate's work list has a line "replan: <reason>". The goal: at any moment the student knows what to study in the next hour, down to the question, with nothing to fill in by hand.

`lg.py replan ...` works only while the module is on (`lg.py setup module planning on`, or the settings page). The settings that shape the plan are in `lg.py setup show`, line "planning": the study window, later start days, days off, at most hours a day, deep and light block lengths, morning or evening person, how often to replan, and the words that mark busy calendar events (work shifts and the like).

## Where it lives

* One plan file per semester week: "תכנון/Week NN.md" at the folder root (NN as `lg.py week` gives it, two digits). The dashboard's "לו״ז" reads every file in "תכנון/" with a "blocks" list and shows each block among the day's classes. The student marks a block there (בוצע, דילגתי), and ticks the sections of a homework block as they finish them.
* Classes come from the weekly timetable on the settings page (or the timetable module's calendar), never from guesses.
* With the calendar module on, each block also gets a short event in the student's calendar (section "Calendar events"). Without it, the plan files and the dashboard are the plan.

Plan file frontmatter: tags (plan), title ("שבוע NN"), week, from and to (YYYY-MM-DD), blocks: a list. Each block:

| field | value |
|---|---|
| id | "wNN-XX", unique in the file, never reused |
| date, start, end | YYYY-MM-DD, quoted "HH:MM" |
| course | course folder name |
| kind | שיעורי בית, הכנה לבוחן, חזרה, קריאה, השלמת הרצאה, רזרבה |
| title | short: "<course short>, <what>", for example "לינארית, HW7 שאלה 4" |
| goal | one checkable outcome |
| energy | גבוהה, בינונית or נמוכה |
| target | vault path of the homework or reading note, or "quiz:<course>\|<item>" for a quiz or exam in בחנים.md |
| units | homework blocks: the question or section ids the block covers |
| prep | what to open first: a list of {label, path} |
| steps | the order of the block with minutes, the break included |
| check | review and exam blocks only: one question to answer at the end |
| status | מתוכנן when written; the dashboard writes בוצע, חלקית, דילגתי |
| pinned | true: never moved by a replan |
| auto, reason | written by the replan |

`lg.py replan apply` writes these files; never edit blocks by hand except pinned, status or a block the student asked for in chat.

## How progress is known (no tokens)

* Units: a homework note's `effort_q` (minutes per question) gives one unit per question. With the handwriting module, the template pages give units per section.
* A unit is finished when the student ticks it on the dashboard, when the chat that checks their work confirms it (`lg.py replan tick "<note>" <unit>...`), or when the note is מוכן להגשה or הוגש. progress.py turns this into `progress`, `done` and `effort_left` (hours left) in the note; never set them by hand.
* Minutes per unit: effort_q times the student's personal factor for that course (`lg.py effort show`).

## Building the first plan of a week (in chat)

1. `lg.py replan draft`. It prints a brief (open work with units, minutes and due dates, quizzes, free time per day after classes and busy events, weak spots from Progress.md) and saves a draft in ".lifeguard/scratch.nosync/replan_draft.json". With the calendar module, first fetch the calendar for today to 8 days ahead and pipe it to `lg.py replan busy` (format in `lg.py replan` help).
2. Ask the student only what the folder cannot show: hours they are not available this week, an exam not yet in בחנים.md.
3. Show the plan in chat, short, per day (time, title, goal). Change the draft JSON only for a reason the student gave or a clear rule below; give each change a short Hebrew "reason".
4. After the student approves: `lg.py replan apply`. If it says APPLY REFUSED, fix the JSON as it says and apply again. Then the calendar changes it prints (calendar module only), then `lg.py replan ok` with "block id|event id" per change.

## The sync step (gate line "replan: <reason>")

The same steps without asking: draft, look at it against the brief, change it only for a clear reason (energy, a weak spot that repeats), apply, calendar changes if the module is on. A replan in the sync never sends a notification of its own; mention it in one line only when today's blocks changed. Work that does not fit before its due date without breaking a rule is an alert: key "replanfit:<course>:<note>" with its Hebrew line. Never break a rule to fit it.

How often (setting "planning.replan"): weekly (light usage: the first run of each week, then only when the student asks), daily (the first run of each day, plus a new assignment, a changed due date, new ticks or a stalled block), on_change (also ahead or behind plan, at most every 3 hours).

## Rules for blocks

Research behind them: practice in 60 to 90 minute stretches with short rests (Ericsson); fixed short breaks rather than open ended sessions (Biwer et al., 2023); micro breaks of up to 10 minutes reduce fatigue (Albulescu et al., 2022); spacing review across sessions beats continuing past mastery (Rohrer and Pashler, 2007).

* Deep block: the setting deep_min (default 90), as two halves of work with a 10 minute break away from the screen. Light block: light_min (default 45). 20 minutes between blocks. At most three deep blocks a day; past max_hours a day, work spills only when a deadline forces it.
* Only inside the study window; later on the late start days; nothing on days off. Not in a break between classes and not during a class: before the first class, after the last one (60 minutes before and 45 after for travel), or on a free day. 30 minutes around other calendar events.
* Energy: deep blocks (new homework questions, proofs, a timed practice exam) early in a free day or before classes; after 4 hours of classes, or on a day with a busy event (busy_words), only light blocks; nothing on a day of a night shift and until 14:00 after it. An evening person's blocks start in the afternoon when the day allows.
* One buffer block (רזרבה) a week, empty on purpose.
* Priorities: (1) graded work due within 7 days, by hours left, finishing a day before the due date (up to 3 hours before it when that is impossible, the reason says צפוף); of two due the same day the bigger goes first; the units of one assignment stay in order across its blocks. (2) In class quizzes and exams, planned backwards: an in class quiz about 3.5 hours over its last 6 days, a midterm about 9 hours; the last 3 days hold a timed practice exam; prep_hours in בחנים.md overrides. (3) A topic that appears twice or more as a mistake in Progress.md gets a 45 minute review block, repeated after about 3 and 7 days. (4) Lectures not yet gone over, course site quizzes still open.
* Practice exams are built at the level of the course's official sample exam or harder, never easier.

Academic integrity, enforced in code: a homework block names question and section numbers and minutes only. Its prep is at the level of the whole assignment (the sheet, the lectures it covers), never "for question 2 review theorem X", and it has no check question, hint or technique. Review and exam blocks may have check questions and practice problems. Nothing from a solution file is read.

## Calendar events (calendar module only)

One event per block: summary = the block title; start and end as in the block; description: the goal, then "הפירוט בדשבורד, בלו״ז של היום.", then the marker "studyblock:<id>"; a 10 minute reminder. A moved event: the replan takes the new time and pins the block. A deleted event: the block becomes בוטל. Only events with a "studyblock:" marker are ever changed or deleted.

## How the week went

When the student asks, or at the start of the next week's plan: planned against done per course, which blocks were skipped and why, patterns (a time of day or a kind of block that keeps failing), and the next plan changes accordingly. Real hours of a finished assignment go to `lg.py effort record` (homework.md, "Effort estimate").
