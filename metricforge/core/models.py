"""
Core data models for MetricForge analytics framework.

This module defines the fundamental abstractions for metrics, dimensions, and time windows
that establish the analytics contract for the framework.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Union
from enum import Enum


class AggregationType(str, Enum):
    """Enumeration of supported aggregation types for metrics."""
    
    SUM = "sum"
    AVERAGE = "average"
    COUNT = "count"
    MIN = "min"
    MAX = "max"
    RATIO = "ratio"
    PERCENTILE = "percentile"
    DISTINCT_COUNT = "distinct_count"


@dataclass
class TimeWindow:
    """
    Represents a time window for metric computation.
    
    Time windows can be specified as strings (e.g., "7d", "30d", "1h") or
    as structured objects with explicit duration and unit.
    
    Attributes:
        value: The time window value as a string (e.g., "7d", "30d", "1h", "24h")
            or as an integer representing the duration
        unit: The unit of time (e.g., "d" for days, "h" for hours, "m" for minutes)
            Required if value is an integer, optional if value is a string
    """
    
    value: Union[str, int]
    unit: Optional[str] = None
    
    def __post_init__(self):
        """Parse string format if unit is not provided."""
        if isinstance(self.value, str) and self.unit is None:
            # Parse string format like "7d", "30d", "1h"
            if self.value[-1].isalpha():
                self.unit = self.value[-1]
                self.value = int(self.value[:-1])
            else:
                raise ValueError(f"Invalid time window format: {self.value}")
    
    def __str__(self) -> str:
        """Return string representation of the time window."""
        if self.unit:
            return f"{self.value}{self.unit}"
        return str(self.value)
    
    def __repr__(self) -> str:
        """Return representation of the time window."""
        return f"TimeWindow(value={self.value}, unit={self.unit})"


@dataclass
class Dimension:
    """
    Represents a dimension for metric segmentation.
    
    Dimensions allow metrics to be broken down by different attributes
    (e.g., channel, country, device type) for more granular analysis.
    
    Attributes:
        name: The name of the dimension (e.g., "channel", "country", "device")
        dtype: Optional data type of the dimension (e.g., "string", "integer", "date")
        description: Optional description of what this dimension represents
    """
    
    name: str
    dtype: Optional[str] = None
    description: Optional[str] = None
    
    def __str__(self) -> str:
        """Return string representation of the dimension."""
        return self.name
    
    def __repr__(self) -> str:
        """Return representation of the dimension."""
        return f"Dimension(name='{self.name}', dtype={self.dtype})"


@dataclass
class Metric:
    """
    Core data model representing an analytics metric.
    
    A metric defines what to measure, how to compute it, and how to aggregate it.
    It establishes the analytics contract for the MetricForge framework.
    
    Attributes:
        name: Unique identifier for the metric (e.g., "conversion_rate", "revenue")
        expression: Mathematical expression or formula for computing the metric
            (e.g., "purchases / sessions", "sum(revenue)")
        aggregation: Type of aggregation to apply (e.g., "ratio", "sum", "average")
            Can be a string or AggregationType enum value
        dimensions: List of dimensions by which the metric can be segmented.
            Can be a list of Dimension objects or dimension names (strings)
        window: Time window for the metric computation (e.g., "7d", "30d")
            Can be a string, TimeWindow object, or None for no time window
        description: Optional description of what this metric measures
        metadata: Optional dictionary for additional metric metadata
    """
    
    name: str
    expression: str
    aggregation: Union[str, AggregationType]
    dimensions: List[Union[str, Dimension]] = field(default_factory=list)
    window: Optional[Union[str, TimeWindow]] = None
    description: Optional[str] = None
    metadata: dict = field(default_factory=dict)
    
    def __post_init__(self):
        """Normalize aggregation type and dimensions."""
        # Normalize aggregation to string if it's an enum
        if isinstance(self.aggregation, AggregationType):
            self.aggregation = self.aggregation.value
        
        # Normalize dimensions: convert strings to Dimension objects if needed
        normalized_dimensions = []
        for dim in self.dimensions:
            if isinstance(dim, str):
                normalized_dimensions.append(Dimension(name=dim))
            elif isinstance(dim, Dimension):
                normalized_dimensions.append(dim)
            else:
                raise TypeError(f"Dimension must be str or Dimension, got {type(dim)}")
        self.dimensions = normalized_dimensions
        
        # Normalize window: convert string to TimeWindow if needed
        if isinstance(self.window, str):
            # Try using TimeWindowParser for calendar windows, fallback to simple parsing
            try:
                from metricforge.utils.time_window import TimeWindowParser
                self.window = TimeWindowParser.parse(self.window)
            except (ImportError, ValueError):
                # Fallback to simple TimeWindow parsing for backward compatibility
                self.window = TimeWindow(value=self.window)
        elif self.window is not None and not isinstance(self.window, TimeWindow):
            raise TypeError(f"Window must be str, TimeWindow, or None, got {type(self.window)}")
    
    def __str__(self) -> str:
        """Return string representation of the metric."""
        return self.name
    
    def __repr__(self) -> str:
        """Return representation of the metric."""
        dims = [d.name if isinstance(d, Dimension) else d for d in self.dimensions]
        window_str = str(self.window) if self.window else None
        return (
            f"Metric(name='{self.name}', expression='{self.expression}', "
            f"aggregation='{self.aggregation}', dimensions={dims}, window={window_str})"
        )

