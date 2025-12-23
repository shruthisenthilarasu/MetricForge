"""
Example demonstrating QueryPlanner functionality.

This example shows how the query planner analyzes metrics and produces
explicit execution plans describing aggregations, groupings, filters, and time windows.
"""

import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.planner import QueryPlanner


def print_plan_details(plan):
    """Print detailed information about an execution plan."""
    print(f"Execution Plan:")
    print(f"  Total Metrics: {plan.total_metrics}")
    print(f"  Reference Time: {plan.reference_time}")
    print(f"  Execution Stages: {len(plan.execution_stages)}")
    print(f"  Shared Dimensions: {sorted(plan.shared_groupings)}")
    print()
    
    for stage, metric_names in sorted(plan.execution_stages.items()):
        print(f"Stage {stage}: {', '.join(metric_names)}")
    print()
    
    for metric_plan in plan.metric_plans:
        print(f"Metric: {metric_plan.metric.name}")
        print(f"  Expression: {metric_plan.metric.expression}")
        print(f"  Aggregation Type: {metric_plan.metric.aggregation}")
        print()
        
        print(f"  Aggregations ({len(metric_plan.aggregations)}):")
        for agg in metric_plan.aggregations:
            distinct_str = "DISTINCT " if agg.distinct else ""
            print(f"    - {agg.type.upper()}({distinct_str}{agg.expression}) AS {agg.output_field}")
        print()
        
        if metric_plan.grouping.dimensions:
            print(f"  Grouping: BY {', '.join(metric_plan.grouping.dimensions)}")
        else:
            print(f"  Grouping: None (aggregate all)")
        print()
        
        if metric_plan.time_filter:
            print(f"  Time Filter:")
            print(f"    Field: {metric_plan.time_filter.field}")
            print(f"    Range: {metric_plan.time_filter.start_time} to {metric_plan.time_filter.end_time}")
            print(f"    Window: {metric_plan.time_filter.window}")
        else:
            print(f"  Time Filter: None")
        print()
        
        if metric_plan.dependencies:
            print(f"  Dependencies: {', '.join(metric_plan.dependencies)}")
        print()
        
        print("-" * 70)
        print()


def main():
    """Demonstrate query planner features."""
    
    print("=" * 70)
    print("MetricForge Query Planner Examples")
    print("=" * 70)
    print()
    
    planner = QueryPlanner()
    
    # Example 1: Single metric
    print("Example 1: Planning a Single Metric")
    print("-" * 70)
    print()
    
    metric1 = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    plan1 = planner.plan([metric1])
    print_plan_details(plan1)
    
    # Example 2: Multiple metrics with shared dimensions
    print("Example 2: Multiple Metrics with Shared Dimensions")
    print("-" * 70)
    print()
    
    metrics2 = [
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
            dimensions=["channel", "country"],  # Same dimensions
            window="7d"
        ),
        Metric(
            name="users",
            expression="count(distinct user_id)",
            aggregation="distinct_count",
            dimensions=["channel"],  # Subset of dimensions
            window="7d"
        ),
    ]
    
    plan2 = planner.plan(metrics2)
    print_plan_details(plan2)
    
    # Example 3: Ratio metric
    print("Example 3: Ratio Metric (Complex Aggregation)")
    print("-" * 70)
    print()
    
    metric3 = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="30d"
    )
    
    plan3 = planner.plan([metric3])
    print_plan_details(plan3)
    
    # Example 4: Calendar-based windows
    print("Example 4: Calendar-Based Time Windows")
    print("-" * 70)
    print()
    
    metrics4 = [
        Metric(
            name="revenue_today",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="daily"  # Calendar window
        ),
        Metric(
            name="revenue_this_month",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="monthly"  # Calendar window
        ),
    ]
    
    plan4 = planner.plan(metrics4)
    print_plan_details(plan4)
    
    # Example 5: Metrics without time windows
    print("Example 5: Metrics Without Time Windows")
    print("-" * 70)
    print()
    
    metrics5 = [
        Metric(
            name="total_users",
            expression="count(distinct user_id)",
            aggregation="distinct_count",
            dimensions=["country"]
            # No time window
        ),
        Metric(
            name="total_revenue",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["product_category"]
            # No time window
        ),
    ]
    
    plan5 = planner.plan(metrics5)
    print_plan_details(plan5)
    
    # Example 6: Real-world dashboard scenario
    print("Example 6: Real-World Dashboard Scenario")
    print("-" * 70)
    print()
    print("Planning metrics for an analytics dashboard:")
    print()
    
    dashboard_metrics = [
        Metric(
            name="revenue_last_7d",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel", "country"],
            window="7d"
        ),
        Metric(
            name="sessions_last_7d",
            expression="count(session_id)",
            aggregation="count",
            dimensions=["channel", "country"],
            window="7d"
        ),
        Metric(
            name="conversion_rate_last_7d",
            expression="purchases / sessions",
            aggregation="ratio",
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
    
    dashboard_plan = planner.plan(dashboard_metrics)
    
    print(f"Dashboard Execution Plan:")
    print(f"  Metrics to compute: {dashboard_plan.total_metrics}")
    print(f"  Execution stages: {len(dashboard_plan.execution_stages)}")
    print(f"  Shared dimensions: {sorted(dashboard_plan.shared_groupings)}")
    print()
    
    print("Execution Strategy:")
    for stage, metric_names in sorted(dashboard_plan.execution_stages.items()):
        print(f"  Stage {stage}: Compute {', '.join(metric_names)}")
    print()
    
    print("Optimization Opportunities:")
    if dashboard_plan.shared_groupings:
        print(f"  - Shared dimensions ({', '.join(sorted(dashboard_plan.shared_groupings))}) "
              "can be grouped once and reused")
    
    # Check for shared time windows
    time_filters = dashboard_plan.get_all_time_filters()
    if len(time_filters) > 1:
        print(f"  - Multiple time windows detected - consider batch processing")
    print()
    
    print("Detailed Plans:")
    for metric_plan in dashboard_plan.metric_plans:
        print(f"\n  {metric_plan.metric.name}:")
        print(f"    - Aggregations: {len(metric_plan.aggregations)} operations")
        print(f"    - Group by: {', '.join(metric_plan.grouping.dimensions) or 'none'}")
        if metric_plan.time_filter:
            print(f"    - Time range: {metric_plan.time_filter.start_time.date()} to "
                  f"{metric_plan.time_filter.end_time.date()}")
    
    print()
    print("=" * 70)
    print("Query planner examples complete!")
    print("=" * 70)
    print()
    print("Key Insight:")
    print("The execution plan is an explicit data structure describing WHAT")
    print("needs to be done, not HOW to do it. This separation allows:")
    print("  - Different execution engines (SQL, Spark, Pandas, etc.)")
    print("  - Optimization opportunities")
    print("  - Plan inspection and debugging")
    print("  - Plan caching and reuse")


if __name__ == "__main__":
    main()

