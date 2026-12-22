# englog

Minimalist CLI to log a workday as time entries in a plain text file. Single context: the daily time log.

## Language

**Day**:
A day's log: one `YYYY-MM-DD.txt` file per day. Entries don't cross midnight — a new day is a new file.
_Avoid_: log, journal

**Entry**:
A titled block of time, running from its line to the next line. Durations are computed, never stored.
_Avoid_: task, activity

**Running entry**:
The day's last entry, the one with no end yet; its duration runs to now.
_Avoid_: current entry, active entry

**Stop line**:
An `HH:MM stop` line. Ends the running entry without starting another, so entries after it leave a gap.
_Avoid_: break, pause
