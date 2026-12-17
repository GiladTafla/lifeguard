# Calendar: submission events (module calendar)

Read this when the plan has a "calendar" section. It appears only when the calendar module is on (`lg.py setup module calendar on`) and needs a calendar connector in the student's AI app (Google Calendar or Outlook) with permission to create and update events.

Every homework note with a due date in the future has one event on the student's main calendar. The marker is "lifeguard:<course>:<note file name without .md>", always included in the event description; match on the exact marker. The plan prints, for every marker it wants checked: the marker, the event title, the start and end time, and whether the note is open or submitted.

* To save work, list events once with the search text "lifeguard", from yesterday to 120 days ahead, and use that result for all markers.
* Once a day (the first run of the day) the plan asks for a full check of all markers; in the other runs it lists only the markers whose note changed.
* Open note without an event: create one. Title as printed in the plan ("הגשה: <course short name>, תרגיל <N>"), start the due time minus 30 minutes, end the due time, shown as free, reminders 2 days and 14 hours before, description "הגשה עד <HH:MM>. קובץ: <note file name without .md>. <marker>" (for a reading note: "חובה: <short list of mandatory readings with pages>. <marker>").
* Event exists but its end time differs from the due date: update its start and end (and the time in the description).
* Submitted note (status הוגש) whose event is still ahead with reminders: remove its reminders, and never add them back.
* Never delete submission events, never change anything else in them, and never touch events without a "lifeguard:" marker.
* When done: `lg.py cal ok` (after the daily full check: `lg.py cal ok --full`). Mention in the notification when an event was added or moved.
