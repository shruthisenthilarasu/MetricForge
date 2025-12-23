"""
Tests for aggregation engine.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.planner import QueryPlanner
from metricforge.engine import AggregationEngine


def create_sample_dataset():
    """Create a sample dataset for testing."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", "revenue": 100, "sessions": 10, "purchases": 2},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", "revenue": 150, "sessions": 15, "purchases": 3},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", "country": "US", "revenue": 200, "sessions": 20, "purchases": 4},
        {"timestamp": base_time - timedelta(days=4), "channel": "social", "country": "UK", "revenue": 120, "sessions": 12, "purchases": 2},
        {"timestamp": base_time - timedelta(days=5), "channel": "email", "country": "UK", "revenue": 80, "sessions": 8, "purchases": 1},
        {"timestamp": base_time - timedelta(days=8), "channel": "email", "country": "US", "revenue": 50, "sessions": 5, "purchases": 1},  # Outside 7d window
    ]


def test_simple_sum_aggregation():
    """Test simple sum aggregation."""
    # Use consistent reference time matching test data
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="total_revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=[],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "total_revenue" in results
    assert len(results["total_revenue"]) == 1  # No grouping, one result
    
    result = results["total_revenue"][0]
    # Should sum: 100 + 150 + 200 + 120 + 80 = 650 (excluding the 8-day-old row)
    assert result["total_revenue"] == 650
    
    print("✓ Simple sum aggregation works")


def test_grouped_aggregation():
    """Test aggregation with grouping."""
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="revenue_by_channel",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "revenue_by_channel" in results
    result_list = results["revenue_by_channel"]
    
    # Should have results for each channel
    channel_sums = {r["channel"]: r["revenue_by_channel"] for r in result_list}
    
    # email: 100 + 150 + 80 = 330
    # social: 200 + 120 = 320
    assert channel_sums["email"] == 330
    assert channel_sums["social"] == 320
    
    print("✓ Grouped aggregation works")


def test_multi_dimension_grouping():
    """Test grouping by multiple dimensions."""
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="revenue_by_channel_country",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "revenue_by_channel_country" in results
    result_list = results["revenue_by_channel_country"]
    
    # Should have results for each channel+country combination
    keyed_results = {(r["channel"], r["country"]): r["revenue_by_channel_country"] 
                     for r in result_list}
    
    assert keyed_results[("email", "US")] == 250  # 100 + 150
    assert keyed_results[("email", "UK")] == 80
    assert keyed_results[("social", "US")] == 200
    assert keyed_results[("social", "UK")] == 120
    
    print("✓ Multi-dimension grouping works")


def test_count_aggregation():
    """Test count aggregation."""
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="session_count",
        expression="count(session_id)",
        aggregation="count",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "session_count" in results
    result_list = results["session_count"]
    
    # Count sessions by channel (using sessions field as proxy)
    channel_counts = {r["channel"]: r["session_count"] for r in result_list}
    
    # email: 3 rows, social: 2 rows
    assert channel_counts["email"] == 3
    assert channel_counts["social"] == 2
    
    print("✓ Count aggregation works")


def test_average_aggregation():
    """Test average aggregation."""
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="avg_revenue",
        expression="average(revenue)",
        aggregation="average",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "avg_revenue" in results
    result_list = results["avg_revenue"]
    
    channel_avgs = {r["channel"]: r["avg_revenue"] for r in result_list}
    
    # email: (100 + 150 + 80) / 3 = 110
    # social: (200 + 120) / 2 = 160
    assert abs(channel_avgs["email"] - 110.0) < 0.01
    assert abs(channel_avgs["social"] - 160.0) < 0.01
    
    print("✓ Average aggregation works")


def test_ratio_metric():
    """Test ratio metric computation."""
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "conversion_rate" in results
    result_list = results["conversion_rate"]
    
    channel_rates = {r["channel"]: r["conversion_rate"] for r in result_list}
    
    # email: purchases = 2+3+1=6, sessions = 10+15+8=33, rate = 6/33 ≈ 0.182
    # social: purchases = 4+2=6, sessions = 20+12=32, rate = 6/32 = 0.1875
    assert abs(channel_rates["email"] - (6/33)) < 0.01
    assert abs(channel_rates["social"] - (6/32)) < 0.01
    
    print("✓ Ratio metric computation works")


def test_time_filter():
    """Test time window filtering."""
    planner = QueryPlanner()
    engine = AggregationEngine()
    
    # Use a specific reference time
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner.reference_time = ref_time
    
    metric = Metric(
        name="revenue_7d",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=[],
        window="7d"
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    result = results["revenue_7d"][0]
    
    # Should exclude the row from 8 days ago
    # Sum: 100 + 150 + 200 + 120 + 80 = 650
    assert result["revenue_7d"] == 650
    
    print("✓ Time filter works")


def test_no_time_window():
    """Test metric without time window."""
    planner = QueryPlanner()
    engine = AggregationEngine()
    
    metric = Metric(
        name="total_revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"]
        # No time window
    )
    
    plan = planner.plan([metric])
    dataset = create_sample_dataset()
    
    results = engine.execute(plan, dataset)
    
    assert "total_revenue" in results
    result_list = results["total_revenue"]
    
    # Should include all rows (no time filter)
    channel_sums = {r["channel"]: r["total_revenue"] for r in result_list}
    
    # email: 100 + 150 + 80 + 50 = 380 (includes 8-day-old row)
    # social: 200 + 120 = 320
    assert channel_sums["email"] == 380
    assert channel_sums["social"] == 320
    
    print("✓ No time window works")


def test_empty_dataset():
    """Test execution with empty dataset."""
    planner = QueryPlanner()
    engine = AggregationEngine()
    
    metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    results = engine.execute(plan, [])
    
    assert "revenue" in results
    assert len(results["revenue"]) == 0
    
    print("✓ Empty dataset handling works")


if __name__ == "__main__":
    test_simple_sum_aggregation()
    test_grouped_aggregation()
    test_multi_dimension_grouping()
    test_count_aggregation()
    test_average_aggregation()
    test_ratio_metric()
    test_time_filter()
    test_no_time_window()
    test_empty_dataset()
    print("\n✅ All engine tests passed!")

