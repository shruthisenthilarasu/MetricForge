"""
Example demonstrating MetricForge plugin system.

This example shows how to create and register custom plugins for
extending MetricForge with custom aggregation functions and metric logic.
"""

import sys
import os
import statistics
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.plugins import (
    AggregationPlugin,
    MetricLogicPlugin,
    PluginMetadata,
    get_registry,
)
from metricforge import MetricForge


# Example 1: Custom Aggregation Plugin
class MedianPlugin(AggregationPlugin):
    """Plugin for computing median aggregation."""
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="median_aggregation",
            version="1.0.0",
            description="Computes median value aggregation",
            author="MetricForge",
            tags=["statistics", "aggregation"]
        )
    
    @property
    def aggregation_name(self) -> str:
        return "median"
    
    def aggregate(self, values: list, distinct: bool = False) -> float:
        """Compute median of values."""
        if not values:
            return None
        
        if distinct:
            values = list(set(values))
        
        return statistics.median(values)
    
    def validate(self) -> list:
        """Validate plugin."""
        errors = []
        if not self.aggregation_name:
            errors.append("Aggregation name required")
        return errors


# Example 2: Custom Aggregation Plugin - Standard Deviation
class StdDevPlugin(AggregationPlugin):
    """Plugin for computing standard deviation."""
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="stddev_aggregation",
            version="1.0.0",
            description="Computes standard deviation",
            tags=["statistics", "aggregation"]
        )
    
    @property
    def aggregation_name(self) -> str:
        return "stddev"
    
    def aggregate(self, values: list, distinct: bool = False) -> float:
        """Compute standard deviation."""
        if not values or len(values) < 2:
            return None
        
        if distinct:
            values = list(set(values))
        
        return statistics.stdev(values)
    
    def validate(self) -> list:
        return []


# Example 3: Custom Metric Logic Plugin
class CustomRevenuePlugin(MetricLogicPlugin):
    """Plugin for custom revenue calculation with business logic."""
    
    @property
    def metadata(self):
        return PluginMetadata(
            name="custom_revenue_logic",
            version="1.0.0",
            description="Custom revenue calculation with discounts and taxes",
            tags=["business", "revenue"]
        )
    
    @property
    def metric_name(self) -> str:
        return "adjusted_revenue"
    
    def compute(self, data: list, context: dict) -> float:
        """Compute adjusted revenue with business rules."""
        total = 0.0
        
        for row in data:
            revenue = row.get("revenue", 0)
            discount = row.get("discount", 0)
            tax = row.get("tax", 0)
            
            # Custom business logic
            adjusted = revenue * (1 - discount) + tax
            total += adjusted
        
        return total
    
    def validate(self) -> list:
        return []


