"""
Basic example demonstrating MetricForge core models.

This example shows how to create metrics using the core abstractions.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric, Dimension, TimeWindow, AggregationType


def main():
    """Demonstrate basic metric creation."""
    
    # Example from requirements
    conversion_rate = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    print("Example Metric:")
    print(f"  Name: {conversion_rate.name}")
    print(f"  Expression: {conversion_rate.expression}")
    print(f"  Aggregation: {conversion_rate.aggregation}")
    print(f"  Dimensions: {[d.name for d in conversion_rate.dimensions]}")
    print(f"  Time Window: {conversion_rate.window}")
    print()
    
    # Additional examples
    revenue_metric = Metric(
        name="total_revenue",
        expression="sum(revenue)",
        aggregation=AggregationType.SUM,
        dimensions=[
            Dimension(name="country", dtype="string"),
            Dimension(name="product_category", dtype="string")
        ],
        window=TimeWindow(value="30d"),
        description="Total revenue aggregated by country and product category"
    )
    
    print("Revenue Metric:")
    print(f"  {revenue_metric}")
    print(f"  Description: {revenue_metric.description}")
    print()
    
    # Metric without time window
    user_count = Metric(
        name="active_users",
        expression="count(distinct user_id)",
        aggregation="distinct_count",
        dimensions=["device_type"],
        description="Number of distinct active users"
    )
    
    print("User Count Metric:")
    print(f"  {user_count}")
    print(f"  Window: {user_count.window}")


if __name__ == "__main__":
    main()

