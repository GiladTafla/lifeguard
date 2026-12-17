# LifeGuard summary style

Every new lecture summary and reading summary follows this style, in addition to the format rules in ".lifeguard/runbook/summaries.md" (sections, frontmatter, right to left marks, no Hebrew inside math, condition blockquotes, "מתי משתמשים"). Programming courses use the simpler style in summaries.md.

## Structure
* Under "## על מה ההרצאה", add "### מפת ההרצאה: מה נשען על מה" with a Mermaid flowchart (flowchart TD) of how the lecture's definitions and theorems depend on each other and on earlier lectures, ending in the lecture's main goal. Add one line above it explaining the colors.
  * Node labels in Hebrew, in short lines joined with <br/>; put math symbols on their own line (for example "משפט 4<br/>x−1 ＜ ⌊x⌋ ≤ x"), never Latin letters or symbols in the middle of a Hebrew line (they get reordered). Use the full width "＜" instead of "<".
  * classDef prev (fill:#eef2f7,stroke:#8a99ad,color:#333) for material from earlier lectures, classDef goal (fill:#fde8e8,stroke:#c53030,color:#333,font-weight:bold) for the lecture's main result.
  * If the Mermaid command line tool (mmdc) is installed, check the map with `python3 .lifeguard/tools/mermaid_check.py "<note>"` and look at the image it prints; otherwise keep the map simple (plain node labels, no special characters inside them).
* Each topic subsection starts with a "> [!tip] בשתי מילים" callout: the idea in one or two plain sentences, before any formal statement.
* Use "> [!info]" callouts for a short "why is it called / why do we need it" explanation and "> [!warning]" callouts for a trap, especially one listed as a weak spot in the course's Notes/Progress.md.

## Diagrams
* Add a diagram wherever a picture helps: number lines, intervals, graphs of functions, sets, vectors, matrices and row operations, algorithm steps, frameworks. Aim for one per main topic.
* Diagrams are SVG files in "<course>/Summaries/assets/", named "<course tag>NN-<topic>.svg" (for example linear-algebra05-row-operations.svg), embedded with ![[file.svg]] right after the "בשתי מילים" callout.
* SVG style: white rounded background rect (works in light and dark themes), Helvetica or Arial, a title line at the top, labels in English or math symbols only (no Hebrew in SVG), colors: axis #333, blue #2b6cb0, red #c53030, green #2f855a, orange #dd6b20, gray #888; filled dot = included point, hollow dot = excluded point. Width 720.
* If you can render the SVG to an image (a browser tool, or Python with cairosvg), look at it and fix overlaps before saving; otherwise keep the drawing simple and leave generous space around labels.

## Proofs and examples
* Proofs as numbered steps, each step with a bold short name ("פותחים לפי הכמתים", "טיוטה מהסוף להתחלה") and one line of why.
* After a proof, one line on where the key hypothesis was used ("איפה השתמשנו ב...").
* A short "הרעיון בשלושה שלבים" list before a long proof.
* At least one worked example per topic, with a second one covering a harder case (negative numbers, an edge case). A table of values when it helps.
* One "**נסה בעצמך:**" mini exercise inside the body, with the answer in the check questions at the end.
* 💡 analogies where they genuinely help.

## Templates
* When the lecture file is a pre-class template (blank proofs or examples), fill the blanks with standard proofs using only material learned so far. When the after-class version arrives, update the existing summary in place so it reads as if it had been written from the final version (summaries.md); never add a separate "completions" section.

## Animated GIF (optional, one per lecture)
* When Python with matplotlib and Pillow is available on this computer, a lecture summary gets ONE animated GIF of the lecture's central idea, the thing that "moves": a point stepping along a number line, ε shrinking around sup, a loop variable updating, a row operation transforming a matrix. ".lifeguard/tools/gif_example_density.py" is a worked example.
* Same look as the SVGs, English and math labels only, 720x290 px, 40 to 60 frames, a pause of 1.5 to 3 seconds on key frames, loop forever, under 400 KB. Render every frame as RGB and quantize all frames with ONE shared palette (otherwise the colors flicker). Look at 4 to 6 frames before saving.
* Name it "<course tag>NN-<topic>.gif" in "Summaries/assets/" and embed it right after the static diagram of the same topic (keep the static SVG too, it prints and exports).
* Without matplotlib, skip the GIF; the summary is complete without it.
