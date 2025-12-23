"""
Tests for time window parsing and computation utilities.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import TimeWindow
from metricforge.utils.time_window import (
    TimeWindowParser,
    TimeWindowCalculator,
    CalendarWindow,
)


def test_parse_duration_windows():
    """Test parsing duration-based windows."""
    parser = TimeWindowParser()
    
    # Test various duration formats
    window1 = parser.parse("7d")
    assert window1.value == 7
    assert window1.unit == "d"
    
    window2 = parser.parse("30d")
    assert window2.value == 30
    assert window2.unit == "d"
    
    window3 = parser.parse("24h")
    assert window3.value == 24
    assert window3.unit == "h"
    
    window4 = parser.parse("2w")
    assert window4.value == 2
    assert window4.unit == "w"
    
    window5 = parser.parse("1M")
    assert window5.value == 1
    assert window5.unit == "M"
    
    print("✓ Duration window parsing works")


def test_parse_calendar_windows():
    """Test parsing calendar-based windows."""
    parser = TimeWindowParser()
    
    # Test calendar windows
    window1 = parser.parse("daily")
    assert parser.is_calendar_window(window1)
    assert parser.get_calendar_type(window1) == CalendarWindow.DAILY
    
    window2 = parser.parse("weekly")
    assert parser.is_calendar_window(window2)
    assert parser.get_calendar_type(window2) == CalendarWindow.WEEKLY
    
    window3 = parser.parse("monthly")
    assert parser.is_calendar_window(window3)
    assert parser.get_calendar_type(window3) == CalendarWindow.MONTHLY
    
    window4 = parser.parse("quarterly")
    assert parser.is_calendar_window(window4)
    assert parser.get_calendar_type(window4) == CalendarWindow.QUARTERLY
    
    window5 = parser.parse("yearly")
    assert parser.is_calendar_window(window5)
    assert parser.get_calendar_type(window5) == CalendarWindow.YEARLY
    
    # Test aliases
    window6 = parser.parse("day")
    assert parser.get_calendar_type(window6) == CalendarWindow.DAILY
    
    print("✓ Calendar window parsing works")


def test_parse_invalid():
    """Test parsing invalid windows."""
    parser = TimeWindowParser()
    
    try:
        parser.parse("invalid")
        assert False, "Expected ValueError for invalid window"
    except ValueError as e:
        assert "Invalid time window format" in str(e)
    
    print("✓ Invalid window parsing handled correctly")


def test_compute_duration_range():
    """Test computing ranges for duration-based windows."""
    calculator = TimeWindowCalculator()
    
    # Test 7d window
    reference = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    window = TimeWindow(value=7, unit="d")
    
    start, end = calculator.compute_range(window, reference)
    
    expected_start = reference - timedelta(days=7)
    assert start == expected_start
    assert end == reference
    
    # Test 24h window
    window2 = TimeWindow(value=24, unit="h")
    start2, end2 = calculator.compute_range(window2, reference)
    
    expected_start2 = reference - timedelta(hours=24)
    assert start2 == expected_start2
    assert end2 == reference
    
    print("✓ Duration range computation works")


def test_compute_daily_range():
    """Test computing range for daily calendar window."""
    calculator = TimeWindowCalculator()
    
    # Test daily window - should be start of day to end of day
    reference = datetime(2024, 1, 15, 14, 30, 0, tzinfo=timezone.utc)
    window = TimeWindowParser.parse("daily")
    
    start, end = calculator.compute_range(window, reference)
    
    assert start == datetime(2024, 1, 15, 0, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2024, 1, 15, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    print("✓ Daily calendar range computation works")


def test_compute_weekly_range():
    """Test computing range for weekly calendar window."""
    calculator = TimeWindowCalculator()
    
    # Test weekly window - Monday to Sunday
    # Jan 15, 2024 is a Monday
    reference = datetime(2024, 1, 15, 14, 30, 0, tzinfo=timezone.utc)
    window = TimeWindowParser.parse("weekly")
    
    start, end = calculator.compute_range(window, reference)
    
    # Should be start of Monday (Jan 15) to end of Sunday (Jan 21)
    assert start == datetime(2024, 1, 15, 0, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2024, 1, 21, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    # Test with a Wednesday
    reference2 = datetime(2024, 1, 17, 14, 30, 0, tzinfo=timezone.utc)  # Wednesday
    start2, end2 = calculator.compute_range(window, reference2)
    
    # Should still be start of Monday (Jan 15)
    assert start2 == datetime(2024, 1, 15, 0, 0, 0, tzinfo=timezone.utc)
    
    print("✓ Weekly calendar range computation works")


def test_compute_monthly_range():
    """Test computing range for monthly calendar window."""
    calculator = TimeWindowCalculator()
    
    # Test monthly window
    reference = datetime(2024, 1, 15, 14, 30, 0, tzinfo=timezone.utc)
    window = TimeWindowParser.parse("monthly")
    
    start, end = calculator.compute_range(window, reference)
    
    # Should be start of January to end of January
    assert start == datetime(2024, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2024, 1, 31, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    # Test with February (leap year)
    reference2 = datetime(2024, 2, 15, 14, 30, 0, tzinfo=timezone.utc)
    start2, end2 = calculator.compute_range(window, reference2)
    
    assert start2 == datetime(2024, 2, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert end2 == datetime(2024, 2, 29, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    print("✓ Monthly calendar range computation works")


def test_compute_quarterly_range():
    """Test computing range for quarterly calendar window."""
    calculator = TimeWindowCalculator()
    
    # Test Q1 (Jan-Mar)
    reference = datetime(2024, 2, 15, 14, 30, 0, tzinfo=timezone.utc)
    window = TimeWindowParser.parse("quarterly")
    
    start, end = calculator.compute_range(window, reference)
    
    assert start == datetime(2024, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2024, 3, 31, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    # Test Q2 (Apr-Jun)
    reference2 = datetime(2024, 5, 15, 14, 30, 0, tzinfo=timezone.utc)
    start2, end2 = calculator.compute_range(window, reference2)
    
    assert start2 == datetime(2024, 4, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert end2 == datetime(2024, 6, 30, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    print("✓ Quarterly calendar range computation works")


def test_compute_yearly_range():
    """Test computing range for yearly calendar window."""
    calculator = TimeWindowCalculator()
    
    reference = datetime(2024, 6, 15, 14, 30, 0, tzinfo=timezone.utc)
    window = TimeWindowParser.parse("yearly")
    
    start, end = calculator.compute_range(window, reference)
    
    assert start == datetime(2024, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert end == datetime(2024, 12, 31, 23, 59, 59, 999999, tzinfo=timezone.utc)
    
    print("✓ Yearly calendar range computation works")


def test_get_start_end_times():
    """Test convenience methods for getting start/end times."""
    calculator = TimeWindowCalculator()
    
    reference = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    window = TimeWindow(value=7, unit="d")
    
    start = calculator.get_start_time(window, reference)
    end = calculator.get_end_time(window, reference)
    
    expected_start = reference - timedelta(days=7)
    assert start == expected_start
    assert end == reference
    
    print("✓ Start/end time convenience methods work")


def test_timezone_handling():
    """Test timezone handling."""
    calculator = TimeWindowCalculator()
    
    # Test with timezone-aware datetime
    tz = timezone(timedelta(hours=5))  # UTC+5
    reference = datetime(2024, 1, 15, 12, 0, 0, tzinfo=tz)
    window = TimeWindow(value=7, unit="d")
    
    start, end = calculator.compute_range(window, reference)
    
    assert start.tzinfo == tz
    assert end.tzinfo == tz
    
    # Test with timezone parameter
    reference2 = datetime(2024, 1, 15, 12, 0, 0)  # Naive datetime
    start2, end2 = calculator.compute_range(window, reference2, timezone=tz)
    
    assert start2.tzinfo == tz
    assert end2.tzinfo == tz
    
    print("✓ Timezone handling works")


if __name__ == "__main__":
    test_parse_duration_windows()
    test_parse_calendar_windows()
    test_parse_invalid()
    test_compute_duration_range()
    test_compute_daily_range()
    test_compute_weekly_range()
    test_compute_monthly_range()
    test_compute_quarterly_range()
    test_compute_yearly_range()
    test_get_start_end_times()
    test_timezone_handling()
    print("\n✅ All time window tests passed!")

