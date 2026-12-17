# Fast lecture pass

Goal: the student drops lecture slides into the Inbox (often at the start of class) and follows the summary in Obsidian while the run is going. A run takes 10 to 20 minutes, so within ONE run:
* the beginning of the lecture is written to the summary file within the first few minutes,
* the file then grows chunk by chunk, saved after every chunk, so Obsidian shows it growing,
* and by the end of the same run the summary is complete (all pages, diagrams, mistakes, questions). Never leave a lecture half done for a later run.

If summaries are not automatic (`lg.py setup show`: "summaries automatic: no"), this pass only files the lecture files and stops; summaries are written when the student asks.

Commands run from the folder root. Never delete files. The plan lists the lecture work: Inbox files that may be lectures, partial summaries, and recent lectures without a summary (`lg.py plan` prints it again at any time).

## 0. Lock
`lg.py lock take "<run id>"` (the run id from the plan; a chat session uses a name of its own, for example "chat 14:05"). If it answers HELD, another run is writing a summary right now: skip the fast pass. At the end of the fast pass (also on error) `lg.py lock release`.

## 1. Find work, in this order
a. Lecture files in the root Inbox, in any course Inbox, or loose in a course root. For a root Inbox file, find the course first from the first page (course title, code, lecturer, topic; the class that is on now in the timetable is a strong hint for a file dropped during class); when two courses fit equally, leave the file for the filing step. These are lecture slides or notes, including pre-class versions (template, תבנית, לפני) and after-class versions (אחרי, full). Decide by file name and first page (the plan marks which files look like a lecture by name and which are unclear). File ONLY these now: `lg.py move "<file>" "Semester N/<course>/Lectures/Week NN/"`. The week is the week of the lecture date (`lg.py week YYYY-MM-DD` computes it); the lecture date is today for a file just dropped during class, else a date on the slides or the class calendar (timetable module), else the file's date. If move says EXISTS identical, move the new copy to "Semester N/_to_delete/". Everything else in the Inbox waits for the filing step.
b. Partial summaries left by a run that was cut off (frontmatter build: חלקי or build: גימור): finish them first.
c. Lectures in "Lectures/" from the last 14 days with no summary under any name (summary name = lecture identifier without version words). Newest first.
Finish one lecture completely before starting the next. Do not stop the fast pass early to save time for later steps.

## 2. Writing order inside the run (speed first, then completeness)
Source: the most complete version available (after/full over before/template).

Step 1, the opening, as fast as possible (target: file saved within about 3 minutes of the run starting):
* `lg.py pdftext "<pdf>" 1 8` for the first pages, and the page count T from `lg.py pdfinfo "<pdf>"`. Render pages only if the text is garbled or handwritten (`lg.py render "<pdf>" 1 8`).
* Do not read anything else first (the other runbook files, Progress.md, the previous summary and the style file can wait until right after this save; the format is below).
* Create "Summaries/Week NN/<lecture identifier>.md" with frontmatter (course, lecture, source, sources, date, created, tags: summary plus the course tag from config.json, build: חלקי, covered_pages: "1-P", total_pages: T), the bold title "<course short name>, הרצאה <N>: <topic>", then
  > [!info] סיכום בבנייה
  > ‏מכסה עמודים 1 עד P מתוך T, ממשיך להתעדכן בדקות הקרובות.
  then "## החומר" with the subsections of pages 1..P (P ends at a topic boundary), and as the last line exactly: <!-- lifeguard:continue -->
* Run rlm.py and `lg.py check "<file>"`, and add the lecture to "Summaries/סיכום הקורס.md" (table of contents item, section and embed, in lecture order, before the final formula sheet embed) so it shows up right away.

Step 2, the body, chunk by chunk:
* Now read ".lifeguard/runbook/conventions.md", ".lifeguard/runbook/summaries.md", ".lifeguard/summary_style.md", ".lifeguard/taxonomy.md", the course "Notes/Progress.md" and the previous lecture summary.
* Then repeat: read the next 10 to 15 pages, write their subsections directly above the <!-- lifeguard:continue --> line, update covered_pages and the page numbers in the callout, run rlm.py, save. Each save is visible to the student, so save after every chunk. Never stop in the middle of a definition, proof or example. Never change text above the marker except the callout numbers; anything the student typed meanwhile stays.
* When covered_pages reaches T, set build: גימור.

Step 3, finishing, still in the same run:
* Insert "## על מה ההרצאה" right after the title (2 to 3 orientation lines and the Mermaid map when diagrams are on), the diagrams summary_style.md asks for (when on), "## טעויות נפוצות", "## שאלות וידוא הבנה" (as many folded callouts as the settings say, including the answer to the "נסה בעצמך" exercise), topic tags and related in the frontmatter, and the lecture's section in "Summaries/דף נוסחאות ומשפטים.md".
* Remove the "סיכום בבנייה" callout and the marker line, remove build, covered_pages and total_pages, set versions_done. Run rlm.py and `lg.py check "<file>"` once more and fix what it reports.
* If a newer version (after/full) arrived meanwhile, apply the update in place rule of summaries.md, so the result reads as written from the final version.
* Only if the run is truly cut off does build stay in the file; the next run then finishes it first (1b).

## 3. Content and format rules (same as every summary; the full text is in summaries.md, including the student's summary settings: depth, diagrams, GIF, number of check questions)
* Follow summary_style.md: a "> [!tip] בשתי מילים" callout opening each topic, simple intuition first, then the formal statement exactly as in the lecture, proofs as named numbered steps, the lecture's examples worked step by step plus a harder case, one "**נסה בעצמך:**" exercise in the body.
* Coverage: every definition, theorem, lemma, claim, proof idea, formula and example, in the lecture's order. Concise wording, never concise coverage. Mark anything beyond the lecture "(מעבר לחומר ההרצאה)". Unreadable part: say so, never guess.
* Hebrew, technical terms in English as in the material, math in LaTeX. Never Hebrew inside math (including \text{}); justifications as [1], [2] with a "**הצדקות:**" line. Never $ as currency.
* Lists of conditions: one per line in an indented blockquote with an empty ">" line between items, conclusion after it. After every theorem, lemma, corollary or key rule, a "**מתי משתמשים:**" line.
* Right to left: rlm.py after every save. Never use dashes in prose. Clean, professional tone, no slang.
* Scope: the lecture as taught, in full. Homework is never a factor: do not leave out or soften any proof, step, example or check question because it resembles a homework question.

## 4. Notification keys
"sum:<course>:<summary file name>" for a completed summary ("הסיכום של ... הושלם, כולל דיאגרמות ושאלות"). A completed lecture summary is always worth a notification, even if it is the only item.
