"""
MetricForge - A programmable analytics framework for defining and querying metrics.
"""

from metricforge.api import MetricForge, query
from metricforge.plugins import (
    Plugin,
    AggregationPlugin,
    MetricLogicPlugin,
    PluginMetadata,
    PluginRegistry,
    get_registry,
)
from metricforge.errors import (
    QueryError,
    MetricExecutionError,
    DimensionError,
    AggregationError,
    ExpressionError,
    DataError,
    TimeWindowError,
    QueryErrorReport,
    ErrorContext,
)

__version__ = "0.1.0"

__all__ = [
    "MetricForge",
    "query",
    "Plugin",
    "AggregationPlugin",
    "MetricLogicPlugin",
    "PluginMetadata",
    "PluginRegistry",
    "get_registry",
    "QueryError",
    "MetricExecutionError",
    "DimensionError",
    "AggregationError",
    "ExpressionError",
    "DataError",
    "TimeWindowError",
    "QueryErrorReport",
    "ErrorContext",
]

