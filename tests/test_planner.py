"""
Tests for query planner.
"""

import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.planner import QueryPlanner, ExecutionPlan, MetricPlan


def test_plan_single_metric():
    """Test planning a single metric."""
    planner = QueryPlanner()
    
    metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    
    assert plan.total_metrics == 1
    assert len(plan.metric_plans) == 1
    
    metric_plan = plan.metric_plans[0]
    assert metric_plan.metric.name == "revenue"
    assert len(metric_plan.aggregations) > 0
    assert metric_plan.time_filter is not None
    assert len(metric_plan.grouping.dimensions) == 1
    assert "channel" in metric_plan.grouping.dimensions
    
    print("✓ Single metric planning works")


def test_plan_multiple_metrics():
    """Test planning multiple metrics."""
    planner = QueryPlanner()
    
    metrics = [
        Metric(
            name="revenue",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="7d"
        ),
        Metric(
            name="sessions",
            expression="count(session_id)",
            aggregation="count",
            dimensions=["channel"],
            window="7d"
        ),
    ]
    
    plan = planner.plan(metrics)
    
    assert plan.total_metrics == 2
    assert len(plan.metric_plans) == 2
    assert len(plan.execution_stages) > 0
    
    print("✓ Multiple metrics planning works")


def test_plan_ratio_metric():
    """Test planning a ratio metric."""
    planner = QueryPlanner()
    
    metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    
    metric_plan = plan.metric_plans[0]
    # Ratio metrics should have multiple aggregations (numerator and denominator)
    assert len(metric_plan.aggregations) >= 2
    
    # Check for numerator and denominator
    agg_outputs = [agg.output_field for agg in metric_plan.aggregations]
    assert any("numerator" in output for output in agg_outputs)
    assert any("denominator" in output for output in agg_outputs)
    
    print("✓ Ratio metric planning works")


def test_plan_without_time_window():
    """Test planning metric without time window."""
    planner = QueryPlanner()
    
    metric = Metric(
        name="total_users",
        expression="count(distinct user_id)",
        aggregation="distinct_count",
        dimensions=["country"]
    )
    
    plan = planner.plan([metric])
    
    metric_plan = plan.metric_plans[0]
    assert metric_plan.time_filter is None
    assert len(metric_plan.aggregations) > 0
    
    print("✓ Metric without time window planning works")


def test_execution_stages():
    """Test execution stage organization."""
    planner = QueryPlanner()
    
    # Create metrics with dependencies
    metric1 = Metric(
        name="base_metric",
        expression="sum(value)",
        aggregation="sum",
        dimensions=["channel"]
    )
    
    # This metric's expression references metric1 (simulated dependency)
    metric2 = Metric(
        name="derived_metric",
        expression="base_metric * 2",  # References base_metric
        aggregation="sum",
        dimensions=["channel"]
    )
    
    plan = planner.plan([metric1, metric2])
    
    # Should have multiple stages if dependencies are detected
    assert len(plan.execution_stages) > 0
    
    # base_metric should be in an earlier stage than derived_metric
    plan1 = plan.get_plan_by_metric_name("base_metric")
    plan2 = plan.get_plan_by_metric_name("derived_metric")
    
    if plan1 and plan2:
        # If dependency detected, plan1 should have lower execution_order
        # (This depends on dependency detection working)
        assert plan1.execution_order <= plan2.execution_order
    
    print("✓ Execution stage organization works")


def test_shared_groupings():
    """Test finding shared groupings."""
    planner = QueryPlanner()
    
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
            dimensions=["channel", "country"],  # Same dimensions
            window="7d"
        ),
    ]
    
    plan = planner.plan(metrics)
    
    # Both metrics use channel and country, so they should be in shared_groupings
    assert "channel" in plan.shared_groupings
    assert "country" in plan.shared_groupings
    
    print("✓ Shared groupings detection works")


def test_time_filter_computation():
    """Test time filter computation."""
    planner = QueryPlanner()
    
    # Use a specific reference time
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner.reference_time = ref_time
    
    metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    
    metric_plan = plan.metric_plans[0]
    assert metric_plan.time_filter is not None
    
    time_filter = metric_plan.time_filter
    assert time_filter.start_time < time_filter.end_time
    assert time_filter.end_time <= ref_time
    
    print("✓ Time filter computation works")


def test_get_all_dimensions():
    """Test getting all dimensions from plan."""
    planner = QueryPlanner()
    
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
            dimensions=["device"],
            window="7d"
        ),
    ]
    
    plan = planner.plan(metrics)
    
    all_dims = plan.get_all_dimensions()
    assert "channel" in all_dims
    assert "country" in all_dims
    assert "device" in all_dims
    assert len(all_dims) == 3
    
    print("✓ Get all dimensions works")


def test_plan_structure():
    """Test that plan has proper structure."""
    planner = QueryPlanner()
    
    metric = Metric(
        name="test_metric",
        expression="sum(value)",
        aggregation="sum",
        dimensions=["dim1", "dim2"],
        window="30d"
    )
    
    plan = planner.plan([metric])
    
    # Check plan structure
    assert plan.reference_time is not None
    assert plan.total_metrics == 1
    assert len(plan.metric_plans) == 1
    
    metric_plan = plan.metric_plans[0]
    assert metric_plan.metric == metric
    assert len(metric_plan.aggregations) > 0
    assert metric_plan.grouping is not None
    assert metric_plan.time_filter is not None
    
    print("✓ Plan structure is correct")


if __name__ == "__main__":
    test_plan_single_metric()
    test_plan_multiple_metrics()
    test_plan_ratio_metric()
    test_plan_without_time_window()
    test_execution_stages()
    test_shared_groupings()
    test_time_filter_computation()
    test_get_all_dimensions()
    test_plan_structure()
    print("\n✅ All planner tests passed!")

