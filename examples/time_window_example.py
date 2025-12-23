"""
Example demonstrating TimeWindow parsing and computation utilities.

This example shows how to use the TimeWindow parser and calculator
for both duration-based and calendar-based windows.
"""

import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric, TimeWindow
from metricforge.utils.time_window import (
    TimeWindowParser,
    TimeWindowCalculator,
    CalendarWindow,
)


def main():
    """Demonstrate time window parsing and computation."""
    
    print("=" * 70)
    print("MetricForge TimeWindow Parser & Calculator Examples")
    print("=" * 70)
    print()
    
    parser = TimeWindowParser()
    calculator = TimeWindowCalculator()
    
    # Example 1: Duration-based windows
    print("Example 1: Duration-Based Windows")
    print("-" * 70)
    
    duration_windows = ["7d", "30d", "24h", "2w", "1M"]
    
    reference_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    print(f"Reference time: {reference_time}")
    print()
    
    for window_str in duration_windows:
        window = parser.parse(window_str)
        start, end = calculator.compute_range(window, reference_time)
        
        print(f"Window: {window_str}")
        print(f"  Start: {start}")
        print(f"  End:   {end}")
        print(f"  Duration: {end - start}")
        print()
    
    # Example 2: Calendar-based windows
    print("Example 2: Calendar-Based Windows")
    print("-" * 70)
    
    calendar_windows = ["daily", "weekly", "monthly", "quarterly", "yearly"]
    
    # Use a specific date to show calendar boundaries
    test_date = datetime(2024, 1, 15, 14, 30, 0, tzinfo=timezone.utc)
    print(f"Reference date: {test_date}")
    print()
    
    for window_str in calendar_windows:
        window = parser.parse(window_str)
        start, end = calculator.compute_range(window, test_date)
        
        print(f"Window: {window_str}")
        print(f"  Start: {start}")
        print(f"  End:   {end}")
        print(f"  Calendar period: {start.date()} to {end.date()}")
        print()
    
    # Example 3: Using with metrics
    print("Example 3: Time Windows in Metrics")
    print("-" * 70)
    
    # Duration-based metric
    metric1 = Metric(
        name="conversion_rate_7d",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"  # Last 7 days
    )
    
    start1, end1 = calculator.compute_range(metric1.window, reference_time)
    print(f"Metric: {metric1.name}")
    print(f"  Window: {metric1.window}")
    print(f"  Query range: {start1} to {end1}")
    print()
    
    # Calendar-based metric
    metric2 = Metric(
        name="monthly_revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["country"],
        window="monthly"  # Current month
    )
    
    start2, end2 = calculator.compute_range(metric2.window, test_date)
    print(f"Metric: {metric2.name}")
    print(f"  Window: {metric2.window}")
    print(f"  Query range: {start2} to {end2}")
    print()
    
    # Example 4: Convenience methods
    print("Example 4: Convenience Methods")
    print("-" * 70)
    
    window = parser.parse("30d")
    start = calculator.get_start_time(window, reference_time)
    end = calculator.get_end_time(window, reference_time)
    
    print(f"Window: {window}")
    print(f"  Start time: {start}")
    print(f"  End time: {end}")
    print()
    
    # Example 5: Different reference times
    print("Example 5: Different Reference Times")
    print("-" * 70)
    
    window = parser.parse("7d")
    
    # Now
    now = datetime.now(timezone.utc)
    start_now, end_now = calculator.compute_range(window, now)
    print(f"Reference: Now ({now})")
    print(f"  Range: {start_now} to {end_now}")
    print()
    
    # Specific date
    specific_date = datetime(2024, 6, 15, 10, 0, 0, tzinfo=timezone.utc)
    start_specific, end_specific = calculator.compute_range(window, specific_date)
    print(f"Reference: {specific_date}")
    print(f"  Range: {start_specific} to {end_specific}")
    print()
    
    # Example 6: Calendar window details
    print("Example 6: Calendar Window Details")
    print("-" * 70)
    
    test_dates = [
        datetime(2024, 1, 15, 14, 30, 0, tzinfo=timezone.utc),  # Monday, mid-January
        datetime(2024, 2, 14, 14, 30, 0, tzinfo=timezone.utc),  # Wednesday, mid-February
        datetime(2024, 6, 15, 14, 30, 0, tzinfo=timezone.utc),    # Saturday, mid-June
    ]
    
    for test_date in test_dates:
        print(f"Date: {test_date.strftime('%A, %B %d, %Y')}")
        
        # Daily
        daily_window = parser.parse("daily")
        start_d, end_d = calculator.compute_range(daily_window, test_date)
        print(f"  Daily:   {start_d.date()} to {end_d.date()}")
        
        # Weekly
        weekly_window = parser.parse("weekly")
        start_w, end_w = calculator.compute_range(weekly_window, test_date)
        print(f"  Weekly:  {start_w.date()} to {end_w.date()}")
        
        # Monthly
        monthly_window = parser.parse("monthly")
        start_m, end_m = calculator.compute_range(monthly_window, test_date)
        print(f"  Monthly: {start_m.date()} to {end_m.date()}")
        print()
    
    # Example 7: Real-world query scenario
    print("Example 7: Real-World Query Scenario")
    print("-" * 70)
    
    print("Scenario: Querying metrics for a dashboard")
    print()
    
    # Define metrics with different windows
    metrics = [
        Metric(
            name="revenue_today",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="daily"
        ),
        Metric(
            name="revenue_last_7d",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="7d"
        ),
        Metric(
            name="revenue_this_month",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="monthly"
        ),
    ]
    
    query_time = datetime.now(timezone.utc)
    print(f"Query time: {query_time}")
    print()
    
    for metric in metrics:
        start, end = calculator.compute_range(metric.window, query_time)
        print(f"Metric: {metric.name}")
        print(f"  Window: {metric.window}")
        print(f"  SQL/Query range: WHERE timestamp >= '{start}' AND timestamp <= '{end}'")
        print()
    
    print("=" * 70)
    print("Time window examples complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()

