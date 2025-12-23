"""
Example demonstrating MetricForge public API.

This example shows the user-friendly query API that wraps all the complexity
of planning, execution, and storage into a simple interface.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge import MetricForge, query
from metricforge.core import Metric


def create_sample_data():
    """Create sample e-commerce data."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", 
         "revenue": 100.0, "sessions": 10, "purchases": 2},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", 
         "revenue": 150.0, "sessions": 15, "purchases": 3},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", "country": "US", 
         "revenue": 200.0, "sessions": 20, "purchases": 4},
        {"timestamp": base_time - timedelta(days=4), "channel": "social", "country": "UK", 
         "revenue": 120.0, "sessions": 12, "purchases": 2},
        {"timestamp": base_time - timedelta(days=5), "channel": "email", "country": "UK", 
         "revenue": 80.0, "sessions": 8, "purchases": 1},
        {"timestamp": base_time - timedelta(days=8), "channel": "email", "country": "US", 
         "revenue": 50.0, "sessions": 5, "purchases": 1},  # Outside 7d window
    ]


def print_results(results):
    """Pretty print results."""
    for metric_name, result_list in results.items():
        print(f"\n{metric_name.upper()}:")
        print("-" * 60)
        
        if not result_list:
            print("  (no results)")
            continue
        
        # Print header
        if result_list:
            keys = result_list[0].keys()
            header = " | ".join(f"{k:>20}" for k in keys)
            print(f"  {header}")
            print(f"  {'-' * len(header)}")
            
            # Print rows
            for row in result_list:
                values = " | ".join(f"{str(v):>20}" for v in row.values())
                print(f"  {values}")


def main():
    """Demonstrate MetricForge public API."""
    
    print("=" * 70)
    print("MetricForge Public API Examples")
    print("=" * 70)
    print("\nThis is the user-friendly interface that wraps all complexity.")
    
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    # Example 1: Simple query with metric definitions
    print("\n\nExample 1: Simple Query with Metric Definitions")
    print("-" * 70)
    
    mf = MetricForge(data=data, reference_time=base_time)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="7d"
    )
    
    print_results(results)
    
    # Example 2: Multiple metrics
    print("\n\nExample 2: Querying Multiple Metrics")
    print("-" * 70)
    
    results = mf.query(
        metrics=["revenue", "sessions", "conversion_rate"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        sessions={"expression": "count(session_id)", "aggregation": "count"},
        conversion_rate={"expression": "purchases / sessions", "aggregation": "ratio"},
        dimensions=["channel", "country"],
        time_window="7d"
    )
    
    print_results(results)
    
    # Example 3: Using date ranges instead of time windows
    print("\n\nExample 3: Using Date Ranges")
    print("-" * 70)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        start_date="2024-01-08",
        end_date="2024-01-15"
    )
    
    print_results(results)
    
    # Example 4: Using Metric objects
    print("\n\nExample 4: Using Metric Objects")
    print("-" * 70)
    
    revenue_metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    results = mf.query(metrics=[revenue_metric])
    print_results(results)
    
    # Example 5: Convenience function
    print("\n\nExample 5: Convenience Query Function")
    print("-" * 70)
    print("Quick one-liner for simple queries:")
    
    results = query(
        data=data,
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="7d",
        reference_time=base_time
    )
    
    print_results(results)
    
    # Example 6: Adding data dynamically
    print("\n\nExample 6: Adding Data Dynamically")
    print("-" * 70)
    
    mf2 = MetricForge(reference_time=base_time)
    mf2.add_data(data)
    
    results = mf2.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="7d"
    )
    
    print_results(results)
    
    # Example 7: Calendar-based time windows
    print("\n\nExample 7: Calendar-Based Time Windows")
    print("-" * 70)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="monthly"  # Calendar window
    )
    
    print_results(results)
    
    # Example 8: No grouping (aggregate all)
    print("\n\nExample 8: No Grouping (Aggregate All)")
    print("-" * 70)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        time_window="7d"
        # No dimensions = aggregate all data
    )
    
    print_results(results)
    
    # Example 9: DataFrame output (if pandas available)
    print("\n\nExample 9: DataFrame Output")
    print("-" * 70)
    
    try:
        results_df = mf.query(
            metrics=["revenue"],
            revenue={"expression": "sum(revenue)", "aggregation": "sum"},
            dimensions=["channel"],
            time_window="7d",
            return_dataframe=True
        )
        
        print("  Results as DataFrame:")
        print(results_df)
        print(f"\n  DataFrame shape: {results_df.shape}")
        print(f"  Columns: {list(results_df.columns)}")
    except Exception as e:
        print(f"  ⚠ DataFrame output requires pandas: {e}")
    
    # Example 10: Real-world usage pattern
    print("\n\nExample 10: Real-World Usage Pattern")
    print("-" * 70)
    print("""
    # Typical usage in a dashboard or analytics application:
    
    # 1. Initialize with your data source
    mf = MetricForge(data=my_data)
    
    # 2. Define your metrics (could be in config file)
    metrics = {
        "revenue": {
            "expression": "sum(revenue)",
            "aggregation": "sum"
        },
        "conversion_rate": {
            "expression": "purchases / sessions",
            "aggregation": "ratio"
        }
    }
    
    # 3. Query with user-selected filters
    results = mf.query(
        metrics=["revenue", "conversion_rate"],
        dimensions=user_selected_dimensions,  # e.g., ["channel", "country"]
        time_window=user_selected_window,     # e.g., "7d" or "monthly"
        **metrics
    )
    
    # 4. Use results in your application
    for metric_name, rows in results.items():
        for row in rows:
            # Display in dashboard, export to CSV, etc.
            pass
    """)
    
    print("\n" + "=" * 70)
    print("Public API examples complete!")
    print("=" * 70)
    print("\nKey Features:")
    print("  ✓ Simple, intuitive API")
    print("  ✓ Multiple input formats (strings, Metric objects, dicts)")
    print("  ✓ Flexible time filtering (windows or date ranges)")
    print("  ✓ DataFrame output support")
    print("  ✓ Handles all complexity internally")
    print("\nThis is the interface users actually interact with!")


if __name__ == "__main__":
    main()

