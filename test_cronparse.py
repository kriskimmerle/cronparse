#!/usr/bin/env python3
"""Tests for cronparse"""

import unittest
from datetime import datetime
from cronparse import CronExpression, CronParseError


class TestCronParsing(unittest.TestCase):
    """Test cron expression parsing"""
    
    def test_simple_wildcards(self):
        """Test wildcard parsing"""
        cron = CronExpression("* * * * *")
        self.assertEqual(len(cron.minute), 60)
        self.assertEqual(len(cron.hour), 24)
        self.assertEqual(len(cron.day), 31)
        self.assertEqual(len(cron.month), 12)
    
    def test_specific_values(self):
        """Test specific value parsing"""
        cron = CronExpression("30 8 15 6 1")
        self.assertEqual(cron.minute, {30})
        self.assertEqual(cron.hour, {8})
        self.assertEqual(cron.day, {15})
        self.assertEqual(cron.month, {6})
        self.assertIn(1, cron.weekday)
    
    def test_ranges(self):
        """Test range parsing"""
        cron = CronExpression("0 9-17 * * 1-5")
        self.assertEqual(cron.minute, {0})
        self.assertEqual(cron.hour, {9, 10, 11, 12, 13, 14, 15, 16, 17})
        self.assertIn(1, cron.weekday)
        self.assertIn(5, cron.weekday)
    
    def test_lists(self):
        """Test comma-separated lists"""
        cron = CronExpression("0,30 8,12,18 * * *")
        self.assertEqual(cron.minute, {0, 30})
        self.assertEqual(cron.hour, {8, 12, 18})
    
    def test_steps(self):
        """Test step values"""
        cron = CronExpression("*/5 * * * *")
        self.assertEqual(cron.minute, {0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55})
        
        cron2 = CronExpression("0 */6 * * *")
        self.assertEqual(cron2.hour, {0, 6, 12, 18})
    
    def test_month_names(self):
        """Test month name parsing"""
        cron = CronExpression("0 0 1 JAN,JUN,DEC *")
        self.assertEqual(cron.month, {1, 6, 12})
    
    def test_day_names(self):
        """Test day name parsing"""
        cron = CronExpression("0 0 * * MON-FRI")
        self.assertEqual(cron.weekday, {1, 2, 3, 4, 5})
    
    def test_special_strings(self):
        """Test special cron strings"""
        yearly = CronExpression("@yearly")
        self.assertEqual(yearly.minute, {0})
        self.assertEqual(yearly.hour, {0})
        self.assertEqual(yearly.day, {1})
        self.assertEqual(yearly.month, {1})
        
        daily = CronExpression("@daily")
        self.assertEqual(daily.minute, {0})
        self.assertEqual(daily.hour, {0})
        
        hourly = CronExpression("@hourly")
        self.assertEqual(hourly.minute, {0})
    
    def test_reboot(self):
        """Test @reboot special case"""
        cron = CronExpression("@reboot")
        self.assertTrue(cron.is_reboot)
        self.assertEqual(cron.next_runs(), [])
    
    def test_invalid_field_count(self):
        """Test error on wrong number of fields"""
        with self.assertRaises(CronParseError):
            CronExpression("* * *")
        
        with self.assertRaises(CronParseError):
            CronExpression("* * * * * *")
    
    def test_invalid_range(self):
        """Test error on invalid range"""
        with self.assertRaises(CronParseError):
            CronExpression("0 25 * * *")  # hour > 23
    
    def test_sunday_normalization(self):
        """Test that both 0 and 7 represent Sunday"""
        cron1 = CronExpression("0 0 * * 0")
        cron2 = CronExpression("0 0 * * 7")
        self.assertEqual(cron1.weekday, cron2.weekday)
        self.assertIn(0, cron1.weekday)


