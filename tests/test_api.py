"""
Tests for MetricForge public API.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge import MetricForge, query
from metricforge.core import Metric


def create_sample_data():
    """Create sample data for testing."""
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


def test_basic_query():
    """Test basic query API."""
    data = create_sample_data()
    # Use consistent reference time matching test data
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="7d"
    )
    
    assert "revenue" in results
    assert len(results["revenue"]) > 0
    
    print("✓ Basic query API works")


def test_query_with_metric_objects():
    """Test query with Metric objects."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    results = mf.query(metrics=[metric])
    
    assert "revenue" in results
    print("✓ Query with Metric objects works")


def test_query_multiple_metrics():
    """Test querying multiple metrics."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    results = mf.query(
        metrics=["revenue", "sessions"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        sessions={"expression": "count(session_id)", "aggregation": "count"},
        dimensions=["channel"],
        time_window="7d"
    )
    
    assert "revenue" in results
    assert "sessions" in results
    print("✓ Multiple metrics query works")


def test_query_with_date_range():
    """Test query with date range."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    start = base_time - timedelta(days=7)
    end = base_time
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        start_date=start,
        end_date=end
    )
    
    assert "revenue" in results
    print("✓ Query with date range works")


def test_query_with_string_dates():
    """Test query with string dates."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    results = mf.query(
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        start_date="2024-01-08",
        end_date="2024-01-15"
    )
    
    assert "revenue" in results
    print("✓ Query with string dates works")


def test_convenience_function():
    """Test convenience query function."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    results = query(
        data=data,
        metrics=["revenue"],
        revenue={"expression": "sum(revenue)", "aggregation": "sum"},
        dimensions=["channel"],
        time_window="7d",
        reference_time=base_time
    )
    
    assert "revenue" in results
    print("✓ Convenience query function works")


def test_add_data():
    """Test adding data to storage."""
    mf = MetricForge()
    
    mf.add_data({"timestamp": datetime.now(timezone.utc), "value": 100})
    mf.add_data([{"timestamp": datetime.now(timezone.utc), "value": 200}])
    
    assert mf.storage.count() == 2
    print("✓ Add data works")


def test_ratio_metric():
    """Test ratio metric query."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    results = mf.query(
        metrics=["conversion_rate"],
        conversion_rate={
            "expression": "purchases / sessions",
            "aggregation": "ratio"
        },
        dimensions=["channel"],
        time_window="7d"
    )
    
    assert "conversion_rate" in results
    assert len(results["conversion_rate"]) > 0
    
    # Check that ratio is computed
    for row in results["conversion_rate"]:
        assert "conversion_rate" in row
        assert isinstance(row["conversion_rate"], (int, float)) or row["conversion_rate"] is None
    
    print("✓ Ratio metric query works")


if __name__ == "__main__":
    test_basic_query()
    test_query_with_metric_objects()
    test_query_multiple_metrics()
    test_query_with_date_range()
    test_query_with_string_dates()
    test_convenience_function()
    test_add_data()
    test_ratio_metric()
    print("\n✅ All API tests passed!")

