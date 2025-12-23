"""
Base classes for MetricForge plugins.

Defines the plugin interface and base classes for extending
MetricForge with custom aggregation functions and metric logic.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass


@dataclass
class PluginMetadata:
    """Metadata for a plugin."""
    
    name: str
    version: str
    description: Optional[str] = None
    author: Optional[str] = None
    tags: List[str] = None
    
    def __post_init__(self):
        """Initialize default values."""
        if self.tags is None:
            self.tags = []


class Plugin(ABC):
    """
    Base class for all MetricForge plugins.
    
    All plugins must inherit from this class and implement
    the required methods for discovery and validation.
    """
    
    @property
    @abstractmethod
    def metadata(self) -> PluginMetadata:
        """
        Get plugin metadata.
        
        Returns:
            PluginMetadata object describing the plugin
        """
        pass
    
    @abstractmethod
    def validate(self) -> List[str]:
        """
        Validate the plugin configuration.
        
        Returns:
            List of validation error messages. Empty list if valid.
        """
        pass
    
    def initialize(self) -> None:
        """
        Initialize the plugin.
        
        Called when the plugin is registered. Override to perform
        setup operations.
        """
        pass
    
    def cleanup(self) -> None:
        """
        Cleanup the plugin.
        
        Called when the plugin is unregistered. Override to perform
        cleanup operations.
        """
        pass


class AggregationPlugin(Plugin):
    """
    Plugin for custom aggregation functions.
    
    Allows users to register custom aggregation logic that extends
    the built-in aggregations (sum, count, average, etc.).
    
    Example:
        class MedianPlugin(AggregationPlugin):
            def metadata(self):
                return PluginMetadata(
                    name="median",
                    version="1.0.0",
                    description="Computes median value"
                )
            
            def aggregate(self, values):
                return statistics.median(values)
    """
    
    @property
    @abstractmethod
    def aggregation_name(self) -> str:
        """
        Get the name of the aggregation function.
        
        This name will be used in metric definitions.
        For example, if this returns "median", users can use
        aggregation="median" in their metrics.
        
        Returns:
            Aggregation function name
        """
        pass
    
    @abstractmethod
    def aggregate(
        self,
        values: List[Any],
        distinct: bool = False
    ) -> Any:
        """
        Perform the aggregation operation.
        
        Args:
            values: List of values to aggregate
            distinct: Whether to consider only distinct values
            
        Returns:
            Aggregated result
        """
        pass
    
    def validate(self) -> List[str]:
        """Validate aggregation plugin."""
        errors = []
        
        if not self.aggregation_name:
            errors.append("Aggregation name is required")
        
        if not self.aggregation_name.isalnum() and '_' not in self.aggregation_name:
            errors.append("Aggregation name must be alphanumeric with underscores only")
        
        return errors


class MetricLogicPlugin(Plugin):
    """
    Plugin for custom metric computation logic.
    
    Allows users to register custom logic for computing metrics
    that goes beyond simple aggregations. This is useful for
    complex calculations, transformations, or domain-specific logic.
    
    Example:
        class CustomConversionPlugin(MetricLogicPlugin):
            def metadata(self):
                return PluginMetadata(
                    name="custom_conversion",
                    version="1.0.0"
                )
            
            def compute(self, data, context):
                # Custom logic here
                return result
    """
    
    @property
    @abstractmethod
    def metric_name(self) -> str:
        """
        Get the name of the metric this plugin handles.
        
        Returns:
            Metric name
        """
        pass
    
    @abstractmethod
    def compute(
        self,
        data: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> Any:
        """
        Compute the metric value.
        
        Args:
            data: Filtered and grouped data for this metric
            context: Context information (dimensions, time window, etc.)
            
        Returns:
            Computed metric value
        """
        pass
    
    def validate(self) -> List[str]:
        """Validate metric logic plugin."""
        errors = []
        
        if not self.metric_name:
            errors.append("Metric name is required")
        
        return errors

