# Contributing to cronparse

Thanks for your interest in contributing!

## Quick Start

1. Fork the repo
2. Clone your fork: `git clone https://github.com/YOUR-USERNAME/cronparse`
3. Install: `pip install -e .`
4. Install dev dependencies: `pip install pytest`
5. Make changes
6. Run tests: `pytest test_cronparse.py -v`
7. Push and open a PR

## What to Contribute

- Support for non-standard cron formats (quartz, systemd timers, etc.)
- Human-readable explanations for complex schedules
- Next run time calculation improvements
- Schedule conflict detection
- Visual timeline generation
- Additional validation rules

## Code Style

- Python 3.7+ compatible
- Keep dependencies minimal
- Clear variable names
- Comprehensive test coverage

## Testing

All changes should include tests:
- Add test cases to `test_cronparse.py`
- Ensure all existing tests pass: `pytest test_cronparse.py -v`
- Test edge cases (Feb 29, DST transitions, etc.)
- Test invalid input handling

## Reporting Issues

Open an issue with:
- The cron expression you're testing
- Expected vs. actual behavior
- Your Python version

## Ideas for Contributions

- Cron expression builder/wizard
- Integration with task schedulers (systemd, launchd, Windows Task Scheduler)
- Validation for specific cron implementations (vixie-cron, cronie, etc.)
- Calendar export (iCal format)
- Timezone handling improvements
- Web interface or GUI

## Running Tests

```bash
# Run all tests
pytest test_cronparse.py -v

# Run specific test
pytest test_cronparse.py::test_function_name -v

# Run with coverage
pip install pytest-cov
pytest test_cronparse.py --cov=cronparse --cov-report=html
```

## License

By contributing, you agree your contributions will be licensed under MIT.
