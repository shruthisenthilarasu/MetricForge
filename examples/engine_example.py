"""
Example demonstrating AggregationEngine functionality.

This example shows how to execute query plans against datasets
to compute metrics with aggregations, groupings, and filters.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.planner import QueryPlanner
from metricforge.engine import AggregationEngine


def create_sample_data():
    """Create sample e-commerce data."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", 
         "revenue": 100.0, "sessions": 10, "purchases": 2, "users": 8},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", 
         "revenue": 150.0, "sessions": 15, "purchases": 3, "users": 12},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", "country": "US", 
         "revenue": 200.0, "sessions": 20, "purchases": 4, "users": 18},
        {"timestamp": base_time - timedelta(days=4), "channel": "social", "country": "UK", 
         "revenue": 120.0, "sessions": 12, "purchases": 2, "users": 10},
        {"timestamp": base_time - timedelta(days=5), "channel": "email", "country": "UK", 
         "revenue": 80.0, "sessions": 8, "purchases": 1, "users": 7},
        {"timestamp": base_time - timedelta(days=8), "channel": "email", "country": "US", 
         "revenue": 50.0, "sessions": 5, "purchases": 1, "users": 4},  # Outside 7d window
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
            header = " | ".join(f"{k:>15}" for k in keys)
            print(f"  {header}")
            print(f"  {'-' * len(header)}")
            
            # Print rows
            for row in result_list:
                values = " | ".join(f"{str(v):>15}" for v in row.values())
                print(f"  {values}")


def main():
    """Demonstrate aggregation engine features."""
    
    print("=" * 70)
    print("MetricForge Aggregation Engine Examples")
    print("=" * 70)
    print()
    
    # Create planner and engine
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    dataset = create_sample_data()
    print(f"Dataset: {len(dataset)} rows")
    print()
    
    # Example 1: Simple sum aggregation
    print("Example 1: Simple Sum Aggregation (No Grouping)")
    print("-" * 70)
    
    metric1 = Metric(
        name="total_revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=[],
        window="7d"
    )
    
    plan1 = planner.plan([metric1])
    results1 = engine.execute(plan1, dataset)
    print_results(results1)
    
    # Example 2: Grouped aggregation
    print("\n\nExample 2: Grouped Sum Aggregation")
    print("-" * 70)
    
    metric2 = Metric(
        name="revenue_by_channel",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan2 = planner.plan([metric2])
    results2 = engine.execute(plan2, dataset)
    print_results(results2)
    
    # Example 3: Multi-dimension grouping
    print("\n\nExample 3: Multi-Dimension Grouping")
    print("-" * 70)
    
    metric3 = Metric(
        name="revenue_by_channel_country",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    plan3 = planner.plan([metric3])
    results3 = engine.execute(plan3, dataset)
    print_results(results3)
    
    # Example 4: Count aggregation
    print("\n\nExample 4: Count Aggregation")
    print("-" * 70)
    
    metric4 = Metric(
        name="session_count",
        expression="count(session_id)",
        aggregation="count",
        dimensions=["channel"],
        window="7d"
    )
    
    plan4 = planner.plan([metric4])
    results4 = engine.execute(plan4, dataset)
    print_results(results4)
    
    # Example 5: Average aggregation
    print("\n\nExample 5: Average Aggregation")
    print("-" * 70)
    
    metric5 = Metric(
        name="avg_revenue_per_session",
        expression="average(revenue)",
        aggregation="average",
        dimensions=["channel"],
        window="7d"
    )
    
    plan5 = planner.plan([metric5])
    results5 = engine.execute(plan5, dataset)
    print_results(results5)
    
    # Example 6: Ratio metric
    print("\n\nExample 6: Ratio Metric (Conversion Rate)")
    print("-" * 70)
    
    metric6 = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"
    )
    
    plan6 = planner.plan([metric6])
    results6 = engine.execute(plan6, dataset)
    print_results(results6)
    
    # Example 7: Multiple metrics
    print("\n\nExample 7: Executing Multiple Metrics")
    print("-" * 70)
    
    metrics = [
        Metric(
            name="revenue",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel", "country"],
            window="7d"
        ),
        Metric(
            name="sessions",
            expression="count(session_id)",
            aggregation="count",
            dimensions=["channel", "country"],
            window="7d"
        ),
        Metric(
            name="conversion_rate",
            expression="purchases / sessions",
            aggregation="ratio",
            dimensions=["channel", "country"],
            window="7d"
        ),
    ]
    
    plan = planner.plan(metrics)
    results = engine.execute(plan, dataset)
    
    print(f"\nExecuted {len(metrics)} metrics:")
    for metric_name in results.keys():
        print(f"  - {metric_name}: {len(results[metric_name])} result groups")
    
    print("\nDetailed Results:")
    print_results(results)
    
    # Example 8: No time window
    print("\n\nExample 8: Metric Without Time Window")
    print("-" * 70)
    
    metric8 = Metric(
        name="total_revenue_all_time",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"]
        # No time window - includes all data
    )
    
    plan8 = planner.plan([metric8])
    results8 = engine.execute(plan8, dataset)
    print_results(results8)
    
    print("\n" + "=" * 70)
    print("Aggregation engine examples complete!")
    print("=" * 70)
    print("\nKey Features Demonstrated:")
    print("  ✓ Filtering by time windows")
    print("  ✓ Grouping by one or more dimensions")
    print("  ✓ Sum, count, and average aggregations")
    print("  ✓ Ratio metric computation")
    print("  ✓ Multiple metrics in one execution")
    print("  ✓ Correctness-focused implementation")


if __name__ == "__main__":
    main()

