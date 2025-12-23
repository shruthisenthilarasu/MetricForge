"""
Example demonstrating DuckDB SQL storage backend.

This example shows how the DuckDB backend translates query plans into SQL
and executes them efficiently, providing a powerful SQL-based storage solution.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from metricforge.storage import DuckDBStorage, StorageAdapter
    from metricforge.core import Metric
    from metricforge.planner import QueryPlanner
    from metricforge.engine import AggregationEngine
    DUCKDB_AVAILABLE = True
except ImportError as e:
    DUCKDB_AVAILABLE = False
    print(f"DuckDB not available: {e}")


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
            header = " | ".join(f"{k:>20}" for k in keys)
            print(f"  {header}")
            print(f"  {'-' * len(header)}")
            
            # Print rows
            for row in result_list:
                values = " | ".join(f"{str(v):>20}" for v in row.values())
                print(f"  {values}")


def main():
    """Demonstrate DuckDB storage backend."""
    
    if not DUCKDB_AVAILABLE:
        print("=" * 70)
        print("DuckDB Storage Backend Example")
        print("=" * 70)
        print("\n⚠ DuckDB is not installed.")
        print("Install it with: pip install duckdb")
        print("\nThis backend provides:")
        print("  ✓ SQL query generation from query plans")
        print("  ✓ Efficient analytical queries")
        print("  ✓ Embedded database (no server required)")
        print("  ✓ Fast filtering and aggregation")
        return
    
    print("=" * 70)
    print("MetricForge DuckDB SQL Storage Backend Example")
    print("=" * 70)
    print("\nThis example demonstrates SQL query generation and execution")
    print("using DuckDB, an embedded analytical database.")
    
    data = create_sample_data()
    print(f"\nSample dataset: {len(data)} rows")
    
    # Example 1: Basic DuckDB operations
    print("\n\nExample 1: Basic DuckDB Operations")
    print("-" * 70)
    
    with DuckDBStorage(in_memory=True) as storage:
        storage.add_batch(data)
        
        print(f"  ✓ Stored {storage.count()} rows in DuckDB")
        print(f"  ✓ Table name: {storage.table_name}")
        
        # Show SQL query
        print("\n  Generated SQL for time-filtered query:")
        base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        start = base_time - timedelta(days=7)
        end = base_time
        
        # Manually show what SQL would be generated
        print(f"  SELECT * FROM metrics")
        print(f"  WHERE timestamp >= '{start.isoformat()}'")
        print(f"    AND timestamp <= '{end.isoformat()}'")
    
    # Example 2: SQL query generation
    print("\n\nExample 2: SQL Query Generation")
    print("-" * 70)
    
    with DuckDBStorage(in_memory=True) as storage:
        storage.add_batch(data)
        
        # Execute raw SQL
        print("\n  Raw SQL Query: Revenue by channel")
        sql = """
        SELECT channel, SUM(revenue) as total_revenue, COUNT(*) as row_count
        FROM metrics
        GROUP BY channel
        """
        results = storage.execute_sql(sql)
        
        print(f"\n  Results:")
        for row in results:
            print(f"    {row['channel']}: ${row['total_revenue']:.2f} ({row['row_count']} rows)")
    
    # Example 3: Integration with query planner and engine
    print("\n\nExample 3: SQL Backend with Query Planner & Engine")
    print("-" * 70)
    print("Translating query plans into SQL and executing them:")
    
    with DuckDBStorage(in_memory=True) as storage:
        storage.add_batch(data)
        
        # Create metrics
        ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
        planner = QueryPlanner(reference_time=ref_time)
        engine = AggregationEngine()
        
        metrics = [
            Metric(
                name="revenue",
                expression="sum(revenue)",
                aggregation="sum",
                dimensions=["channel", "country"],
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
        
        print(f"\n  Execution Plan:")
        print(f"    Metrics: {plan.total_metrics}")
        print(f"    Stages: {len(plan.execution_stages)}")
        
        # Show what SQL would be generated for each metric
        for metric_plan in plan.metric_plans:
            print(f"\n  Metric: {metric_plan.metric.name}")
            if metric_plan.time_filter:
                print(f"    Time filter: {metric_plan.time_filter.start_time.date()} to {metric_plan.time_filter.end_time.date()}")
            print(f"    Grouping: {', '.join(metric_plan.grouping.dimensions) or 'none'}")
            print(f"    Aggregations: {len(metric_plan.aggregations)}")
        
        # Execute with storage adapter
        adapter = StorageAdapter(storage)
        results = engine.execute(plan, storage_adapter=adapter)
        
        print("\n  Execution Results:")
        print_results(results)
    
    # Example 4: Performance comparison concept
    print("\n\nExample 4: SQL Query Performance")
    print("-" * 70)
    print("DuckDB provides efficient SQL execution:")
    print("  ✓ Indexed queries for fast filtering")
    print("  ✓ Optimized aggregations")
    print("  ✓ Columnar storage for analytical workloads")
    print("  ✓ No need to load all data into memory")
    
    # Example 5: Advanced SQL features
    print("\n\nExample 5: Advanced SQL Capabilities")
    print("-" * 70)
    
    with DuckDBStorage(in_memory=True) as storage:
        storage.add_batch(data)
        
        # Show advanced SQL queries
        print("\n  Complex SQL Query: Revenue trends")
        sql = """
        SELECT 
            channel,
            country,
            SUM(revenue) as total_revenue,
            AVG(revenue) as avg_revenue,
            COUNT(*) as transaction_count
        FROM metrics
        WHERE timestamp >= '2024-01-08T12:00:00+00:00'
          AND timestamp <= '2024-01-15T12:00:00+00:00'
        GROUP BY channel, country
        ORDER BY total_revenue DESC
        """
        
        results = storage.execute_sql(sql)
        print("\n  Results:")
        for row in results:
            print(f"    {row['channel']:>10} | {row['country']:>5} | "
                  f"${row['total_revenue']:>10.2f} | ${row['avg_revenue']:>8.2f} | "
                  f"{row['transaction_count']:>3} transactions")
    
    print("\n" + "=" * 70)
    print("DuckDB SQL backend examples complete!")
    print("=" * 70)
    print("\nKey Benefits:")
    print("  ✓ SQL query generation from abstract plans")
    print("  ✓ Efficient execution with DuckDB")
    print("  ✓ Embedded database (no server setup)")
    print("  ✓ Fast analytical queries")
    print("  ✓ Same interface as other storage backends")
    print("\nThis demonstrates:")
    print("  • Ability to work with SQL databases")
    print("  • Query plan translation to SQL")
    print("  • Production-ready storage backend")
    print("  • Extensibility of the storage interface")


if __name__ == "__main__":
    main()

