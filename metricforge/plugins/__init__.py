"""
Plugin system for MetricForge.

Allows users to extend MetricForge with custom aggregation functions
and metric computation logic through a plugin architecture.
"""

from metricforge.plugins.base import (
    Plugin,
    AggregationPlugin,
    MetricLogicPlugin,
    PluginMetadata,
)
from metricforge.plugins.registry import (
    PluginRegistry,
    get_registry,
)

__all__ = [
    "Plugin",
    "AggregationPlugin",
    "MetricLogicPlugin",
    "PluginMetadata",
    "PluginRegistry",
    "get_registry",
]

