# LifeGuard sync prompt

Use the text below as the prompt of a scheduled task that runs in the LifeGuard folder.

    Run one LifeGuard sync in this folder.
    1. Run: python3 .lifeguard/lg.py gate "LifeGuard sync"   (on Windows: py .lifeguard/lg.py gate "LifeGuard sync")
    2. If it prints GATE IDLE or GATE BUSY, stop and reply with one short line.
    3. Otherwise read AGENTS.md and .lifeguard/RUNBOOK.md and follow the RUNBOOK from step 2 to the end.
    4. Write the final message in the language of the settings (lg.py setup show).

Suggested times: 3 runs a day, for example 08:00, 14:00 and 21:00. A run with nothing to do ends within a minute and uses very little of the plan; a run that summarizes a lecture takes 10 to 20 minutes. Add a run right after a class that usually has slides, if the plan allows it.

The task runs only while the computer is awake and the AI app is open, and it must be set to work in this folder with permission to run commands and edit files here.
