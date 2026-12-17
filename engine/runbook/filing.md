# Filing

Read this (after conventions.md) when the plan has a "filing" section. The plan lists every file waiting in the Inbox at the folder root (the student drops every download there, without sorting by course), in a course Inbox if an older folder still has one, and every loose file sitting directly in a course folder root (the course hub file is not a loose file).

For each listed file, decide first which course it belongs to, then where in that course. The course comes from the content: the course title, code, lecturer or topic on the first page (match against the courses in `lg.py setup show`, their titles and short names), and from the name when it is clear. Then decide the subfolder by its name and its content (`lg.py pdftext`; for scans or garbled text `lg.py render` and look at the pages). Move it with `lg.py move "<file>" "<destination folder>/"` into the right subfolder, in the right week folder where conventions.md asks for one.

* Keep the original file name, except: a syllabus with a meaningless numeric name becomes "Syllabus.pdf" (or "Syllabus 2.pdf" if taken), homework files follow the Homework naming in conventions.md (with the course label), and the characters # ^ | [ ] are dropped from a name that has them (Obsidian cannot link to such a file). To rename, give the new full path as the destination: `lg.py move "<file>" "<folder>/<new name>"`.
* Assignment sheets: the sheet of HW<N> is always named exactly "HW<N> <L> assignment.pdf", also when the downloaded file is a variant such as "with hints", "updated" or "v2" (the dashboard and the plan find the sheet only by that exact name). If a sheet with that name is already there and the new file is a different version, keep the newer one under the exact name and move the older one to "Semester N/_to_delete/" (quiet key "todelete:<course>:<file name>").
* Articles, book chapters, reports and reading lists go to "Reading/" (a reading list that is part of the syllabus goes to "Course Info/").
* Zip archives that accompany an assignment (starter code): `lg.py unzip "<zip>" "<course>/Homework/Week NN/HW<N> <L> code/"` (it never overwrites the student's files), then move the zip into that folder.
* If move says EXISTS identical: move the new copy to "Semester N/_to_delete/" (add " (2)" to the name if one with that name is already there) and mention it in the report. EXISTS different: add " (2)" to the new file's name.
* A file in the root Inbox that names no course but fits one by its topic (the course of the lecture taught today, the open assignment it continues) is filed there; when two courses fit equally, ask.
* Misplaced files: a file in a course Inbox that clearly belongs to another course is a mistake, not something to ask about: if an identical copy already exists in the right course, move it to "Semester N/_to_delete/"; otherwise file it into the right course as usual. The student reviews _to_delete; such moves are a quiet report line, key "todelete:<course>:<file name>".
* If you cannot tell where a file belongs, leave it in the Inbox and list it in the report: key "inbox:_:<file name>" for the root Inbox, "inbox:<course>:<file name>" for a course Inbox. Say in one line which courses it might be, so the student can answer on the dashboard.
* Never move .md files the student wrote.
* A reference sheet that arrives with the lectures but is not a lecture (summaries.md) is filed in "Lectures/" like a lecture file, and then `lg.py nosummary add "<path from the folder root>"` so that no summary is asked for it.
* A document that announces a quiz or an exam (in Course Info, for example) also adds that item to "בחנים.md" in the same run (records.md).

After filing, run `lg.py plan` once: a filed lecture, assignment sheet or reading shows up there as new work. A filed syllabus, reading list or reading file is also the moment to check the reading notes of that course (readings.md) and to note the course rules (due day and hour, AI policy) in "Notes/Progress.md" under "## מדיניות הקורס" when they are not there yet.

What was filed is one summary line in the report. Routine filing alone does not need a notification unless 5 or more files were filed (notify.md).
