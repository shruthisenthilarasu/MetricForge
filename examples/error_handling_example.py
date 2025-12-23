"""
Example demonstrating error handling and explainability in MetricForge.

This example shows how MetricForge provides clear, contextual error messages
that explain which metric, dimension, or time window caused query failures.
BI teams love this level of detail!
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge import MetricForge
from metricforge.errors import (
    QueryError,
    ExpressionError,
    AggregationError,
    DimensionError,
    QueryErrorReport,
)


def create_sample_data():
    """Create sample data."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", 
         "revenue": 100.0, "sessions": 10},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", 
         "revenue": 150.0, "sessions": 15},
    ]


def main():
    """Demonstrate error handling and explainability."""
    
    print("=" * 70)
    print("MetricForge Error Handling & Explainability Examples")
    print("=" * 70)
    print("\nThis demonstrates how errors explain which metric, dimension,")
    print("or time window caused the issue - BI teams love this!")
    
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    # Example 1: Missing field error
    print("\n\nExample 1: Missing Field Error")
    print("-" * 70)
    print("When a field doesn't exist in the data:")
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "nonexistent_field", "aggregation": "sum"},
            dimensions=["channel"],
            time_window="7d"
        )
    except QueryError as e:
        print(f"\n❌ Error: {e}")
        print(f"\nDetailed Explanation:")
        print(e.explain())
        print(f"\nContext: {e.context.to_dict()}")
    
    # Example 2: Invalid aggregation error
    print("\n\nExample 2: Invalid Aggregation Error")
    print("-" * 70)
    print("When an aggregation type is invalid:")
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "revenue", "aggregation": "invalid_aggregation"},
            time_window="7d"
        )
    except QueryError as e:
        print(f"\n❌ Error: {e}")
        print(f"\nDetailed Explanation:")
        print(e.explain())
    
    # Example 3: Dimension error
    print("\n\nExample 3: Dimension Error")
    print("-" * 70)
    print("When a dimension field is missing:")
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "revenue", "aggregation": "sum"},
            dimensions=["nonexistent_dimension"],
            time_window="7d"
        )
        print("✓ Query succeeded (dimension may be optional)")
    except DimensionError as e:
        print(f"\n❌ Error: {e}")
        print(f"\nDetailed Explanation:")
        print(e.explain())
    
    # Example 4: Multiple metrics with partial failure
    print("\n\nExample 4: Partial Query Failure")
    print("-" * 70)
    print("When some metrics succeed and others fail:")
    
    from metricforge.engine import AggregationEngine
    from metricforge.planner import QueryPlanner
    from metricforge.core import Metric
    from metricforge.storage import StorageAdapter, InMemoryStorage
    
    storage = InMemoryStorage(data)
    adapter = StorageAdapter(storage)
    engine = AggregationEngine()
    planner = QueryPlanner(reference_time=base_time)
    
    metrics = [
        Metric(
            name="valid_metric",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="7d"
        ),
        Metric(
            name="invalid_metric",
            expression="missing_field",
            aggregation="sum",
            dimensions=["channel"],
            window="7d"
        ),
    ]
    
    plan = planner.plan(metrics)
    
    # Execute without raising (collect errors)
    results = engine.execute(plan, storage_adapter=adapter, raise_on_error=False)
    
    error_report = engine.get_last_error_report()
    if error_report and error_report.has_errors():
        print("\nError Report:")
        print(error_report.explain())
        print(f"\nSuccessful metrics: {error_report.successful_metrics}")
        print(f"Failed metrics: {error_report.failed_metrics}")
    
    # Example 5: Error with time window context
    print("\n\nExample 5: Time Window Error Context")
    print("-" * 70)
    print("Errors include time window information:")
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "missing_field", "aggregation": "sum"},
            dimensions=["channel"],
            time_window="7d"  # This is included in error context
        )
    except QueryError as e:
        print(f"\n❌ Error: {e}")
        if e.context.time_window:
            print(f"\nTime Window in Context: {e.context.time_window}")
        print(f"\nFull Context: {e.context.to_dict()}")
    
    # Example 6: Error suggestions
    print("\n\nExample 6: Actionable Error Suggestions")
    print("-" * 70)
    print("Errors include suggestions for fixing the issue:")
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "revenue", "aggregation": "unknown_agg"},
            time_window="7d"
        )
    except QueryError as e:
        print(f"\n❌ Error: {e}")
        if e.suggestion:
            print(f"\n💡 Suggestion: {e.suggestion}")
    
    # Example 7: Real-world BI scenario
    print("\n\nExample 7: Real-World BI Scenario")
    print("-" * 70)
    print("""
    In a BI dashboard, when a query fails, users see:
    
    1. Which metric failed
    2. Which dimension caused the issue (if applicable)
    3. Which time window was used
    4. What field was missing or invalid
    5. Actionable suggestions for fixing it
    
    Example error message:
    """)
    
    try:
        results = mf.query(
            metrics=["conversion_rate"],
            conversion_rate={
                "expression": "purchases / sessions",
                "aggregation": "ratio"
            },
            dimensions=["channel", "country"],
            time_window="30d"
        )
    except QueryError as e:
        print("Error Message:")
        print("-" * 70)
        print(e.explain())
        print("-" * 70)
        print("\nThis level of detail helps BI teams:")
        print("  ✓ Quickly identify the problem")
        print("  ✓ Understand what went wrong")
        print("  ✓ Know how to fix it")
        print("  ✓ Debug complex queries efficiently")
    
    print("\n" + "=" * 70)
    print("Error handling examples complete!")
    print("=" * 70)
    print("\nKey Features:")
    print("  ✓ Contextual error messages")
    print("  ✓ Clear identification of failed components")
    print("  ✓ Actionable suggestions")
    print("  ✓ Detailed explanations")
    print("  ✓ Error report collection")
    print("\nThis makes debugging queries much easier for BI teams!")


if __name__ == "__main__":
    main()

