# cronparse

Parse, explain, and lint cron expressions. Pure Python, zero dependencies.

Cron syntax is universally confusing. [crontab.guru](https://crontab.guru) exists online, but there's no good CLI tool. **cronparse** fills that gap.

## Features

- 📝 **Explain** cron expressions in plain English
- ⏰ **Calculate** next N run times
- 🔍 **Lint** for anti-patterns and common mistakes
- ✅ **Validate** syntax
- 📦 **Zero dependencies** — stdlib only
- 🎨 **Multiple output formats** — text and JSON

## Installation

```bash
# Download
curl -O https://raw.githubusercontent.com/kriskimmerle/cronparse/main/cronparse.py
chmod +x cronparse.py

# Or clone
git clone https://github.com/kriskimmerle/cronparse.git
cd cronparse
```

## Usage

### Basic Explanation
```bash
$ python3 cronparse.py "*/5 * * * *"
Expression: */5 * * * *

Explanation: Every 5 minutes, on Sunday through Saturday

Next 5 runs:
  • 2026-02-01 02:25:00  (2026-02-01T02:25:00)
  • 2026-02-01 02:30:00  (2026-02-01T02:30:00)
  • 2026-02-01 02:35:00  (2026-02-01T02:35:00)
  • 2026-02-01 02:40:00  (2026-02-01T02:40:00)
  • 2026-02-01 02:45:00  (2026-02-01T02:45:00)
```

### Show More Run Times
```bash
$ python3 cronparse.py "0 2 * * MON-FRI" --next 10
Expression: 0 2 * * MON-FRI

Explanation: At 02:00, on Monday through Friday

Next 10 runs:
  • 2026-02-02 02:00:00  (2026-02-02T02:00:00)
  • 2026-02-03 02:00:00  (2026-02-03T02:00:00)
  ...
```

### Lint for Anti-patterns
```bash
$ python3 cronparse.py "* * * * *" --lint
Expression: * * * * *

Explanation: Every minute, on Sunday through Saturday

Next 5 runs:
  • 2026-02-01 02:22:00  (2026-02-01T02:22:00)
  ...

Lint issues:
  ⚠ [WARN] Running every minute (* * * * *) - probably too frequent
```

### Validate Syntax
```bash
$ python3 cronparse.py --validate "0 25 * * *"
✗ Error: Value 25 out of range for hour (0-23)

$ echo $?
1
```

### JSON Output
```bash
$ python3 cronparse.py "0 0 1 * *" --format json
{
  "expression": "0 0 1 * *",
  "explanation": "At 00:00, on 1 day(s) or 7 weekday(s)",
  "next_runs": [
    "2026-02-02T00:00:00",
    "2026-02-03T00:00:00",
    ...
  ],
  "lint_issues": []
}
```

### Interactive Mode
```bash
$ python3 cronparse.py --interactive
cronparse interactive mode (Ctrl+C or 'exit' to quit)

Enter cron expression: */15 * * * *
Expression: */15 * * * *

Explanation: Every 15 minutes, on Sunday through Saturday
...

Enter cron expression: exit
```

## Supported Syntax

### Standard 5-field Format
```
minute hour day-of-month month day-of-week
```

### Field Values
- **Wildcards**: `*` (any value)
- **Lists**: `1,3,5` (multiple values)
- **Ranges**: `1-5` (inclusive range)
- **Steps**: `*/5` (every 5th value), `1-10/2` (every 2nd value in range)
- **Month names**: `JAN`, `FEB`, `MAR`, etc.
- **Day names**: `MON`, `TUE`, `WED`, etc.

### Special Strings
- `@yearly` / `@annually` → `0 0 1 1 *`
- `@monthly` → `0 0 1 * *`
- `@weekly` → `0 0 * * 0`
- `@daily` / `@midnight` → `0 0 * * *`
- `@hourly` → `0 * * * *`
- `@reboot` → runs at system boot (no next runs calculated)

## Lint Checks

cronparse warns about common anti-patterns:

- ⚠ **WARN**: Running every minute (`* * * * *`) — probably too frequent
- ⚠ **WARN**: Running at midnight (`0 0 * * *`) — high contention time
- ⚠ **WARN**: Both day-of-month and day-of-week specified — confusing OR behavior
- ⚠ **WARN**: Day 31 for months with fewer days — will never run
- ⚠ **WARN**: Day 30 for February — will never run
- ℹ **INFO**: Day 29 for February — only runs in leap years
- ℹ **INFO**: Very frequent runs — consider if necessary

## Examples

```bash
# Every 5 minutes
cronparse "*/5 * * * *"

# Daily at 2 AM on weekdays
cronparse "0 2 * * MON-FRI"

# First day of every month
cronparse "0 0 1 * *"

# Every 15 minutes during business hours
cronparse "*/15 9-17 * * *"

# Twice daily
cronparse "0 8,20 * * *"

# First Monday of every month (approximation)
cronparse "0 0 1-7 * MON"

# Special strings
cronparse "@daily"
cronparse "@hourly"
cronparse "@reboot"
```

## Why cronparse?

- **No internet required** — works offline
- **Fast** — instant parsing and calculation
- **Educational** — learn cron syntax by seeing explanations
- **CI-friendly** — validate cron expressions in automated tests
- **Portable** — single Python file, no dependencies

## Technical Details

- **Pure Python 3** — uses only stdlib (`datetime`, `argparse`, `json`)
- **Accurate** — handles edge cases like leap years, month lengths, weekday/day-of-month OR logic
- **Efficient** — iterates through time to find matches (safety limit: 4 years)
- **Well-tested** — comprehensive test suite included

## Contributing

Bug reports and pull requests welcome! This is a single-file tool, so contributions should maintain that simplicity.

## License

MIT License — see [LICENSE](LICENSE)

## Credits

Created by [Kris Kimmerle](https://github.com/kriskimmerle)

Inspired by [crontab.guru](https://crontab.guru) but designed for the command line.
