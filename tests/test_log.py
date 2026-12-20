"""Tests for the daily time log, through its public interface: load_day, start/stop, ensure_day_file."""

from datetime import date

import pytest

from englog.core.log import (
    Entry,
    ensure_day_file,
    format_time,
    load_day,
    parse_time,
    start_entry,
    stop_entry,
)

DAY = date(2026, 10, 1)


@pytest.fixture
def day_file(temp_englog_dir):
    """Path of DAY's file, per the SPEC'd YYYY-MM-DD.txt convention."""
    return temp_englog_dir / "2026-10-01.txt"


class TestParseTime:
    @pytest.mark.parametrize(
        ("text", "minutes"),
        [("00:00", 0), ("09:05", 545), ("9:05", 545), ("23:59", 1439)],
    )
    def test_valid(self, text, minutes):
        assert parse_time(text) == minutes

    @pytest.mark.parametrize(
        "text",
        ["", "9", "24:00", "09:60", "09:5", "ab:cd", "09:30:00", "000:00", "0009:30", "٠٩:٣٠"],
    )
    def test_invalid(self, text):
        with pytest.raises(ValueError, match="Invalid time"):
            parse_time(text)

    def test_format_round_trip(self):
        assert format_time(parse_time("9:05")) == "09:05"


class TestLoadDay:
    def test_missing_file_is_an_empty_day(self, temp_englog_dir):
        day = load_day(DAY)
        assert day.entries == []
        assert day.running is None
        assert day.total(now=600) == 0
        assert day.path == temp_englog_dir / "2026-10-01.txt"

    def test_parses_entries_and_stop(self, day_file):
        day_file.write_text("09:00 day prep, check notifs\n09:30 stop\n")
        day = load_day(DAY)
        assert day.entries == [Entry(540, 570, "day prep, check notifs")]
        assert day.running is None

    def test_ignores_blank_lines(self, day_file):
        day_file.write_text("\n09:00 a\n\n")
        day = load_day(DAY)
        assert day.entries == [Entry(540, None, "a")]
        assert day.running == Entry(540, None, "a")

    def test_equal_times_are_allowed(self, day_file):
        day_file.write_text("09:00 a\n09:00 b\n")
        assert len(load_day(DAY).entries) == 2

    def test_entry_ends_at_next_line(self, day_file):
        day_file.write_text("09:00 a\n09:30 b\n10:00 stop\n")
        assert load_day(DAY).entries == [Entry(540, 570, "a"), Entry(570, 600, "b")]

    def test_stop_leaves_a_gap(self, day_file):
        day_file.write_text("09:00 a\n10:00 stop\n11:00 b\n")
        day = load_day(DAY)
        assert day.entries == [Entry(540, 600, "a"), Entry(660, None, "b")]
        assert day.running == Entry(660, None, "b")

    def test_last_entry_is_running(self, day_file):
        day_file.write_text("09:00 a\n")
        assert load_day(DAY).running == Entry(540, None, "a")

    def test_nothing_running_after_stop(self, day_file):
        day_file.write_text("09:00 a\n10:00 stop\n")
        assert load_day(DAY).running is None

    def test_empty_file(self, day_file):
        day_file.write_text("")
        day = load_day(DAY)
        assert day.entries == []
        assert day.running is None

    def test_total_sums_durations(self, day_file):
        day_file.write_text("09:00 a\n10:00 stop\n11:00 b\n")
        # a runs 09:00-10:00 (60m); b is running, 11:00 to now=11:40 (40m)
        assert load_day(DAY).total(now=700) == 100

    def test_running_entry_uses_now_in_total(self, day_file):
        day_file.write_text("09:00 a\n")
        assert load_day(DAY).total(now=600) == 60

    def test_missing_title(self, day_file):
        day_file.write_text("09:00\n")
        with pytest.raises(ValueError, match=r"2026-10-01\.txt:1: missing title"):
            load_day(DAY)

    def test_bad_time_reports_location(self, day_file):
        day_file.write_text("09:00 a\nlunch b\n")
        with pytest.raises(ValueError, match=r"2026-10-01\.txt:2: Invalid time"):
            load_day(DAY)

    def test_out_of_order(self, day_file):
        day_file.write_text("10:00 a\n09:00 b\n")
        with pytest.raises(
            ValueError, match=r"2026-10-01\.txt:2: .* earlier than the previous line"
        ):
            load_day(DAY)

    def test_leading_stop(self, day_file):
        day_file.write_text("09:00 stop\n")
        with pytest.raises(ValueError, match=r"2026-10-01\.txt:1: stop without a running entry"):
            load_day(DAY)

    def test_double_stop(self, day_file):
        day_file.write_text("09:00 a\n10:00 stop\n11:00 stop\n")
        with pytest.raises(ValueError, match=r"2026-10-01\.txt:3: stop without a running entry"):
            load_day(DAY)