class TestCronMatching(unittest.TestCase):
    """Test datetime matching against cron expressions"""
    
    def test_exact_match(self):
        """Test exact time matching"""
        cron = CronExpression("30 8 15 6 *")
        dt = datetime(2025, 6, 15, 8, 30)
        self.assertTrue(cron.matches(dt))
        
        dt_wrong = datetime(2025, 6, 15, 8, 31)
        self.assertFalse(cron.matches(dt_wrong))
    
    def test_wildcard_match(self):
        """Test wildcard matching"""
        cron = CronExpression("* * * * *")
        dt = datetime(2025, 1, 1, 0, 0)
        self.assertTrue(cron.matches(dt))
    
    def test_weekday_match(self):
        """Test weekday matching (Monday = 2025-02-03)"""
        cron = CronExpression("0 9 * * MON")
        monday = datetime(2025, 2, 3, 9, 0)  # Monday
        tuesday = datetime(2025, 2, 4, 9, 0)  # Tuesday
        
        self.assertTrue(cron.matches(monday))
        self.assertFalse(cron.matches(tuesday))


class TestExplanation(unittest.TestCase):
    """Test human-readable explanations"""
    
    def test_every_5_minutes(self):
        """Test every 5 minutes explanation"""
        cron = CronExpression("*/5 * * * *")
        explanation = cron.explain()
        self.assertIn("Every 5 minutes", explanation)
    
    def test_specific_time(self):
        """Test specific time explanation"""
        cron = CronExpression("30 8 * * *")
        explanation = cron.explain()
        self.assertIn("08:30", explanation)
    
    def test_weekday_range(self):
        """Test weekday range explanation"""
        cron = CronExpression("0 9 * * MON-FRI")
        explanation = cron.explain()
        self.assertIn("Monday", explanation)
        self.assertIn("Friday", explanation)
    
    def test_reboot(self):
        """Test @reboot explanation"""
        cron = CronExpression("@reboot")
        explanation = cron.explain()
        self.assertEqual(explanation, "At system reboot")


class TestNextRuns(unittest.TestCase):
    """Test next run time calculation"""
    
    def test_next_runs_count(self):
        """Test that we get the requested number of runs"""
        cron = CronExpression("0 12 * * *")
        start = datetime(2025, 1, 1, 0, 0)
        runs = cron.next_runs(5, start)
        self.assertEqual(len(runs), 5)
    
    def test_next_runs_order(self):
        """Test that runs are in chronological order"""
        cron = CronExpression("*/15 * * * *")
        start = datetime(2025, 1, 1, 0, 0)
        runs = cron.next_runs(10, start)
        
        for i in range(1, len(runs)):
            self.assertGreater(runs[i], runs[i-1])
    
    def test_hourly_runs(self):
        """Test hourly cron"""
        cron = CronExpression("0 * * * *")
        start = datetime(2025, 1, 1, 0, 0)
        runs = cron.next_runs(3, start)
        
        # Should be 01:00, 02:00, 03:00
        self.assertEqual(runs[0].hour, 1)
        self.assertEqual(runs[1].hour, 2)
        self.assertEqual(runs[2].hour, 3)


class TestLinting(unittest.TestCase):
    """Test linting functionality"""
    
    def test_every_minute_warning(self):
        """Test warning for every minute"""
        cron = CronExpression("* * * * *")
        issues = cron.lint()
        self.assertTrue(any('every minute' in issue['message'].lower() for issue in issues))
    
    def test_midnight_warning(self):
        """Test warning for midnight runs"""
        cron = CronExpression("0 0 * * *")
        issues = cron.lint()
        self.assertTrue(any('midnight' in issue['message'].lower() for issue in issues))
    
    def test_day_and_weekday_warning(self):
        """Test warning when both day and weekday specified"""
        cron = CronExpression("0 0 15 * MON")
        issues = cron.lint()
        self.assertTrue(any('day-of-month and day-of-week' in issue['message'].lower() for issue in issues))
    
    def test_invalid_day_for_month(self):
        """Test warning for invalid day/month combinations"""
        cron = CronExpression("0 0 31 2 *")  # Feb 31
        issues = cron.lint()
        # Should warn about day 31 in February
        self.assertTrue(len(issues) > 0)


if __name__ == '__main__':
    unittest.main()
