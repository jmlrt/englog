"""Main CLI entry point for englog."""

import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime

import typer

from englog import __version__
from englog.core.config import get_editor
from englog.core.log import (
    ensure_day_file,
    format_time,
    load_day,
    parse_time,
    start_entry,
    stop_entry,
)
from englog.utils.formatting import format_duration

app = typer.Typer(
    help="Minimalist time log for engineering workdays.",
    no_args_is_help=True,
)


def _now() -> tuple[date, int]:
    now = datetime.now()
    return now.date(), now.hour * 60 + now.minute


@contextmanager
def _exit_on_error() -> Iterator[None]:
    try:
        yield
    except ValueError as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1)


@app.command(context_settings={"allow_interspersed_args": False})
def start(
    title: list[str] = typer.Argument(..., help="Entry title, no quotes needed"),
    at: str | None = typer.Option(None, "--at", help="Start time HH:MM (default: now)"),
) -> None:
    """Start an entry, ending the running one: start [--at HH:MM] TITLE..."""
    day, now = _now()
    text = " ".join(title).strip()
    with _exit_on_error():
        stopped = start_entry(day, text, parse_time(at) if at else now, now)
    if stopped:
        typer.echo(
            f"Stopped: {stopped.title} ({format_duration(stopped.minutes(now))}), Started: {text}"
        )
    else:
        typer.echo(f"Started: {text}")


@app.command()
def stop(
    at: str | None = typer.Option(None, "--at", help="Stop time HH:MM (default: now)"),
) -> None:
    """Stop the running entry."""
    day, now = _now()
    with _exit_on_error():
        stopped = stop_entry(day, parse_time(at) if at else now, now)
    typer.echo(f"Stopped: {stopped.title} ({format_duration(stopped.minutes(now))})")


@app.command(name="list")
def list_cmd() -> None:
    """List today's entries with durations."""
    day, now = _now()
    with _exit_on_error():
        today = load_day(day)
    if not today.entries:
        typer.echo("No entries today")
        return
    for entry in today.entries:
        end = "now" if entry.end is None else format_time(entry.end)
        typer.echo(
            f"{format_time(entry.start)}-{end} {entry.title} "
            f"({format_duration(entry.minutes(now))})"
        )
    typer.echo("")
    typer.echo(f"Total: {format_duration(today.total(now))}")


@app.command()
def status() -> None:
    """Show the running entry and today's total."""
    day, now = _now()
    with _exit_on_error():
        today = load_day(day)
    running = today.running
    if running:
        typer.echo(
            f"Running: {running.title} "
            f"(since {format_time(running.start)}, {format_duration(running.minutes(now))})"
        )
    else:
        typer.echo("Running: none")
    typer.echo(f"Time Today: {format_duration(today.total(now))}")


@app.command()
def edit() -> None:
    """Open today's file in $EDITOR."""
    day, _ = _now()
    with _exit_on_error():
        editor = get_editor()
        path = ensure_day_file(day)
        try:
            subprocess.run([editor, str(path)])
        except OSError as error:
            raise ValueError(f"cannot run editor '{editor}': {error.strerror or error}") from error


@app.command()
def version() -> None:
    """Show version."""
    typer.echo(f"englog {__version__}")


if __name__ == "__main__":
    app()
