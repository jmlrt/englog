"""Daily time log.

A day is a `YYYY-MM-DD.txt` file with one `HH:MM title` line per entry. An entry ends when the
next line starts; `HH:MM stop` ends the running entry without starting another. Durations are
never stored, only computed.

Public interface: `Day`/`load_day` for reading, `start_entry`/`stop_entry` for writing,
`ensure_day_file` for the file lifecycle, `parse_time`/`format_time` for HH:MM text, `Entry`
for entry data. Everything else is implementation.
"""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from englog.core.config import get_englog_dir

STOP = "stop"
_TIME_RE = re.compile(r"([0-9]{1,2}):([0-9]{2})")  # ASCII digits only


@dataclass(frozen=True)
class _Line:
    minute: int  # minutes since midnight
    title: str  # STOP marks the end of the running entry


@dataclass(frozen=True)
class Entry:
    start: int
    end: int | None  # None while running
    title: str

    def minutes(self, now: int) -> int:
        end = now if self.end is None else self.end
        return max(0, end - self.start)


@dataclass(frozen=True)
class Day:
    """A day, loaded from its file: its entries, its running entry, its path."""

    path: Path
    entries: list[Entry]
    running: Entry | None

    def total(self, now: int) -> int:
        return sum(entry.minutes(now) for entry in self.entries)


def parse_time(text: str) -> int:
    """Parse HH:MM (or H:MM) into minutes since midnight."""
    match = _TIME_RE.fullmatch(text)
    if match is None or int(match[1]) > 23 or int(match[2]) > 59:
        raise ValueError(f"Invalid time '{text}', expected HH:MM")
    return int(match[1]) * 60 + int(match[2])


def format_time(minute: int) -> str:
    hours, minutes = divmod(minute, 60)
    return f"{hours:02d}:{minutes:02d}"


def _get_log_path(day: date) -> Path:
    return get_englog_dir() / f"{day.isoformat()}.txt"


def _parse_lines(text: str, source: str) -> list[_Line]:
    """Parse a daily file, failing on malformed, out-of-order or dangling-stop lines."""
    lines: list[_Line] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        time_text, _, title = raw.strip().partition(" ")
        try:
            minute = parse_time(time_text)
        except ValueError as error:
            raise ValueError(f"{source}:{number}: {error}") from error
        title = title.strip()
        if not title:
            raise ValueError(f"{source}:{number}: missing title after {time_text}")
        if lines and minute < lines[-1].minute:
            raise ValueError(f"{source}:{number}: {time_text} is earlier than the previous line")
        if title == STOP and (not lines or lines[-1].title == STOP):
            raise ValueError(f"{source}:{number}: stop without a running entry")
        lines.append(_Line(minute, title))
    return lines


def _read_lines(day: date) -> list[_Line]:
    path = _get_log_path(day)
    if not path.exists():
        return []
    return _parse_lines(path.read_text(), str(path))


def _build_entries(lines: list[_Line]) -> list[Entry]:
    """Turn lines into entries; each ends at the next line, the last one stays running."""
    entries = []
    for index, line in enumerate(lines):
        if line.title == STOP:
            continue
        end = lines[index + 1].minute if index + 1 < len(lines) else None
        entries.append(Entry(line.minute, end, line.title))
    return entries


def _find_running(entries: list[Entry]) -> Entry | None:
    return entries[-1] if entries and entries[-1].end is None else None


def load_day(day: date) -> Day:
    """Load a day file; a missing file is an empty day."""
    entries = _build_entries(_read_lines(day))
    return Day(_get_log_path(day), entries, _find_running(entries))


def ensure_day_file(day: date) -> Path:
    """Create the day file (and its parents) if missing; return its path."""
    path = _get_log_path(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def _check_time(lines: list[_Line], at: int, now: int) -> None:
    if at > now:
        raise ValueError(f"{format_time(at)} is in the future")
    if lines and at < lines[-1].minute:
        raise ValueError(
            f"{format_time(at)} is earlier than the last line ({format_time(lines[-1].minute)}); "
            "use 'englog edit' to insert it"
        )


def _append(day: date, line: _Line) -> None:
    path = _get_log_path(day)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text() if path.exists() else ""
    if text and not text.endswith("\n"):
        text += "\n"
    path.write_text(f"{text}{format_time(line.minute)} {line.title}\n")


def start_entry(day: date, title: str, at: int, now: int) -> Entry | None:
    """Append a start line; return the entry it ended, if one was running."""
    title = title.strip()
    if not title:
        raise ValueError("Title cannot be empty")
    if title == STOP:
        raise ValueError(f"'{STOP}' is reserved, use 'englog stop'")
    if "\n" in title or "\r" in title:
        raise ValueError("Title cannot contain a newline")
    lines = _read_lines(day)
    _check_time(lines, at, now)
    running = _find_running(_build_entries(lines))
    _append(day, _Line(at, title))
    return Entry(running.start, at, running.title) if running else None


def stop_entry(day: date, at: int, now: int) -> Entry:
    """Append a stop line and return the entry it ended."""
    lines = _read_lines(day)
    running = _find_running(_build_entries(lines))
    if running is None:
        raise ValueError("No running entry")
    _check_time(lines, at, now)
    _append(day, _Line(at, STOP))
    return Entry(running.start, at, running.title)