def create_sample_data():
    """Create sample data."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", 
         "revenue": 100.0, "sessions": 10, "value": 50},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", 
         "revenue": 150.0, "sessions": 15, "value": 75},
        {"timestamp": base_time - timedelta(days=3), "channel": "social", 
         "revenue": 200.0, "sessions": 20, "value": 100},
    ]


def main():
    """Demonstrate plugin system."""
    
    print("=" * 70)
    print("MetricForge Plugin System Examples")
    print("=" * 70)
    print("\nThis demonstrates the extensible plugin architecture.")
    
    registry = get_registry()
    
    # Example 1: Register custom aggregation plugins
    print("\n\nExample 1: Registering Custom Aggregation Plugins")
    print("-" * 70)
    
    median_plugin = MedianPlugin()
    stddev_plugin = StdDevPlugin()
    
    registry.register(median_plugin)
    registry.register(stddev_plugin)
    
    print(f"✓ Registered {registry.count()} plugins")
    print(f"  Aggregation plugins: {registry.list_aggregation_plugins()}")
    
    # Example 2: Use custom aggregation in metrics
    print("\n\nExample 2: Using Custom Aggregation in Metrics")
    print("-" * 70)
    
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    # Use custom median aggregation
    results = mf.query(
        metrics=["median_value"],
        median_value={
            "expression": "value",
            "aggregation": "median"  # Custom aggregation!
        },
        dimensions=["channel"],
        time_window="7d"
    )
    
    print("Results using custom 'median' aggregation:")
    for metric_name, result_list in results.items():
        for row in result_list:
            print(f"  {row}")
    
    # Example 3: List and discover plugins
    print("\n\nExample 3: Plugin Discovery and Listing")
    print("-" * 70)
    
    all_plugins = registry.list_plugins()
    print(f"Total plugins: {len(all_plugins)}")
    for plugin_meta in all_plugins:
        print(f"  - {plugin_meta.name} (v{plugin_meta.version})")
        if plugin_meta.tags:
            print(f"    Tags: {', '.join(plugin_meta.tags)}")
    
    # List by tag
    print("\nPlugins tagged 'statistics':")
    stats_plugins = registry.list_plugins(tag="statistics")
    for plugin_meta in stats_plugins:
        print(f"  - {plugin_meta.name}")
    
    # Example 4: Plugin validation
    print("\n\nExample 4: Plugin Validation")
    print("-" * 70)
    
    class InvalidPlugin(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="invalid", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return ""  # Invalid: empty name
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return ["Empty aggregation name"]  # Will fail validation
    
    invalid = InvalidPlugin()
    try:
        registry.register(invalid)
        print("❌ Should have failed validation")
    except ValueError as e:
        print(f"✓ Validation caught error: {e}")
    
    # Example 5: Custom metric logic plugin
    print("\n\nExample 5: Custom Metric Logic Plugin")
    print("-" * 70)
    
    # Add data with discount and tax fields
    data_with_adjustments = [
        {"timestamp": base_time - timedelta(days=1), "channel": "email",
         "revenue": 100.0, "discount": 0.1, "tax": 5.0},
        {"timestamp": base_time - timedelta(days=2), "channel": "email",
         "revenue": 150.0, "discount": 0.05, "tax": 7.5},
    ]
    
    revenue_plugin = CustomRevenuePlugin()
    registry.register(revenue_plugin)
    
    print(f"✓ Registered metric logic plugin: {revenue_plugin.metric_name}")
    print(f"  Available metric plugins: {registry.list_metric_plugins()}")
    
    # Example 6: Plugin lookup
    print("\n\nExample 6: Plugin Lookup")
    print("-" * 70)
    
    median_plugin = registry.get_aggregation_plugin("median")
    if median_plugin:
        print(f"✓ Found median plugin: {median_plugin.metadata.name}")
        print(f"  Description: {median_plugin.metadata.description}")
    
    # Example 7: Unregister plugin
    print("\n\nExample 7: Unregistering Plugins")
    print("-" * 70)
    
    print(f"Plugins before unregister: {registry.count()}")
    registry.unregister("stddev_aggregation")
    print(f"Plugins after unregister: {registry.count()}")
    print(f"Available aggregations: {registry.list_aggregation_plugins()}")
    
    # Example 8: Real-world usage pattern
    print("\n\nExample 8: Real-World Plugin Usage Pattern")
    print("-" * 70)
    print("""
    # In your application:
    
    # 1. Define custom plugins
    class MyCustomAggregation(AggregationPlugin):
        # ... implementation
    
    # 2. Register at startup
    from metricforge.plugins import get_registry
    registry = get_registry()
    registry.register(MyCustomAggregation())
    
    # 3. Use in metrics
    mf = MetricForge(data=my_data)
    results = mf.query(
        metrics=["my_metric"],
        my_metric={
            "expression": "value",
            "aggregation": "my_custom_aggregation"  # Uses plugin!
        }
    )
    
    # 4. Discover plugins at runtime
    available_plugins = registry.list_plugins()
    custom_aggregations = registry.list_aggregation_plugins()
    """)
    
    print("\n" + "=" * 70)
    print("Plugin system examples complete!")
    print("=" * 70)
    print("\nKey Features:")
    print("  ✓ Custom aggregation functions")
    print("  ✓ Custom metric computation logic")
    print("  ✓ Runtime discovery and validation")
    print("  ✓ Tag-based organization")
    print("  ✓ Plugin metadata and versioning")
    print("\nThis makes MetricForge highly extensible!")


if __name__ == "__main__":
    main()

