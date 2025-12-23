"""
Tests for storage abstraction layer.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.storage import InMemoryStorage, PandasStorage, StorageAdapter
from metricforge.planner.models import TimeFilter


def create_sample_data():
    """Create sample data for testing."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "country": "US", "revenue": 100},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "country": "US", "revenue": 150},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", "country": "US", "revenue": 200},
        {"timestamp": base_time - timedelta(days=8), "channel": "email", "country": "US", "revenue": 50},  # Outside 7d
    ]


def test_in_memory_storage_basic():
    """Test basic in-memory storage operations."""
    storage = InMemoryStorage()
    
    # Add data
    storage.add({"timestamp": datetime.now(timezone.utc), "value": 100})
    storage.add_batch([{"timestamp": datetime.now(timezone.utc), "value": 200}])
    
    assert storage.count() == 2
    assert len(storage.get_all()) == 2
    
    print("✓ In-memory storage basic operations work")


def test_in_memory_storage_query():
    """Test in-memory storage querying."""
    storage = InMemoryStorage(create_sample_data())
    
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
    
    print("✓ In-memory storage querying works")


def test_pandas_storage_basic():
    """Test basic pandas storage operations."""
    try:
        storage = PandasStorage()
        
        # Add data
        storage.add({"timestamp": datetime.now(timezone.utc), "value": 100})
        storage.add_batch([{"timestamp": datetime.now(timezone.utc), "value": 200}])
        
        assert storage.count() == 2
        assert len(storage.get_all()) == 2
        
        print("✓ Pandas storage basic operations work")
    except ImportError:
        print("⚠ Pandas not available, skipping pandas storage test")


def test_pandas_storage_query():
    """Test pandas storage querying."""
    try:
        storage = PandasStorage(create_sample_data())
        
        # Query with time filter
        base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        start = base_time - timedelta(days=7)
        end = base_time
        
        results = storage.query(time_filter={"start": start, "end": end})
        
        # Should exclude the 8-day-old row
        assert len(results) == 3
        
        # Query with field filter
        results = storage.query(filters=[{"field": "channel", "operator": "equals", "value": "email"}])
        assert len(results) == 3
        
        print("✓ Pandas storage querying works")
    except ImportError:
        print("⚠ Pandas not available, skipping pandas storage query test")


def test_storage_adapter():
    """Test storage adapter."""
    storage = InMemoryStorage(create_sample_data())
    adapter = StorageAdapter(storage)
    
    # Test with time filter
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    time_filter = TimeFilter(
        start_time=base_time - timedelta(days=7),
        end_time=base_time,
        field="timestamp"
    )
    
    results = adapter.get_data_for_plan(time_filter=time_filter)
    assert len(results) == 3
    
    # Test get all
    all_data = adapter.get_all_data()
    assert len(all_data) == 4
    
    print("✓ Storage adapter works")


def test_storage_interface():
    """Test that storage backends implement the interface correctly."""
    storage = InMemoryStorage(create_sample_data())
    
    # Test interface methods
    assert hasattr(storage, "query")
    assert hasattr(storage, "get_all")
    assert hasattr(storage, "count")
    
    # Test they return expected types
    results = storage.query()
    assert isinstance(results, list)
    assert all(isinstance(r, dict) for r in results)
    
    all_data = storage.get_all()
    assert isinstance(all_data, list)
    
    count = storage.count()
    assert isinstance(count, int)
    
    print("✓ Storage interface contract works")


if __name__ == "__main__":
    test_in_memory_storage_basic()
    test_in_memory_storage_query()
    test_pandas_storage_basic()
    test_pandas_storage_query()
    test_storage_adapter()
    test_storage_interface()
    print("\n✅ All storage tests passed!")

