"""
Example demonstrating the MetricForge CLI.

This shows how to use the CLI to register metrics, execute queries,
and manage your analytics data.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def create_sample_data_file():
    """Create a sample data file for CLI testing."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    data = [
        {
            "timestamp": (base_time - timedelta(days=1)).isoformat(),
            "channel": "email",
            "country": "US",
            "revenue": 100.0,
            "sessions": 10,
            "purchases": 2
        },
        {
            "timestamp": (base_time - timedelta(days=2)).isoformat(),
            "channel": "email",
            "country": "US",
            "revenue": 150.0,
            "sessions": 15,
            "purchases": 3
        },
        {
            "timestamp": (base_time - timedelta(days=1)).isoformat(),
            "channel": "social",
            "country": "UK",
            "revenue": 200.0,
            "sessions": 20,
            "purchases": 4
        },
        {
            "timestamp": (base_time - timedelta(days=3)).isoformat(),
            "channel": "social",
            "country": "UK",
            "revenue": 180.0,
            "sessions": 18,
            "purchases": 3
        },
    ]
    
    data_file = Path(__file__).parent / "sample_data.json"
    with open(data_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    return str(data_file)


def main():
    """Demonstrate CLI usage."""
    print("=" * 70)
    print("MetricForge CLI Examples")
    print("=" * 70)
    print("\nThis demonstrates the CLI commands for managing metrics and queries.")
    
    # Create sample data file
    data_file = create_sample_data_file()
    print(f"\n✓ Created sample data file: {data_file}")
    
    print("\n" + "=" * 70)
    print("CLI Command Examples")
    print("=" * 70)
    
    print("\n1. Register a metric:")
    print("   metricforge metrics register revenue \\")
    print("     --expression 'revenue' \\")
    print("     --aggregation 'sum' \\")
    print("     --dimensions channel country \\")
    print("     --window '7d' \\")
    print("     --description 'Total revenue'")
    
    print("\n2. List all registered metrics:")
    print("   metricforge metrics list")
    
    print("\n3. Show metric details:")
    print("   metricforge metrics show revenue")
    
    print("\n4. Execute a query:")
    print("   metricforge query revenue \\")
    print("     --data sample_data.json \\")
    print("     --dimensions channel \\")
    print("     --time-window '7d'")
    
    print("\n5. Query with date range:")
    print("   metricforge query revenue \\")
    print("     --data sample_data.json \\")
    print("     --start-date '2024-01-01' \\")
    print("     --end-date '2024-01-31'")
    
    print("\n6. Query multiple metrics:")
    print("   metricforge query revenue sessions \\")
    print("     --data sample_data.json \\")
    print("     --dimensions channel country")
    
    print("\n7. Output as JSON:")
    print("   metricforge query revenue \\")
    print("     --data sample_data.json \\")
    print("     --output json")
    
    print("\n8. Register a dimension:")
    print("   metricforge dimensions register channel \\")
    print("     --dtype string \\")
    print("     --description 'Marketing channel'")
    
    print("\n9. List dimensions:")
    print("   metricforge dimensions list")
    
    print("\n10. Delete a metric:")
    print("    metricforge metrics delete revenue")
    
    print("\n" + "=" * 70)
    print("Try running these commands!")
    print("=" * 70)
    print(f"\nSample data file: {data_file}")
    print("\nNote: The CLI stores metrics in ~/.metricforge/metrics.json")


if __name__ == "__main__":
    main()

