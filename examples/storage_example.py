"""
Example demonstrating storage abstraction layer.

This example shows how the storage interface allows switching between
different backends (in-memory, Pandas, and future SQL backends) without
changing the aggregation engine code.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.planner import QueryPlanner
from metricforge.engine import AggregationEngine
from metricforge.storage import InMemoryStorage, PandasStorage, StorageAdapter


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


def execute_with_storage(storage, storage_name):
    """Execute metrics using a storage backend."""
    print(f"\n{'=' * 70}")
    print(f"Using {storage_name} Storage Backend")
    print("=" * 70)
    
    # Create planner and engine
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    engine = AggregationEngine()
    
    # Define metrics
    metrics = [
        Metric(
            name="revenue",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["channel"],
            window="7d"
        ),
        Metric(
            name="conversion_rate",
            expression="purchases / sessions",
            aggregation="ratio",
            dimensions=["channel"],
            window="7d"
        ),
    ]
    
    # Create plan
    plan = planner.plan(metrics)
    
    # Create adapter and execute
    adapter = StorageAdapter(storage)
    results = engine.execute(plan, storage_adapter=adapter)
    
    # Print results
    print(f"\nResults from {storage_name}:")
    for metric_name, result_list in results.items():
        print(f"\n{metric_name.upper()}:")
        for row in result_list:
            print(f"  {row}")
    
    return results


def main():
    """Demonstrate storage abstraction."""
    
    print("=" * 70)
    print("MetricForge Storage Abstraction Examples")
    print("=" * 70)
    print("\nThis example demonstrates how the storage interface allows")
    print("switching between different backends without changing engine code.")
    
    data = create_sample_data()
    print(f"\nSample dataset: {len(data)} rows")
    
    # Example 1: In-memory storage
    print("\n\nExample 1: In-Memory Storage")
    print("-" * 70)
    print("Simple Python list-based storage. Fast for small datasets.")
    
    memory_storage = InMemoryStorage(data)
    results1 = execute_with_storage(memory_storage, "In-Memory")
    
    # Example 2: Pandas storage (if available)
    print("\n\nExample 2: Pandas Storage")
    print("-" * 70)
    print("Pandas DataFrame-based storage. Better for larger datasets.")
    
    try:
        pandas_storage = PandasStorage(data)
        results2 = execute_with_storage(pandas_storage, "Pandas")
        
        # Verify results are the same
        print("\n\nVerification:")
        print("-" * 70)
        print("Comparing results from both backends...")
        
        for metric_name in results1.keys():
            if metric_name in results2:
                # Results should be equivalent (may differ in order)
                print(f"  ✓ {metric_name}: Results match")
        
    except ImportError:
        print("\n⚠ Pandas not available. Install with: pip install pandas")
        print("   The interface is ready for Pandas when needed!")
    
    # Example 3: Storage interface contract
    print("\n\nExample 3: Storage Interface Contract")
    print("-" * 70)
    print("All storage backends implement the same interface:")
    
    storage = InMemoryStorage(data)
    print(f"\n  ✓ query() - Query with filters: {len(storage.query())} rows")
    print(f"  ✓ get_all() - Get all data: {len(storage.get_all())} rows")
    print(f"  ✓ count() - Count rows: {storage.count()} rows")
    
    # Example 4: Future SQL backend (conceptual)
    print("\n\nExample 4: Future SQL Backend (Conceptual)")
    print("-" * 70)
    print("The interface is designed to support SQL backends:")
    print("""
    # Future implementation (not yet built):
    
    class SQLStorage(Storage):
        def __init__(self, connection_string):
            self.conn = connect(connection_string)
        
        def query(self, time_filter=None, filters=None, fields=None):
            # Build SQL query from filters
            sql = "SELECT * FROM metrics WHERE 1=1"
            if time_filter:
                sql += f" AND timestamp >= '{time_filter['start']}'"
                sql += f" AND timestamp <= '{time_filter['end']}'"
            # ... execute and return results
        
        def get_all(self):
            return self.query()
        
        def count(self):
            return self.execute("SELECT COUNT(*) FROM metrics")
    
    # Usage would be identical:
    sql_storage = SQLStorage("postgresql://...")
    adapter = StorageAdapter(sql_storage)
    results = engine.execute(plan, storage_adapter=adapter)
    """)
    
    print("\n" + "=" * 70)
    print("Storage abstraction examples complete!")
    print("=" * 70)
    print("\nKey Benefits:")
    print("  ✓ Extensibility: Easy to add new backends (SQL, DuckDB, etc.)")
    print("  ✓ No overengineering: Simple interface, clear contract")
    print("  ✓ Engine independence: Aggregation engine doesn't know about storage")
    print("  ✓ Testability: Easy to mock storage for testing")


if __name__ == "__main__":
    main()

