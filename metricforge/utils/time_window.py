"""
Time window parsing and computation utilities.

Provides utilities for parsing time windows (both duration-based and calendar-based)
and computing start/end timestamps for metric queries.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from enum import Enum

from metricforge.core.models import TimeWindow


class CalendarWindow(str, Enum):
    """Enumeration of calendar-based time windows."""
    
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class TimeWindowParser:
    """
    Parser for time window strings.
    
    Supports both duration-based windows (e.g., "7d", "30d", "24h") and
    calendar-based windows (e.g., "daily", "weekly", "monthly").
    """
    
    # Pattern for duration-based windows: number + unit
    DURATION_PATTERN = re.compile(r'^(\d+)([dhwmM])$', re.IGNORECASE)
    
    # Calendar-based window names (case-insensitive)
    CALENDAR_WINDOWS = {
        "daily": CalendarWindow.DAILY,
        "day": CalendarWindow.DAILY,
        "weekly": CalendarWindow.WEEKLY,
        "week": CalendarWindow.WEEKLY,
        "monthly": CalendarWindow.MONTHLY,
        "month": CalendarWindow.MONTHLY,
        "quarterly": CalendarWindow.QUARTERLY,
        "quarter": CalendarWindow.QUARTERLY,
        "yearly": CalendarWindow.YEARLY,
        "year": CalendarWindow.YEARLY,
    }
    
    @classmethod
    def parse(cls, window_str: str) -> TimeWindow:
        """
        Parse a time window string into a TimeWindow object.
        
        Supports:
        - Duration-based: "7d", "30d", "24h", "1w", "2M"
        - Calendar-based: "daily", "weekly", "monthly", "quarterly", "yearly"
        
        Args:
            window_str: Time window string to parse
            
        Returns:
            TimeWindow object
            
        Raises:
            ValueError: If the window string cannot be parsed
        """
        original_str = window_str.strip()
        window_str_lower = original_str.lower()
        
        # Check for calendar-based windows (case-insensitive)
        if window_str_lower in cls.CALENDAR_WINDOWS:
            # For calendar windows, we'll use a special format
            # Store the calendar type in the unit field
            calendar_type = cls.CALENDAR_WINDOWS[window_str_lower]
            return TimeWindow(value=0, unit=f"calendar:{calendar_type.value}")
        
        # Check for duration-based windows
        # Handle "M" (months) vs "m" (minutes) - preserve case for "M"
        if original_str and original_str[-1].upper() == "M" and original_str[-1] == "M":
            # Explicitly handle "M" for months (case-sensitive)
            try:
                value = int(original_str[:-1])
                return TimeWindow(value=value, unit="M")
            except ValueError:
                pass
        
        # Try matching with original case first
        match = cls.DURATION_PATTERN.match(original_str)
        if not match:
            # Try case-insensitive (but preserve original case for unit)
            match = cls.DURATION_PATTERN.match(window_str_lower)
        
        if match:
            value = int(match.group(1))
            # Use original case from input string for unit
            unit = original_str[match.start(2):match.end(2)]
            return TimeWindow(value=value, unit=unit)
        
        raise ValueError(
            f"Invalid time window format: '{original_str}'. "
            f"Expected duration format (e.g., '7d', '30d', '24h') or "
            f"calendar format (e.g., 'daily', 'weekly', 'monthly')"
        )
    
    @classmethod
    def is_calendar_window(cls, window: TimeWindow) -> bool:
        """
        Check if a TimeWindow is calendar-based.
        
        Args:
            window: TimeWindow to check
            
        Returns:
            True if calendar-based, False if duration-based
        """
        return window.unit and window.unit.startswith("calendar:")
    
    @classmethod
    def get_calendar_type(cls, window: TimeWindow) -> Optional[CalendarWindow]:
        """
        Get the calendar type from a calendar-based window.
        
        Args:
            window: TimeWindow to extract calendar type from
            
        Returns:
            CalendarWindow enum value if calendar-based, None otherwise
        """
        if cls.is_calendar_window(window):
            calendar_str = window.unit.replace("calendar:", "")
            try:
                return CalendarWindow(calendar_str)
            except ValueError:
                return None
        return None


class TimeWindowCalculator:
    """
    Calculator for computing start/end timestamps from time windows.
    
    Provides utilities to compute the start and end timestamps for a time window
    based on a reference time (typically "now" or a specific datetime).
    """
    
    @staticmethod
    def compute_range(
        window: TimeWindow,
        reference_time: Optional[datetime] = None,
        timezone: Optional[timezone] = None
    ) -> Tuple[datetime, datetime]:
        """
        Compute start and end timestamps for a time window.
        
        For duration-based windows (e.g., "7d"), computes the range as:
        - End: reference_time (or now)
        - Start: end - duration
        
        For calendar-based windows (e.g., "daily", "weekly"), computes the range as:
        - End: end of current period (day/week/month/etc.)
        - Start: start of current period
        
        Args:
            window: TimeWindow to compute range for
            reference_time: Reference datetime (defaults to now)
            timezone: Optional timezone (defaults to UTC)
            
        Returns:
            Tuple of (start_datetime, end_datetime)
            
        Raises:
            ValueError: If window type is not supported
        """
        if reference_time is None:
            reference_time = datetime.now(timezone or timezone.utc)
        elif timezone and reference_time.tzinfo is None:
            reference_time = reference_time.replace(tzinfo=timezone)
        elif reference_time.tzinfo is None:
            reference_time = reference_time.replace(tzinfo=timezone.utc)
        
        if TimeWindowParser.is_calendar_window(window):
            return TimeWindowCalculator._compute_calendar_range(
                window, reference_time
            )
        else:
            return TimeWindowCalculator._compute_duration_range(
                window, reference_time
            )
    
    @staticmethod
    def _compute_duration_range(
        window: TimeWindow,
        reference_time: datetime
    ) -> Tuple[datetime, datetime]:
        """Compute range for duration-based windows."""
        end_time = reference_time
        duration = TimeWindowCalculator._duration_to_timedelta(window)
        start_time = end_time - duration
        
        return start_time, end_time
    
    @staticmethod
    def _compute_calendar_range(
        window: TimeWindow,
        reference_time: datetime
    ) -> Tuple[datetime, datetime]:
        """Compute range for calendar-based windows."""
        calendar_type = TimeWindowParser.get_calendar_type(window)
        
        if calendar_type == CalendarWindow.DAILY:
            # Start of day to end of day
            start = reference_time.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1) - timedelta(microseconds=1)
            return start, end
        
        elif calendar_type == CalendarWindow.WEEKLY:
            # Start of week (Monday) to end of week (Sunday)
            days_since_monday = reference_time.weekday()
            start = reference_time.replace(hour=0, minute=0, second=0, microsecond=0)
            start = start - timedelta(days=days_since_monday)
            end = start + timedelta(days=7) - timedelta(microseconds=1)
            return start, end
        
        elif calendar_type == CalendarWindow.MONTHLY:
            # Start of month to end of month
            start = reference_time.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Get last day of month
            if start.month == 12:
                next_month = start.replace(year=start.year + 1, month=1)
            else:
                next_month = start.replace(month=start.month + 1)
            end = next_month - timedelta(microseconds=1)
            return start, end
        
        elif calendar_type == CalendarWindow.QUARTERLY:
            # Start of quarter to end of quarter
            quarter = (reference_time.month - 1) // 3
            start_month = quarter * 3 + 1
            start = reference_time.replace(month=start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            # End of quarter
            if start_month == 10:
                end = start.replace(year=start.year + 1, month=1) - timedelta(microseconds=1)
            else:
                end = start.replace(month=start_month + 3) - timedelta(microseconds=1)
            return start, end
        
        elif calendar_type == CalendarWindow.YEARLY:
            # Start of year to end of year
            start = reference_time.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end = start.replace(year=start.year + 1) - timedelta(microseconds=1)
            return start, end
        
        else:
            raise ValueError(f"Unsupported calendar window type: {calendar_type}")
    
    @staticmethod
    def _duration_to_timedelta(window: TimeWindow) -> timedelta:
        """Convert a duration-based TimeWindow to a timedelta."""
        value = window.value
        unit = window.unit.lower() if window.unit else "d"
        
        if unit == "d":
            return timedelta(days=value)
        elif unit == "h":
            return timedelta(hours=value)
        elif unit == "m":
            return timedelta(minutes=value)
        elif unit == "w":
            return timedelta(weeks=value)
        elif unit == "M":
            # Approximate month as 30 days
            return timedelta(days=value * 30)
        else:
            raise ValueError(f"Unsupported time unit: {unit}")
    
    @staticmethod
    def get_start_time(
        window: TimeWindow,
        reference_time: Optional[datetime] = None,
        timezone: Optional[timezone] = None
    ) -> datetime:
        """
        Get the start timestamp for a time window.
        
        Args:
            window: TimeWindow to compute start time for
            reference_time: Reference datetime (defaults to now)
            timezone: Optional timezone (defaults to UTC)
            
        Returns:
            Start datetime
        """
        start, _ = TimeWindowCalculator.compute_range(window, reference_time, timezone)
        return start
    
    @staticmethod
    def get_end_time(
        window: TimeWindow,
        reference_time: Optional[datetime] = None,
        timezone: Optional[timezone] = None
    ) -> datetime:
        """
        Get the end timestamp for a time window.
        
        Args:
            window: TimeWindow to compute end time for
            reference_time: Reference datetime (defaults to now)
            timezone: Optional timezone (defaults to UTC)
            
        Returns:
            End datetime
        """
        _, end = TimeWindowCalculator.compute_range(window, reference_time, timezone)
        return end

