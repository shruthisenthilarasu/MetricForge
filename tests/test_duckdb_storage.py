"""
Tests for DuckDB storage backend.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from metricforge.storage import DuckDBStorage
    DUCKDB_AVAILABLE = True
except ImportError:
    DUCKDB_AVAILABLE = False
    DuckDBStorage = None


def create_sample_data():
    """Create sample data for testing."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", "revenue": 100.0, "sessions": 10},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", "revenue": 150.0, "sessions": 15},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", "country": "US", "revenue": 200.0, "sessions": 20},
        {"timestamp": base_time - timedelta(days=8), "channel": "email", "country": "US", "revenue": 50.0, "sessions": 5},  # Outside 7d
    ]


def test_duckdb_storage_basic():
    """Test basic DuckDB storage operations."""
    if not DUCKDB_AVAILABLE:
        print("⚠ DuckDB not available, skipping tests")
        return
    
    storage = DuckDBStorage(in_memory=True)
    
    # Add data
    storage.add({"timestamp": datetime.now(timezone.utc), "value": 100, "channel": "test"})
    storage.add_batch([{"timestamp": datetime.now(timezone.utc), "value": 200, "channel": "test"}])
    
    assert storage.count() == 2
    assert len(storage.get_all()) == 2
    
    storage.close()
    print("✓ DuckDB storage basic operations work")


def test_duckdb_storage_query():
    """Test DuckDB storage querying."""
    if not DUCKDB_AVAILABLE:
        print("⚠ DuckDB not available, skipping tests")
        return
    
    data = create_sample_data()
    storage = DuckDBStorage(in_memory=True)
    storage.add_batch(data)
    
    # Query with time filter
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    start = base_time - timedelta(days=7)
    end = base_time
    
    results = storage.query(time_filter={"start": start, "end": end})
    
    # Should exclude the 8-day-old row
    assert len(results) == 3
    
    # Query with field filter
    results = storage.query(filters=[{"field": "channel", "operator": "equals", "value": "email"}])
    assert len(results) == 3  # 3 email rows
    
    storage.close()
    print("✓ DuckDB storage querying works")


def test_duckdb_storage_sql_generation():
    """Test SQL query generation."""
    if not DUCKDB_AVAILABLE:
        print("⚠ DuckDB not available, skipping tests")
        return
    
    storage = DuckDBStorage(in_memory=True)
    storage.add_batch(create_sample_data())
    
    # Test that SQL queries work
    results = storage.execute_sql("SELECT COUNT(*) as count FROM metrics")
    assert results[0]["count"] == 4
    
    results = storage.execute_sql("SELECT channel, SUM(revenue) as total FROM metrics GROUP BY channel")
    assert len(results) == 2
    
    storage.close()
    print("✓ DuckDB SQL generation works")


def test_duckdb_with_engine():
    """Test DuckDB storage with aggregation engine."""
    if not DUCKDB_AVAILABLE:
        print("⚠ DuckDB not available, skipping tests")
        return
    
    from metricforge.core import Metric
    from metricforge.planner import QueryPlanner
    from metricforge.engine import AggregationEngine
    from metricforge.storage import StorageAdapter
    
    # Create storage and add data
    storage = DuckDBStorage(in_memory=True)
    storage.add_batch(create_sample_data())
    
    # Create metric and plan
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    plan = planner.plan([metric])
    
    # Execute with storage adapter
    adapter = StorageAdapter(storage)
    results = engine.execute(plan, storage_adapter=adapter)
    
    assert "revenue" in results
    assert len(results["revenue"]) > 0
    
    storage.close()
    print("✓ DuckDB storage with aggregation engine works")


if __name__ == "__main__":
    test_duckdb_storage_basic()
    test_duckdb_storage_query()
    test_duckdb_storage_sql_generation()
    test_duckdb_with_engine()
    print("\n✅ All DuckDB storage tests passed!")

