# Dashboard: the day's schedule and the "דורש טיפול" board

Read this when the plan has a "timetable" section, or when you change how alerts reach the dashboard.

The top of "Homework Dashboard.md" has two sections that only read files lg.py writes; nobody edits the dashboard for them:
* "היום" reads ".lifeguard/schedule.json". `lg.py finish` rebuilds it every run from ".lifeguard/timetable.json" (timetable module) and the folder: for each class it finds the lecture, the topic and links (slides, summary, previous summary, recitation material, the reading note due that day, the course hub). Without the timetable module the section shows the day's deadlines only.
* "דורש טיפול" reads ".lifeguard/alerts.json" (written by lg.py) and ".lifeguard/alerts_done.json" (written by the dashboard when the student ticks an item). Never edit either file yourself; use `lg.py alert ...`. Replies under an item are handled as ".lifeguard/runbook/replies.md" says.

## Timetable step (module timetable, once a day)

When the plan has a "timetable" section (the first run of each day), the student's class timetable is on a calendar your app can read (its id is "timetable_calendar" in config.json):
1. Use your app's calendar connector (Google Calendar or Outlook) to list the events of that calendar from today 00:00 to today plus 8 days, ordered by start time.
2. Pipe one line per event into the command the plan prints, in this form: `start|end|summary|type|location`, where start is the event's start (YYYY-MM-DDTHH:MM, local), end its end time (HH:MM), summary the event title as is, type the kind of meeting if the description gives it (שיעור, תרגול, ...), location as is. Include every event.
3. The command saves the events and rebuilds the schedule. If the calendar call fails twice, skip the step and mention it in the run note; the dashboard keeps the last schedule.

## Alerts

* Every key whose prefix is an action (due2, overdue, nodue, needfull, hubfail, inbox, ask, nosum, dupsum) becomes an alert. Info keys (sum, sumupd, sumread, new, newread, grade, submitted, todelete) never do.
* `lg.py finish` adds the folder items by itself (deadlines within 2 days or overdue, missing due dates, full lecture versions to download, a failed hub build) and closes alerts that were handled: the note was submitted or hidden, the file arrived, the due date was added, the Inbox file was filed.
* For the items of your own steps, give the line the student should see after the key, and optionally the path to open, on the stdin of `lg.py finish` and `lg.py end`: `key || <one line, the same wording as in the notification> || <path from the folder root>`.
* A family of keys is one alert (due2 and overdue of the same note, the daily needfull keys), so repeats never pile up. An item the student ticked never comes back.
* In a chat session, when the student says an item is handled: `lg.py alert` lists the open ones, `lg.py alert done "<id>"` closes one, `lg.py alert undo "<id>"` reopens it.
