"""
Tests for plugin system.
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


def test_aggregation_plugin():
    """Test custom aggregation plugin."""
    registry = get_registry()
    registry.clear()
    
    class TestMedianPlugin(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="test_median", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return "median"
        
        def aggregate(self, values, distinct=False):
            if not values:
                return None
            return statistics.median(values)
        
        def validate(self) -> list:
            return []
    
    plugin = TestMedianPlugin()
    registry.register(plugin)
    
    assert registry.get_aggregation_plugin("median") == plugin
    assert "median" in registry.list_aggregation_plugins()
    
    # Test aggregation
    result = plugin.aggregate([1, 2, 3, 4, 5])
    assert result == 3.0
    
    registry.clear()
    print("✓ Aggregation plugin works")


def test_plugin_validation():
    """Test plugin validation."""
    registry = get_registry()
    registry.clear()
    
    class InvalidPlugin(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="invalid", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return ""  # Invalid
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return ["Empty name"]
    
    plugin = InvalidPlugin()
    
    try:
        registry.register(plugin)
        assert False, "Should have raised ValueError"
    except ValueError:
        pass
    
    registry.clear()
    print("✓ Plugin validation works")


def test_plugin_name_conflict():
    """Test plugin name conflict detection."""
    registry = get_registry()
    registry.clear()
    
    class Plugin1(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="test_plugin", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return "test_agg"
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return []
    
    class Plugin2(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="test_plugin", version="1.0.0")  # Same name
        
        @property
        def aggregation_name(self) -> str:
            return "test_agg2"
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return []
    
    registry.register(Plugin1())
    
    try:
        registry.register(Plugin2())
        assert False, "Should have raised ValueError for name conflict"
    except ValueError:
        pass
    
    registry.clear()
    print("✓ Plugin name conflict detection works")


def test_plugin_with_engine():
    """Test plugin integration with aggregation engine."""
    registry = get_registry()
    registry.clear()
    
    class MedianPlugin(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="median_plugin", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return "median"
        
        def aggregate(self, values, distinct=False):
            if not values:
                return None
            return statistics.median(values)
        
        def validate(self) -> list:
            return []
    
    registry.register(MedianPlugin())
    
    # Use in query
    data = [
        {"timestamp": datetime.now(timezone.utc) - timedelta(days=1), 
         "channel": "email", "value": 10},
        {"timestamp": datetime.now(timezone.utc) - timedelta(days=2), 
         "channel": "email", "value": 20},
        {"timestamp": datetime.now(timezone.utc) - timedelta(days=3), 
         "channel": "email", "value": 30},
    ]
    
    mf = MetricForge(data=data)
    results = mf.query(
        metrics=["median_value"],
        median_value={"expression": "value", "aggregation": "median"},
        dimensions=["channel"],
        time_window="7d"
    )
    
    assert "median_value" in results
    assert len(results["median_value"]) > 0
    
    registry.clear()
    print("✓ Plugin integration with engine works")


def test_plugin_listing():
    """Test plugin listing and discovery."""
    registry = get_registry()
    registry.clear()
    
    class Plugin1(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(
                name="plugin1",
                version="1.0.0",
                tags=["stats", "math"]
            )
        
        @property
        def aggregation_name(self) -> str:
            return "agg1"
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return []
    
    class Plugin2(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(
                name="plugin2",
                version="1.0.0",
                tags=["stats"]
            )
        
        @property
        def aggregation_name(self) -> str:
            return "agg2"
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return []
    
    registry.register(Plugin1())
    registry.register(Plugin2())
    
    # List all
    all_plugins = registry.list_plugins()
    assert len(all_plugins) == 2
    
    # List by tag
    stats_plugins = registry.list_plugins(tag="stats")
    assert len(stats_plugins) == 2
    
    math_plugins = registry.list_plugins(tag="math")
    assert len(math_plugins) == 1
    
    registry.clear()
    print("✓ Plugin listing works")


def test_plugin_unregister():
    """Test plugin unregistration."""
    registry = get_registry()
    registry.clear()
    
    class TestPlugin(AggregationPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="test", version="1.0.0")
        
        @property
        def aggregation_name(self) -> str:
            return "test_agg"
        
        def aggregate(self, values, distinct=False):
            return 0
        
        def validate(self) -> list:
            return []
    
    plugin = TestPlugin()
    registry.register(plugin)
    assert registry.count() == 1
    
    result = registry.unregister("test")
    assert result is True
    assert registry.count() == 0
    
    result = registry.unregister("nonexistent")
    assert result is False
    
    registry.clear()
    print("✓ Plugin unregistration works")


def test_metric_logic_plugin():
    """Test metric logic plugin."""
    registry = get_registry()
    registry.clear()
    
    class CustomMetricPlugin(MetricLogicPlugin):
        @property
        def metadata(self):
            return PluginMetadata(name="custom_metric", version="1.0.0")
        
        @property
        def metric_name(self) -> str:
            return "custom_metric"
        
        def compute(self, data, context):
            return sum(row.get("value", 0) for row in data) * 2
        
        def validate(self) -> list:
            return []
    
    plugin = CustomMetricPlugin()
    registry.register(plugin)
    
    assert registry.get_metric_plugin("custom_metric") == plugin
    assert "custom_metric" in registry.list_metric_plugins()
    
    registry.clear()
    print("✓ Metric logic plugin works")


if __name__ == "__main__":
    test_aggregation_plugin()
    test_plugin_validation()
    test_plugin_name_conflict()
    test_plugin_with_engine()
    test_plugin_listing()
    test_plugin_unregister()
    test_metric_logic_plugin()
    print("\n✅ All plugin tests passed!")