class TestEnsureDayFile:
    def test_creates_file_and_returns_path(self, temp_englog_dir):
        path = ensure_day_file(DAY)
        assert path == temp_englog_dir / "2026-10-01.txt"
        assert path.exists()

    def test_creates_missing_parents(self, temp_englog_dir, monkeypatch):
        nested = temp_englog_dir / "nested" / "deep"
        monkeypatch.setenv("ENGLOG_DIR", str(nested))
        path = ensure_day_file(DAY)
        assert path == nested / "2026-10-01.txt"
        assert path.exists()

    def test_existing_file_is_untouched(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        ensure_day_file(DAY)
        assert day_file.read_text() == "09:00 a\n"


class TestEntryMinutes:
    def test_finished(self):
        assert Entry(540, 600, "a").minutes(now=1000) == 60

    def test_running_uses_now(self):
        assert Entry(540, None, "a").minutes(now=600) == 60

    def test_never_negative(self):
        assert Entry(600, None, "a").minutes(now=540) == 0


class TestStartEntry:
    def test_creates_file(self, day_file):
        assert start_entry(DAY, "day prep", at=540, now=540) is None
        assert day_file.read_text() == "09:00 day prep\n"

    def test_ends_running_entry(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        ended = start_entry(DAY, "b", at=600, now=600)
        assert ended == Entry(540, 600, "a")
        assert day_file.read_text() == "09:00 a\n10:00 b\n"

    def test_after_stop_ends_nothing(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        stop_entry(DAY, at=600, now=600)
        assert start_entry(DAY, "b", at=660, now=660) is None

    def test_appends_after_hand_edit_without_trailing_newline(self, day_file):
        day_file.write_text("09:00 a")
        start_entry(DAY, "b", at=600, now=600)
        assert day_file.read_text() == "09:00 a\n10:00 b\n"

    def test_past_start_time_allowed(self, day_file):
        start_entry(DAY, "a", at=540, now=700)
        assert day_file.read_text() == "09:00 a\n"

    def test_future_time_rejected(self, day_file):
        with pytest.raises(ValueError, match="in the future"):
            start_entry(DAY, "a", at=700, now=600)
        assert not day_file.exists()

    def test_earlier_than_last_line_rejected(self, day_file):
        start_entry(DAY, "a", at=600, now=600)
        with pytest.raises(ValueError, match="earlier than the last line"):
            start_entry(DAY, "b", at=540, now=700)
        assert day_file.read_text() == "10:00 a\n"

    @pytest.mark.parametrize("title", ["", "   ", "stop", " stop ", "a\nb", "a\rb"])
    def test_invalid_title_rejected(self, day_file, title):
        with pytest.raises(ValueError):
            start_entry(DAY, title, at=540, now=540)
        assert not day_file.exists()

    def test_title_is_stripped_before_writing(self, day_file):
        start_entry(DAY, "  day prep  ", at=540, now=540)
        assert day_file.read_text() == "09:00 day prep\n"

    def test_malformed_file_is_not_modified(self, day_file):
        day_file.write_text("10:00 a\n09:00 b\n")
        with pytest.raises(ValueError, match="earlier than the previous line"):
            start_entry(DAY, "c", at=700, now=700)
        assert day_file.read_text() == "10:00 a\n09:00 b\n"


class TestStopEntry:
    def test_returns_ended_entry(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        assert stop_entry(DAY, at=600, now=600) == Entry(540, 600, "a")
        assert day_file.read_text() == "09:00 a\n10:00 stop\n"

    def test_no_running_entry(self, day_file):
        with pytest.raises(ValueError, match="No running entry"):
            stop_entry(DAY, at=600, now=600)
        assert not day_file.exists()

    def test_already_stopped(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        stop_entry(DAY, at=600, now=600)
        with pytest.raises(ValueError, match="No running entry"):
            stop_entry(DAY, at=620, now=620)

    def test_future_time_rejected(self, day_file):
        start_entry(DAY, "a", at=540, now=540)
        with pytest.raises(ValueError, match="in the future"):
            stop_entry(DAY, at=700, now=600)
        assert day_file.read_text() == "09:00 a\n"
