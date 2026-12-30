# Contributing to englog

Thank you for your interest in contributing to englog!

## Development Setup

```bash
# Clone the repository
git clone https://github.com/jmlrt/englog.git
cd englog

# Install dependencies (including dev dependencies)
uv sync

# Run tests
uv run pytest

# Run linter
uv run ruff check src/ tests/

# Format code
uv run ruff format src/ tests/
```

## Project Structure

```
englog/
├── src/englog/
│   ├── cli.py              # Typer app: start, stop, list, status, edit, version
│   ├── core/
│   │   ├── config.py       # $ENGLOG_DIR, $EDITOR handling
│   │   └── log.py          # Day/load_day (reading), start_entry/stop_entry (writing),
│   │                       # ensure_day_file (lifecycle), parse_time/format_time/Entry;
│   │                       # parsing helpers private
│   └── utils/
│       └── formatting.py   # format_duration
└── tests/
    ├── conftest.py         # Shared test fixtures
    ├── test_cli.py         # CLI: exit codes, output messages, argument handling
    ├── test_config.py
    ├── test_formatting.py
    └── test_log.py         # Core log, through its public interface
```

See `SPEC.md` for the file format and command behavior, and `GLOSSARY.md` for the domain
vocabulary (Day, Entry, Running entry, Stop line).

## Code Style

- Use [ruff](https://github.com/astral-sh/ruff) for linting and formatting
- Follow existing code patterns
- Write tests for new functionality
- Keep functions focused and small

## Testing

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test file
uv run pytest tests/test_log.py

# Run specific test
uv run pytest tests/test_log.py::TestStartEntry::test_creates_file
```

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and linting (`uv run pytest && uv run ruff check src/ tests/`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Design Principles

When contributing, keep these principles in mind:

1. **Fast capture**: Commands should be quick to type and execute
2. **Plain text**: One line per entry, greppable, fixable in any editor
3. **Convention over configuration**: Minimize config options, use sensible defaults
4. **Ephemeral by design**: Daily files are meant to be processed and discarded

## Adding New Commands

1. Add a Typer command in `src/englog/cli.py` (use `name=` with `app.command()` when the function
   name differs from the command)
2. Keep the logic in `src/englog/core/` and the CLI layer thin
3. Add tests in `tests/` (core logic in `test_log.py`, CLI behavior in `test_cli.py`)
4. Update `SPEC.md` and `CLAUDE.md`

## Questions?

Open an issue for questions or discussions about potential changes.
