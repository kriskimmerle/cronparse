#!/usr/bin/env python3
"""
cronparse - Parse, explain, and lint cron expressions
Pure Python, stdlib only
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Set, Tuple, Optional, Any
import calendar


# Special cron strings mapping
SPECIAL_CRONS = {
    '@yearly': '0 0 1 1 *',
    '@annually': '0 0 1 1 *',
    '@monthly': '0 0 1 * *',
    '@weekly': '0 0 * * 0',
    '@daily': '0 0 * * *',
    '@midnight': '0 0 * * *',
    '@hourly': '0 * * * *',
    '@reboot': None,  # Special case - can't calculate next run
}

# Month names mapping
MONTH_NAMES = {
    'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
    'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12
}

# Day names mapping (0 = Sunday, 6 = Saturday)
DAY_NAMES = {
    'SUN': 0, 'MON': 1, 'TUE': 2, 'WED': 3,
    'THU': 4, 'FRI': 5, 'SAT': 6
}

# Field ranges
FIELD_RANGES = {
    'minute': (0, 59),
    'hour': (0, 23),
    'day': (1, 31),
    'month': (1, 12),
    'weekday': (0, 7),  # 0 and 7 are both Sunday
}


class CronParseError(Exception):
    """Raised when cron expression parsing fails"""
    pass


class CronExpression:
    """Represents a parsed cron expression"""
    
    def __init__(self, expression: str):
        self.original = expression.strip()
        self.is_special = False
        self.is_reboot = False
        
        # Handle special strings
        if self.original.startswith('@'):
            if self.original.lower() == '@reboot':
                self.is_reboot = True
                self.is_special = True
                return
            
            special = SPECIAL_CRONS.get(self.original.lower())
            if special is None:
                raise CronParseError(f"Unknown special string: {self.original}")
            
            self.is_special = True
            expression = special
        
        # Parse the 5 fields
        parts = expression.split()
        if len(parts) != 5:
            raise CronParseError(f"Expected 5 fields, got {len(parts)}")
        
        self.minute = self._parse_field(parts[0], 'minute')
        self.hour = self._parse_field(parts[1], 'hour')
        self.day = self._parse_field(parts[2], 'day')
        self.month = self._parse_field(parts[3], 'month')
        self.weekday = self._parse_field(parts[4], 'weekday')
        
        # Normalize Sunday (7 -> 0)
        if 7 in self.weekday:
            self.weekday.discard(7)
            self.weekday.add(0)
    
    def _parse_field(self, field: str, field_name: str) -> Set[int]:
        """Parse a single cron field into a set of valid values"""
        min_val, max_val = FIELD_RANGES[field_name]
        result = set()
        
        # Handle wildcard
        if field == '*':
            return set(range(min_val, max_val + 1))
        
        # Handle comma-separated lists
        for part in field.split(','):
            # Handle step values (*/5 or 1-10/2)
            if '/' in part:
                range_part, step = part.split('/', 1)
                try:
                    step = int(step)
                except ValueError:
                    raise CronParseError(f"Invalid step value: {step}")
                
                if range_part == '*':
                    start, end = min_val, max_val
                elif '-' in range_part:
                    start_str, end_str = range_part.split('-', 1)
                    start = self._parse_value(start_str, field_name)
                    end = self._parse_value(end_str, field_name)
                else:
                    raise CronParseError(f"Invalid range with step: {part}")
                
                for i in range(start, end + 1, step):
                    if min_val <= i <= max_val:
                        result.add(i)
            
            # Handle ranges (1-5)
            elif '-' in part:
                start_str, end_str = part.split('-', 1)
                start = self._parse_value(start_str, field_name)
                end = self._parse_value(end_str, field_name)
                
                if start > end:
                    raise CronParseError(f"Invalid range: {start}-{end}")
                
                for i in range(start, end + 1):
                    if min_val <= i <= max_val:
                        result.add(i)
            
            # Handle single values
            else:
                value = self._parse_value(part, field_name)
                if min_val <= value <= max_val:
                    result.add(value)
                else:
                    raise CronParseError(
                        f"Value {value} out of range for {field_name} ({min_val}-{max_val})"
                    )
        
        if not result:
            raise CronParseError(f"Empty field: {field}")
        
        return result
    
    def _parse_value(self, value: str, field_name: str) -> int:
        """Parse a single value (number or name)"""
        value = value.strip().upper()
        
        # Handle month names
        if field_name == 'month' and value in MONTH_NAMES:
            return MONTH_NAMES[value]
        
        # Handle day names
        if field_name == 'weekday' and value in DAY_NAMES:
            return DAY_NAMES[value]
        
        # Parse as integer
        try:
            return int(value)
        except ValueError:
            raise CronParseError(f"Invalid value: {value}")
    
    def matches(self, dt: datetime) -> bool:
        """Check if a datetime matches this cron expression"""
        if self.is_reboot:
            return False  # @reboot only runs at boot time
        
        # Check minute, hour, month
        if dt.minute not in self.minute:
            return False
        if dt.hour not in self.hour:
            return False
        if dt.month not in self.month:
            return False
        
        # Day matching is special: day OR weekday
        # Convert Python weekday (0=Monday) to cron weekday (0=Sunday)
        cron_weekday = (dt.weekday() + 1) % 7
        day_match = dt.day in self.day
        weekday_match = cron_weekday in self.weekday
        
        # If both are wildcards, match
        min_day, max_day = FIELD_RANGES['day']
        min_wd, max_wd = FIELD_RANGES['weekday']
        both_wildcards = (
            self.day == set(range(min_day, max_day + 1)) and
            self.weekday == set(range(min_wd, max_wd + 1))
        )
        
        if both_wildcards:
            return True
        
        # If only day is wildcard, check weekday
        day_is_wildcard = self.day == set(range(min_day, max_day + 1))
        weekday_is_wildcard = self.weekday == set(range(min_wd, max_wd + 1))
        
        if day_is_wildcard and not weekday_is_wildcard:
            return weekday_match
        if weekday_is_wildcard and not day_is_wildcard:
            return day_match
        
        # Otherwise, day OR weekday (cron standard behavior)
        return day_match or weekday_match
    
    def explain(self) -> str:
        """Generate human-readable explanation"""
        if self.is_reboot:
            return "At system reboot"
        
        parts = []
        
        # Time part (minute and hour)
        time_str = self._explain_time()
        if time_str:
            parts.append(time_str)
        
        # Day part
        day_str = self._explain_day()
        if day_str:
            parts.append(day_str)
        
        # Month part
        month_str = self._explain_month()
        if month_str:
            parts.append(month_str)
        
        if not parts:
            return "Every minute"
        
        return ", ".join(parts)
    
    def _explain_time(self) -> str:
        """Explain minute and hour fields"""
        min_min, max_min = FIELD_RANGES['minute']
        min_hr, max_hr = FIELD_RANGES['hour']
        
        all_minutes = self.minute == set(range(min_min, max_min + 1))
        all_hours = self.hour == set(range(min_hr, max_hr + 1))
        
        # Every N minutes
        if all_hours and len(self.minute) < 60:
            if self.minute == {0}:
                return "At the start of every hour"
            
            # Check for step pattern
            sorted_mins = sorted(self.minute)
            if len(sorted_mins) > 1:
                step = sorted_mins[1] - sorted_mins[0]
                if all(sorted_mins[i] - sorted_mins[i-1] == step for i in range(1, len(sorted_mins))):
                    if sorted_mins[0] == 0:
                        return f"Every {step} minutes"
                    else:
                        return f"Every {step} minutes starting at minute {sorted_mins[0]}"
        
        # Specific times
        if not all_minutes and not all_hours:
            if len(self.hour) == 1 and len(self.minute) == 1:
                h = list(self.hour)[0]
                m = list(self.minute)[0]
                return f"At {h:02d}:{m:02d}"
            elif len(self.hour) == 1:
                h = list(self.hour)[0]
                mins = sorted(self.minute)
                if len(mins) <= 3:
                    min_strs = [f"{m:02d}" for m in mins]
                    return f"At {h:02d}:" + ", ".join(min_strs)
        
        # Every minute
        if all_minutes and all_hours:
            return "Every minute"
        
        # Every hour
        if all_hours and len(self.minute) == 1:
            m = list(self.minute)[0]
            return f"At minute {m} of every hour"
        
        # Generic fallback
        if len(self.hour) <= 3 and len(self.minute) <= 3:
            times = []
            for h in sorted(self.hour):
                for m in sorted(self.minute):
                    times.append(f"{h:02d}:{m:02d}")
            if len(times) <= 5:
                return "At " + ", ".join(times)
        
        return f"At {len(self.minute)} minute(s) during {len(self.hour)} hour(s)"
    
    def _explain_day(self) -> str:
        """Explain day and weekday fields"""
        min_day, max_day = FIELD_RANGES['day']
        min_wd, max_wd = FIELD_RANGES['weekday']
        
        all_days = self.day == set(range(min_day, max_day + 1))
        all_weekdays = self.weekday == set(range(min_wd, max_wd + 1))
        
        if all_days and all_weekdays:
            return ""
        
        day_names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
        
        # Weekday only
        if all_days and not all_weekdays:
            if len(self.weekday) == 1:
                wd = list(self.weekday)[0]
                return f"on {day_names[wd]}"
            
            # Check for ranges
            sorted_wd = sorted(self.weekday)
            if len(sorted_wd) > 1 and sorted_wd[-1] - sorted_wd[0] == len(sorted_wd) - 1:
                return f"on {day_names[sorted_wd[0]]} through {day_names[sorted_wd[-1]]}"
            
            if len(sorted_wd) <= 3:
                wd_names = [day_names[wd] for wd in sorted_wd]
                return f"on {', '.join(wd_names)}"
            
            return f"on {len(self.weekday)} days of the week"
        
        # Day of month only
        if not all_days and all_weekdays:
            sorted_days = sorted(self.day)
            if len(sorted_days) == 1:
                return f"on day {sorted_days[0]} of the month"
            
            if len(sorted_days) <= 3:
                day_strs = [str(d) for d in sorted_days]
                return f"on the {self._ordinal_join(sorted_days)} of the month"
            
            return f"on {len(self.day)} days of the month"
        
        # Both specified
        return f"on {len(self.day)} day(s) or {len(self.weekday)} weekday(s)"
    
    def _ordinal_join(self, days: List[int]) -> str:
        """Join day numbers with ordinal suffixes"""
        def ordinal(n):
            if 10 <= n % 100 <= 20:
                suffix = 'th'
            else:
                suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
            return f"{n}{suffix}"
        
        return " and ".join(ordinal(d) for d in days)
    
    def _explain_month(self) -> str:
        """Explain month field"""
        min_mon, max_mon = FIELD_RANGES['month']
        all_months = self.month == set(range(min_mon, max_mon + 1))
        
        if all_months:
            return ""
        
        month_names = [
            '', 'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ]
        
        sorted_months = sorted(self.month)
        if len(sorted_months) == 1:
            return f"in {month_names[sorted_months[0]]}"
        
        if len(sorted_months) <= 3:
            mon_names = [month_names[m] for m in sorted_months]
            return f"in {', '.join(mon_names)}"
        
        return f"in {len(self.month)} months"
    
    def next_runs(self, count: int = 5, start: Optional[datetime] = None) -> List[datetime]:
        """Calculate next N run times"""
        if self.is_reboot:
            return []
        
        if start is None:
            start = datetime.now().replace(second=0, microsecond=0)
        
        # Start from next minute
        current = start + timedelta(minutes=1)
        runs = []
        
        # Safety limit: don't check more than 4 years worth of minutes
        max_iterations = 4 * 365 * 24 * 60
        iterations = 0
        
        while len(runs) < count and iterations < max_iterations:
            if self.matches(current):
                runs.append(current)
            current += timedelta(minutes=1)
            iterations += 1
        
        return runs
    
    def lint(self) -> List[Dict[str, str]]:
        """Check for anti-patterns and issues"""
        issues = []
        
        if self.is_reboot:
            issues.append({
                'level': 'INFO',
                'message': '@reboot only runs at system startup'
            })
            return issues
        
        # Check for every minute
        min_min, max_min = FIELD_RANGES['minute']
        min_hr, max_hr = FIELD_RANGES['hour']
        min_day, max_day = FIELD_RANGES['day']
        min_mon, max_mon = FIELD_RANGES['month']
        min_wd, max_wd = FIELD_RANGES['weekday']
        
        all_minutes = self.minute == set(range(min_min, max_min + 1))
        all_hours = self.hour == set(range(min_hr, max_hr + 1))
        all_days = self.day == set(range(min_day, max_day + 1))
        all_months = self.month == set(range(min_mon, max_mon + 1))
        # Weekday can be 0-6 (Sunday is 0, normalized from 7)
        all_weekdays = self.weekday == set(range(0, 7))
        
        if all_minutes and all_hours and all_days and all_months and all_weekdays:
            issues.append({
                'level': 'WARN',
                'message': 'Running every minute (* * * * *) - probably too frequent'
            })
            # Don't check other patterns for every-minute case
            return issues
        
        # Check for midnight
        if (self.hour == {0} and self.minute == {0} and 
            all_days and all_weekdays and all_months):
            issues.append({
                'level': 'WARN',
                'message': 'Running at midnight (0 0 * * *) - high contention time, consider a different hour'
            })
        
        # Check for both day and weekday specified
        if not all_days and not all_weekdays:
            issues.append({
                'level': 'WARN',
                'message': 'Both day-of-month and day-of-week specified - confusing OR behavior (runs if EITHER matches)'
            })
        
        # Check for very frequent runs
        if len(self.minute) >= 30 and all_hours:
            issues.append({
                'level': 'INFO',
                'message': f'Running {len(self.minute)} times per hour - consider if this frequency is necessary'
            })
        
        # Check for suspicious day values
        if 31 in self.day and any(m in self.month for m in [2, 4, 6, 9, 11]):
            issues.append({
                'level': 'WARN',
                'message': 'Day 31 specified for month(s) with fewer days - will never run in those months'
            })
        
        if 30 in self.day and 2 in self.month:
            issues.append({
                'level': 'WARN',
                'message': 'Day 30 specified for February - will never run'
            })
        
        if 29 in self.day and 2 in self.month and all_days:
            issues.append({
                'level': 'INFO',
                'message': 'Day 29 in February - will only run in leap years'
            })
        
        return issues


def format_output(expression: CronExpression, runs: List[datetime], 
                  lint_issues: List[Dict[str, str]], output_format: str) -> str:
    """Format output based on requested format"""
    
    if output_format == 'json':
        data = {
            'expression': expression.original,
            'explanation': expression.explain() if not expression.is_reboot else "At system reboot",
            'next_runs': [dt.isoformat() for dt in runs],
            'lint_issues': lint_issues
        }
        return json.dumps(data, indent=2)
    
    # Text format
    lines = []
    
    # Expression
    lines.append(f"Expression: {expression.original}")
    lines.append("")
    
    # Explanation
    lines.append(f"Explanation: {expression.explain()}")
    lines.append("")
    
    # Next runs
    if runs:
        lines.append(f"Next {len(runs)} runs:")
        for dt in runs:
            lines.append(f"  • {dt.strftime('%Y-%m-%d %H:%M:%S %Z')} ({dt.isoformat()})")
        lines.append("")
    
    # Lint issues
    if lint_issues:
        lines.append("Lint issues:")
        for issue in lint_issues:
            level = issue['level']
            msg = issue['message']
            symbol = {'ERROR': '✗', 'WARN': '⚠', 'INFO': 'ℹ'}.get(level, '•')
            lines.append(f"  {symbol} [{level}] {msg}")
        lines.append("")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description='Parse, explain, and lint cron expressions',
        epilog='Examples:\n'
               '  cronparse "*/5 * * * *"\n'
               '  cronparse "0 2 * * MON-FRI" --next 10\n'
               '  cronparse "* * * * *" --lint\n'
               '  cronparse "0 0 1 * *" --format json',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('expression', nargs='?', help='Cron expression to parse')
    parser.add_argument('--next', type=int, default=5, metavar='N',
                        help='Number of next run times to show (default: 5)')
    parser.add_argument('--lint', action='store_true',
                        help='Show lint warnings and anti-patterns')
    parser.add_argument('--validate', action='store_true',
                        help='Validate syntax only (exit 0 if valid, 1 if invalid)')
    parser.add_argument('--format', choices=['text', 'json'], default='text',
                        help='Output format (default: text)')
    parser.add_argument('--interactive', action='store_true',
                        help='Interactive mode')
    
    args = parser.parse_args()
    
    # Interactive mode
    if args.interactive:
        print("cronparse interactive mode (Ctrl+C or 'exit' to quit)")
        print()
        while True:
            try:
                expr = input("Enter cron expression: ").strip()
                if expr.lower() in ('exit', 'quit', 'q'):
                    break
                if not expr:
                    continue
                
                try:
                    cron = CronExpression(expr)
                    runs = cron.next_runs(5)
                    lint_issues = cron.lint()
                    print(format_output(cron, runs, lint_issues, 'text'))
                except CronParseError as e:
                    print(f"✗ Error: {e}\n")
            except (KeyboardInterrupt, EOFError):
                print()
                break
        return 0
    
    # Regular mode
    if not args.expression:
        parser.print_help()
        return 1
    
    try:
        cron = CronExpression(args.expression)
        
        # Validate mode
        if args.validate:
            print(f"✓ Valid cron expression: {args.expression}")
            return 0
        
        # Calculate next runs
        runs = cron.next_runs(args.next) if not cron.is_reboot else []
        
        # Get lint issues
        lint_issues = cron.lint() if args.lint else []
        
        # Output
        output = format_output(cron, runs, lint_issues, args.format)
        print(output)
        
        return 0
    
    except CronParseError as e:
        if args.format == 'json':
            print(json.dumps({'error': str(e)}, indent=2))
        else:
            print(f"✗ Error: {e}")
        return 1
    except Exception as e:
        if args.format == 'json':
            print(json.dumps({'error': f'Unexpected error: {e}'}, indent=2))
        else:
            print(f"✗ Unexpected error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
