# Notifications, with no repeats

Read this when a run has something that may be worth telling the student. Every item has a key; a key that was already notified is never sent again. `lg.py finish` tells you which of your keys are new and adds the new candidates it found in the folder; `lg.py end` records the keys. Never read or edit ".lifeguard/notified.json" yourself (`lg.py notify check` with keys on stdin answers the same question at any point).

## Items and keys

* A new homework note: "new:<course>:HW<N>". A new reading note, or a question about a reading: "newread:..." and "ask:<course>:<file name>".
* A new grade recorded: "grade:<course>:<item>" (name the course, the item and the grade).
* An assignment marked הוגש: "submitted:<course>:<note file name>". Quiet: it never triggers a notification on its own, it only joins one that is sent anyway.
* A completed lecture summary, a reading summary, a summary updated from a newer version, or an unreadable lecture: "sum:...", "sumread:...", "sumupd:..." and "nosum:..." (group them in one line, for example "סיכומים: הושלם לינארית הרצאה 8, הושלמה יזמות קריאה 2").
* A duplicate summary moved to _to_delete: "dupsum:<course>:<file name>".
* Files left in an Inbox because you cannot tell where they belong: "inbox:_:<file name>" (root Inbox) or "inbox:<course>:<file name>". Duplicates and misplaced copies moved to _to_delete are quiet "todelete:<course>:<file name>" items.
* Submission PDFs (module): "subpdf:..." and "subpdffail:...".
* Reported by `lg.py finish` from the folder (use the key exactly as printed):
  - an open assignment or reading due within 2 days: "due2:<course>:<file name>:<due>" (include its progress percentage; for a reading, what to read and the pages);
  - an assignment not submitted whose due time passed within the last 24 hours: "overdue:<course>:<file name>:<due>";
  - a missing due date: "nodue:<course>:HW<N>" (you add the same key yourself for an estimated due date);
  - a full lecture version to upload: "needfull:<course>:<summary name>:<today>" (say the summary was made from the pre-class version and ask for the full version in the Inbox; repeats once a day until it arrives);
  - build_hubs.py failed: "hubfail:<date>";
  - new health check problems: fix the ones in files the sync writes; anything left is one quiet line "בדיקת תקינות: ..." with no key.

## The student's notification settings

A group switched off in the settings (`lg.py setup show`, the "notify about" line) is left out of the notification. Its keys still go to `lg.py finish` and `lg.py end`, so action items keep waiting on the dashboard board. The groups: summaries (sum, sumread, sumupd, nosum, dupsum), deadlines (due2, overdue, nodue, new, newread), grades (grade), filing (inbox, todelete and the filing line), questions (ask, needfull, hubfail, subpdffail).

## The dashboard board

A notification is seen once; items that need the student also wait in the "דורש טיפול" section of the dashboard until they tick them or the folder shows they were handled (".lifeguard/runbook/schedule.md"). So when you pass action keys to `lg.py finish` and `lg.py end`, write them as "key || <the same line as in the notification> || <path to open, optional>".

## Writing the notification

If any new item that is not quiet remains, your final message is ONE short notification in the settings language, grouping the items: the first line is the most important item (a deadline or a question first), then deadlines and questions, new grades, quizzes, then homework and reading items (course, number, due, days left), then full lecture versions to upload, then new summaries and Inbox files, then submissions marked; what was filed is worth one summary line. Run `lg.py end` with `--sent 1` before writing it.

If nothing remains, the final message is one short line, and `lg.py end` gets `--sent 0`. Routine filing, progress updates, hub updates and automatic status changes alone do not need a notification unless 5 or more files were filed. A completed lecture summary is always worth a notification, even if it is the only item.

Always end the run with `lg.py end --id <run id> --sent 0|1 --note "<one line>"` and every key of this run on stdin, the quiet ones too.
