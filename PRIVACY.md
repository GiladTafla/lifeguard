# Privacy

LifeGuard is software that runs on your own computer, inside one folder. It has no server, no user account, no analytics and no telemetry. The author of LifeGuard never sees your files. The Hebrew version of this page ships inside the folder as "פרטיות ותנאי שימוש.md".

## Who sees your files
- **The AI app you choose** (Claude, ChatGPT, Gemini or another) reads the files while it works on the folder, under that app's own terms and privacy policy. Check its settings for whether your chats are used to train models.
- **LifeGuard itself** only downloads: the installer and updates from Google Drive, Python packages from PyPI, and a public release page that `lg.py update` reads. Nothing about you is sent anywhere.
- **Optional modules you turn on:** the calendar module works through your AI app's calendar connection. The course site and lecture recording modules work in your own browser, in your own signed-in session. LifeGuard never stores passwords, and recording transcripts are never saved in the folder.

## What not to keep in the folder
- ID numbers, passwords, card or bank details. LifeGuard never asks for them.
- Personal information about other students, patients or anyone who has not agreed to it.

## Course material
Slides, sheets and recordings belong to the institution and the lecturers and are for your personal study. Do not share the folder, publish summaries built from it, or push it to a public repository without checking copyright and the course policy.

## Deleting
Delete the folder and the backups folder `~/.lifeguard-backups`. Whatever the AI app already received is deleted under that app's policy.

## For contributors
This repository holds the engine and an empty template only. Never commit a real study folder, `config.json`, state files, API keys or tokens (see `.gitignore`). LifeGuard needs no API keys: it runs inside the AI app the student already uses.
