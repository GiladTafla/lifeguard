# Homework notes

Read this (after conventions.md) when a homework note is created, a placeholder body is replaced, or a note's frontmatter is fixed.

## New homework notes

The plan lists every assignment sheet in a course's Homework folder that has no note yet (a sheet is "HW<N> <L> assignment.pdf", or a folder "HW<N> <L> questions/"). Create "Homework/HW<N> <L>.md" for it:

* Frontmatter: course (course folder name), hw (number), due (ISO YYYY-MM-DDTHH:MM), status: לא התחלתי, effort, effort_hours and effort_q (from the difficulty of the questions, "Effort estimate" below), progress: 0, tags: homework plus the course tag plus topic tags of the lectures it covers, up (conventions.md, "Tags and graph links").
* Due date priority: (1) a date printed in the sheet; (2) a date the student or an official message gave; (3) the course rule recorded in that course's "Notes/Progress.md" under "## מדיניות הקורס" (for example "due Sunday 23:00, ten days after publication"); (4) a guidelines or syllabus file in "Course Info". When the date comes from a rule or a pattern rather than the sheet or an official message, say in the report that it is estimated (key "nodue:<course>:HW<N>"). If nothing applies, leave due empty and report it (`lg.py finish` reports an empty due with the same key).
* Math and written courses: build the note from "Templates/Homework.md". Header: replace the first bold line with the student's full name (config.json student name, `lg.py setup show`; leave the line as it is if no name is set), then a bold title "<course label>, תרגיל בית <N>". Right after the header and its "---" line, the "## הצהרת שימוש ב AI" section exactly as in the template, followed by "---". The %% comment in it is where the student writes how they used AI in this assignment; never fill in or change that part. Body: headings only, matching the sheet's structure: "## שאלה N" for each mandatory question and "### (a)" for each section (same labels as the sheet), each followed by empty lines for the answer, with a "---" line between questions. A question without sections still gets one "### " heading (for example "### תשובה") so progress can be measured.
* Programming courses (kind programming, or any assignment with starter code files): create only a tracking note: frontmatter as above, a bold title "<course label>, תרגיל בית <N>", one line saying the code is in "Homework/HW<N> <L> code/", and a checklist ("- [ ] `file.py`") of the files to submit, plus a final item that all provided tests pass. File names only.
* Never copy question text, given data, hints or other content from the sheet into the note, unless the course's "Notes/Progress.md" says the student wants the questions quoted (then quote them exactly in "> [!question]" callouts, never rephrase or explain). In every course: skip parts marked optional, רשות, bonus or not submitted, and never add solution content, hints or ideas.
* Notification key "new:<course>:HW<N>" for a new homework note.

When the plan says "assignment sheet arrived, replace the placeholder body once", build the body as above (only if the student wrote nothing of their own in the note; never change due or status).

## Effort estimate

The effort of an assignment is how long it will take the student, from the difficulty of its questions, not from their number. Read the sheet (never a solution file) and estimate every answer unit (a question, or a section of it) in minutes:
* routine: a direct use of a definition, a computation, a step done in class: 10 to 25 minutes;
* standard: a proof or solution that follows a pattern from the lectures or recitations, or combines two concepts: 30 to 50 minutes;
* hard: needs an idea that was not shown in class, a long proof in several parts, or material from the last lecture only: 60 to 90 minutes.
Add a quarter to a unit whose topic is a weak spot in the course's "Notes/Progress.md". Then multiply every unit by the student's personal factor for that course (`lg.py effort factor "<course>"`, 1.0 until real hours are known): it comes from the real hours of their past assignments, so the estimates fit this student. Readings: about 3 minutes per page of mandatory reading plus 15 minutes for the reading note. Programming: 30 to 120 minutes per program by size, plus the tests.
Write to the frontmatter:
* effort_q: minutes per question as a flow map, for example "effort_q: {1: 50, 2: 125, 3: 60}" (question numbers as on the sheet, optional questions left out; readings and programs leave it out);
* effort_hours: the total in hours, rounded to half an hour (a number, for example 6.5);
* effort: the level from the hours: קל up to 2.5, בינוני up to 5, כבד above 5.
Write only numbers: never a reason, a topic or a technique per question (academic integrity: the estimate must not hint at a solution). The dashboard shows the hours and lets the student change them; a value they set stays as they left it.

As the student works, the hours left go down by themselves: progress.py writes `effort_left` from the progress (and from the questions ticked on the dashboard), and the dashboard shows "נשארו". Now and then, after a submission, the sync asks the student on the dashboard how long the assignment really took (alert "effortask:<course>:<note>", at most one every few days). Their answer is recorded with `lg.py effort record "<note>" <hours>` (replies.md); when the student says it in chat, record it the same way. That keeps the personal factor up to date.

## Existing homework notes

Never touch anything below the frontmatter (except reading notes as readings.md allows, and replacing a placeholder body). Only fix frontmatter if a field is missing or malformed. Never change an existing due date, except for a deadline change the student or an official message confirmed.

Status rules:
1. From "לא התחלתי" to "בעבודה", when the student has clearly started: for a math or written note, there is answer text of their own under at least one section heading; for a programming assignment, any file in "Homework/HW<N> <L> code/" was modified after the assignment was published; for a reading note, at least one checkbox is checked. progress.py applies this rule (`lg.py finish` runs it); do not set it by hand.
2. To "הוגש" only when the student says they submitted it, or an official submission confirmation shows it.

Never set any other status automatically (מוכן להגשה is set only by the student), and never move a status backwards. The student also changes statuses on the dashboard, so a status can change between runs in either direction: leave what you find. If you moved a file that a note or Progress.md refers to by path, update that path text.

## Progress

progress.py updates the progress field (0 to 100) in every homework note's frontmatter: the share of the provided tests that pass for a programming note with tests, or checked items out of all checklist items, or answered sections out of all "###" sections, or 100 when status is מוכן להגשה or הוגש. `lg.py finish` runs it; never edit that script or the field by hand.

The "## Assignments" section of a course's "Notes/Progress.md" is a live Dataview table that reads the homework notes. It needs no upkeep: never edit it and never add rows to it.

## Submission PDF (module submission_pdf, off by default)

Only when the module is on (it needs pandoc and a TeX installation with xelatex): when the student sets a math or written note to מוכן להגשה, `python3 .lifeguard/tools/export_hw.py --pending` lists it. For each listed note: back it up, fix only clear spelling mistakes in the prose (never math, code, wording or content, and never comment on correctness), run rlm.py and `lg.py check`, then `python3 .lifeguard/tools/export_hw.py "<note>"` writes "<note name> Submission.pdf" next to it. Render page 1 and look at it once. Key "subpdf:<course>:<note file name>:<today>", one line naming the PDF and every spelling fix; if it prints ERROR, key "subpdffail:<course>:<note file name>".
