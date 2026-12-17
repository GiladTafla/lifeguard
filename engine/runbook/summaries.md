# Lecture summaries

Read this (after conventions.md) when a lecture summary is written, updated, renamed or added to the cumulative files. Before writing any summary also read ".lifeguard/summary_style.md" and ".lifeguard/taxonomy.md" once per run. The fast lecture pass (".lifeguard/lecture_fast.md") starts every new summary; this file holds the rules that pass and every other summary work follow.

Summaries are per lecture, not per file, and there is exactly ONE summary file per lecture.

## The student's summary settings

Read them once per run (`lg.py setup show`, the "summaries" lines) and apply them to every new summary and every update:
* automatic no (light usage): the sync files lectures but writes no summary by itself; a summary is written when the student asks for one in chat, by the same rules. A partial summary is still finished.
* depth full: everything this file and summary_style.md describe.
* depth compact: the same coverage (every definition, theorem, formula and the lecture's own examples), but proofs as their main idea in one or two lines, no extra harder example, no analogies, and shorter explanations.
* diagrams off: no SVG diagrams and no Mermaid map. GIF off: no animated GIF.
* the number of check questions replaces "6 to 10" (reading summaries: the same number, at least 5).

## One lecture, several files

* Group the files in a course's "Lectures/" folder (PDF, PPTX, or other lecture material) by lecture. Several files can be versions of the same lecture: slides before class ("הרצאה N - לפני.pdf", "lecture 6 template.pdf") and the same slides after class with additions ("הרצאה N - אחרי.pdf", "lecture 6.pdf"). Treat files as one lecture when their names share the lecture number and differ only by a version word (לפני, אחרי, before, after, template, תבנית, annotated, filled, final, a trailing number or "(2)"), or when their first pages show the same lecture number and title. The plan groups by file name and by the source fields of the existing summaries; when two files of one lecture have unrelated names, the first page decides.
* Short reference sheets that are not a lecture (for example a 2 page list of basic facts) get no lecture summary; instead, put their content in a "## יסודות" section at the top of the course formula sheet (after the title), once, and run `lg.py nosummary add "<path from the folder root>"`.
* Summary file names: ALWAYS the lecture identifier without any version word ("Summaries/Week 03/הרצאה 1.md", "Summaries/Week 03/lecture 06.md"), also when the summary is written from a template. If a summary exists under a name that contains a version word, rename it with `lg.py move` to the clean name (back it up first) and replace every link and embed to the old name in all .md files outside .obsidian and .lifeguard; never change references that end in ".pdf", and back up each edited file. Before writing a summary, check that no summary for that lecture already exists under any name. If two summary files cover the same lecture (the plan says so), never create another and never delete either: keep the one embedded in the course summary (or the more complete one), move the other into "Semester N/_to_delete/", and add key "dupsum:<course>:<moved file name>".
* Partial summaries: a summary whose frontmatter has build: חלקי or build: גימור is being built in chunks by the fast pass. Only the fast pass may write it until it is complete.
* The source for a lecture summary is its most complete version: an after/full version over before/template, and the highest numbered after version. List all version files in the frontmatter field sources, and the one used in source.

## Updating from a newer version

The plan lists "update in place from the newer version" when a complete summary was written from a before or template version and a newer after or full version is now in "Lectures/". Update the existing summary in place: back it up first, make it read as if it had been written from the final version (the lecture's own notation, proofs and examples; remove "(השלמה)" markers and any mention of the earlier version), keep everything the student added, update source, sources and versions_done, and make sure the file has the clean name. Append any new key items to that lecture's section in the formula sheet. Take the lecture lock while doing this (`lg.py lock take "<run id>"`, release with `lg.py lock release`). Key "sumupd:<course>:<summary file name>:<new version file name>".

## Full version check

For every lecture summary whose source is a pre-class version only while no full version of that lecture is in "Lectures/" or an Inbox, the student is asked to download the full version into the Inbox, once 24 hours have passed since the lecture (never earlier). The key is "needfull:<course>:<summary file name without .md>:<today as YYYY-MM-DD>"; because it contains today's date, the reminder repeats once a day until the full version arrives. `lg.py finish` reports it by itself when the frontmatter date shows that two days or more have passed; the plan asks you only when the lecture was yesterday or the summary has no date (then find the lecture date and write it into the frontmatter date field, unless the summary is partial).

## Which lectures get a new summary

New lecture summaries are started by the fast pass, newest lecture first, in chunks. Outside the fast pass handle only the backlog that the plan lists: lectures older than 14 days that still have no summary, at most 1 per run, oldest first, and only if the lecture lock is free (`lg.py lock take "<run id>"`; release it when done). Apart from the update and rename rules above, never overwrite or edit an existing lecture summary (the student may have edited it).

Programming courses (kind programming in config.json): the same summary, in a simpler style that overrides summary_style.md where they differ: one "### " subsection per slide topic, in the lecture's order and with the slide's title; each opens with the "> [!tip] בשתי מילים" callout, then a short plain explanation, then MANY code blocks with the printed output as comments or in a text block: the lecture's own code first, then 1 to 3 small extra examples (edge cases, the error a wrong line gives); trace tables where a loop or index changes; "> [!warning]" callouts for traps. Only language features taught so far. No Mermaid map or GIF needed.

## Writing a summary

* Read the lecture fully, every page: `lg.py pdftext` first; if the text is garbled or it is a handwritten scan, `lg.py render` and read the pages visually. Also read the course's "Notes/Progress.md" and the previous lecture's summary, so notation and links stay consistent.
* Coverage is the main requirement: the summary covers ALL the material of the lecture, in the lecture's order. Every topic, definition, theorem, lemma, claim, proof (at least its main idea and key steps), formula and example in the lecture appears in the summary, each with a simple, clear explanation. The student should be able to study the lecture from the summary alone. Be concise in wording, never in coverage.
* Content source: the lecture itself. Stay within its scope, notation and terminology. Anything you add (an extra example, an intuition) must be correct and within the course level; mark anything beyond the lecture material with "(מעבר לחומר ההרצאה)". If a part of the lecture is unreadable, say so instead of guessing.
* Style: follow summary_style.md for every new lecture summary, reading summary and summary update.
* Format (Obsidian): YAML frontmatter with course (course folder name), lecture (number), source (relative path of the lecture file used), sources (all version files), date (lecture date if known, else empty), created (today), tags: summary plus the course tag plus topic tags, and related (conventions.md). Then a bold title "<course short name>, הרצאה <N>: <topic>". Sections in Hebrew, technical terms in English as they appear in the material, math in LaTeX ($...$):
  - "## על מה ההרצאה": 2 to 3 lines of orientation only (which topics, how it connects to the previous lecture), followed by the dependency map from the style guide.
  - "## החומר": the full body. One "### " subsection per topic, in the lecture's order: a simple intuitive explanation first, then the formal definition, theorem or claim exactly as in the lecture, then the proof idea or key steps when the lecture proves it, then the lecture's examples for that topic, worked step by step. Where a concept is hard, add a short analogy that genuinely helps ("💡 אנלוגיה:"), from the student's world (settings background, only when analogies are on) only when it fits naturally. Use [[wikilinks]] for concepts that appear in other summaries of the course.
  - "## טעויות נפוצות": the pitfalls relevant to this lecture's material.
  - "## שאלות וידוא הבנה": 6 to 10 questions covering all the topics, mixed difficulty (concept check, short computation, why or proof idea), each answer hidden in a folded callout: "> [!question]- <question>" followed by "> <answer>" lines.
  Clean and professional tone, no slang. Never use dashes in prose.
* Hebrew and math (mandatory, in summaries, course summaries and formula sheets): never put Hebrew letters inside math ($...$ or $$...$$, including \text{}, \overset{}, \underset{} and aligned justifications); Obsidian renders Hebrew inside math reversed. Inside math use only symbols or English words, or close the math and write the Hebrew outside it. For step by step justifications put [1], [2], ... above the equals signs (\overset{[1]}{=}) and right after the equation add a line "**הצדקות:** [1] <Hebrew reason>; [2] ...". Never use $ as a currency sign (it opens math); write דולר. `lg.py check` finds Hebrew inside math.
* Claim markers: to label a claim or a step so it can be cited later, use stars, never asterisks (Obsidian turns asterisks into bold or italics): (★), (★★) in text and in Mermaid labels, $(\bigstar)$ inside math.
* Right to left alignment (mandatory, in summaries, course summaries, formula sheets and reading notes): Obsidian lays out each line left to right when its first letter is not Hebrew, so a Hebrew line that starts with math, code, a number or an English term ends up left aligned and unreadable. `python3 .lifeguard/tools/rlm.py "<files>"` adds an invisible right to left mark (U+200F) where needed; run it on every file you wrote or edited (`lg.py check` reports lines that still need it). Do not put the mark in headings, table rows, code blocks (including mermaid), embed lines or callout header lines.
* Lists of conditions (mandatory): whenever a theorem, lemma, corollary, law or definition has a list of hypotheses, conditions or numbered claims, put each item on its own line inside an indented blockquote, with an empty ">" line between items, then the conclusion on its own line after the blockquote. Example:

  **משפט 5.** יהיו $a,b,c\in\mathbb{Z}$. נניח כי:

  > (i) $a\mid(b\cdot c)$
  >
  > (ii) $a,b$ זרים

  אזי $a\mid c$.

  Inside the blockquote label items (i), (ii) or (1), (2), not with list markers.
* When to use (mandatory): right after the statement of every theorem, lemma, corollary and key rule (before its proof), add a line "**מתי משתמשים:** ..." with one short concrete example of when it is used. If the typical use relies on material not learned yet, mention it briefly and write "נלמד בהמשך".
* Scope: summaries cover the lecture as taught, in full. Homework is never a factor: do not leave out or soften any proof, step, example or check question because it resembles a homework question.

## Cumulative course summary, "Summaries/סיכום הקורס.md"

This file assembles all lecture summaries into one document through Obsidian embeds, so it never duplicates content. If it is missing, create it: frontmatter (course, tags: summary, course-summary plus the course tag and topic tags, up to the course hub), a bold title "<course short name>, סיכום מצטבר", a line saying it is built automatically from the lecture summaries and that edits belong in the lecture files, a "## תוכן עניינים" list, a "---" line, then the lecture sections, and as the very last line "![[דף נוסחאות ומשפטים]]". Each lecture section is "## הרצאה <N>: <topic>" followed by the embed line "![[<lecture summary file name without .md>]]". Each table of contents item is "- [[#הרצאה <N>: <topic>]]" (the heading text holds no math and no "|" or "#"). The plan lists every lecture summary whose embed is missing: insert its table of contents item and its section in lecture order (before the final formula sheet embed). Each lecture appears exactly once. Only insert lines; never remove or rewrite other lines, and leave any text the student added.

## Cumulative formula and theorem sheet, "Summaries/דף נוסחאות ומשפטים.md"

If missing, create it with frontmatter (course, tags: summary, formula-sheet plus the course tag and topic tags, up) and a bold title "<course short name>, דף נוסחאות ומשפטים", followed by the callout "> [!info] איך לקרוא את הדף". For every complete lecture summary whose section is not yet in the sheet (the plan lists them), append "## הרצאה <N>: <topic>" followed by that lecture's key definitions, theorems, formulas and rules, no proofs or examples, each linking to its lecture with [[<lecture summary file name>#<subsection heading>|↗]]. Every item is:
  * line 1: "- **<Hebrew name>** [[...|↗]]", the name says what the item is ("משפט 5, תכונת ה ε של sup", "הלמה של אוקלידס"), never a bare number;
  * line 2 and on (indented two spaces): the statement in the wording of the lecture, its hypotheses and its claim or defining condition; never an explanation in your own words, tips, examples or proof ideas. Inside Hebrew text, math only as single tokens surrounded by Hebrew words; never start a Hebrew line with an English word;
  * line 3 and on (indented two spaces): the formula as display math alone on its line, "  $$...$$", English words or symbols only inside math. Every definition also gets its full mathematical form, with all quantifiers and domains.
  For programming courses the code goes in an indented code block instead of display math, taught material only. For courses without formulas, list the key concepts, models and frameworks with the same name line and explanation line. If a subsection heading contains "|" or "#", link to the file only. Build the section from the lecture summary file (do not reread the lecture). When a summary is updated from a newer version, append its new key items under that lecture's section. Append only; never rewrite existing lines (except updating links after a rename). Run rlm.py on the file afterwards.

Before inserting lines into an existing summary, course summary or formula sheet, back it up (`lg.py backup`).

## Notification keys

A completed new summary: "sum:<course>:<summary file name>". A summary updated from a newer version: "sumupd:<course>:<summary file name>:<new version file name>". A lecture that could not be read at all: do not create a file; key "nosum:<course>:<lecture file name>". A duplicate summary moved to _to_delete: "dupsum:<course>:<file name>".
