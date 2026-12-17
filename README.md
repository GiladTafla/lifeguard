# LifeGuard

An AI study system that lives in a folder on your computer and works with the AI app you already use: Claude, ChatGPT or Gemini.

Drop lecture slides and assignment sheets into one Inbox, for any course. LifeGuard files them, writes a full summary of every lecture (with diagrams and check questions), opens a homework note for every assignment, plans your study week around your classes and deadlines, and keeps a dashboard in Obsidian with what is due, what is open and your grades. In chat it teaches from your own course material, and it never solves graded homework for you.

Status: pilot, version 0.2. Hebrew first.

## What you need
- macOS or Windows
- [Obsidian](https://obsidian.md) (free)
- [Python](https://www.python.org/downloads/) 3.9 or newer
- A desktop AI app that can work on a local folder and run scheduled tasks: Claude desktop, ChatGPT desktop (Work), or Gemini for Mac

## Install
macOS, in Terminal:

    curl -fsSL "https://drive.usercontent.google.com/download?id=1pBmVSCyNOJAJvyZv5hw-WxUeqhTJY7iW&export=download&confirm=t" | bash

Windows, in PowerShell:

    irm "https://drive.usercontent.google.com/download?id=1SnUASFZ02RTeCOmIiujxdkl27hOlRZk5&export=download&confirm=t" | iex

Then open the new `Documents/LifeGuard` folder in Obsidian (Open folder as vault, then Trust author and enable plugins). The dashboard links to the settings page: fill it in (about three minutes), then open the same folder in your AI app and type: בוא נתחיל

## Update

    python3 .lifeguard/lg.py update

Run it in the LifeGuard folder (Windows: `py .lifeguard/lg.py update`). An update replaces engine files only. Your notes, records, settings and course files are never touched.

## What's in the repo

| Path | Installed to | What it is |
| --- | --- | --- |
| AGENTS.md | folder root | The rules every AI follows; the single source of truth |
| CLAUDE.md, GEMINI.md | folder root | Thin pointers to AGENTS.md |
| .agents/skills/lifeguard-onboarding | .agents/skills, .claude/skills | Second stage of onboarding: reads syllabi and course policies, sets up the sync |
| engine/ | .lifeguard/ | lg.py and the scripts, the sync runbook, summary style |
| template/ | folder root | Empty vault: Obsidian settings and plugins, dashboard, settings page (הגדרות), records, homework template |
| install.sh, install.ps1 | | One-command installers |

## Privacy
Your files stay on your computer. LifeGuard has no server, no account and no telemetry. The files are read by the AI app you choose, under that app's terms. LifeGuard never asks for passwords, ID numbers or card details, and needs no API keys. Details: [PRIVACY.md](PRIVACY.md) (in Hebrew inside the folder: "פרטיות ותנאי שימוש.md").

## Disclaimer
A pilot study tool, provided as is. AI makes mistakes: check due dates, grades and summaries against the official course sources. Academic integrity and the institution's AI policy remain the student's responsibility. Not affiliated with Anthropic, OpenAI, Google, Obsidian, Moodle, Panopto or any institution. Details: [DISCLAIMER.md](DISCLAIMER.md). Security reports: [SECURITY.md](SECURITY.md).

## License
All rights reserved; free to install and use for your own personal, non-commercial study. See [LICENSE](LICENSE).

## Third-party
The template ships three Obsidian community plugins, unmodified, under their own MIT licenses: Dataview (Michael Brenan), Homepage (novov) and Latex Suite (artisticat1). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
