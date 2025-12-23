"""
Data models for query execution plans.

These models represent explicit execution plans as data structures,
describing what needs to be done rather than how to do it.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Set, Dict, Any
from datetime import datetime
from enum import Enum

from metricforge.core.models import Metric, Dimension, TimeWindow, AggregationType


class FilterOperator(str, Enum):
    """Operators for filter conditions."""
    
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    GREATER_THAN = "greater_than"
    GREATER_THAN_OR_EQUAL = "greater_than_or_equal"
    LESS_THAN = "less_than"
    LESS_THAN_OR_EQUAL = "less_than_or_equal"
    IN = "in"
    NOT_IN = "not_in"
    BETWEEN = "between"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"


@dataclass
class FilterCondition:
    """
    Represents a filter condition for data selection.
    
    Attributes:
        field: The field/column to filter on
        operator: The filter operator
        value: The filter value (can be single value, list, or tuple for BETWEEN)
    """
    
    field: str
    operator: FilterOperator
    value: Any = None
    
    def __repr__(self) -> str:
        """Return representation of the filter condition."""
        return f"FilterCondition(field='{self.field}', operator={self.operator.value}, value={self.value})"


@dataclass
class TimeFilter:
    """
    Represents a time-based filter.
    
    Attributes:
        field: The timestamp field to filter on (default: 'timestamp')
        start_time: Start of the time range (inclusive)
        end_time: End of the time range (inclusive)
        window: The TimeWindow that generated this filter
    """
    
    start_time: datetime
    end_time: datetime
    field: str = "timestamp"
    window: Optional[TimeWindow] = None
    
    def __repr__(self) -> str:
        """Return representation of the time filter."""
        return (
            f"TimeFilter(field='{self.field}', "
            f"start={self.start_time}, end={self.end_time})"
        )


@dataclass
class AggregationOperation:
    """
    Represents an aggregation operation to perform.
    
    Attributes:
        type: Type of aggregation (sum, avg, count, etc.)
        expression: The expression to aggregate (e.g., "revenue", "purchases / sessions")
        output_field: Name of the output field/column
        distinct: Whether to perform distinct aggregation
    """
    
    type: str
    expression: str
    output_field: str
    distinct: bool = False
    
    def __repr__(self) -> str:
        """Return representation of the aggregation operation."""
        distinct_str = "DISTINCT " if self.distinct else ""
        return (
            f"AggregationOperation(type={self.type}, "
            f"expression='{distinct_str}{self.expression}', "
            f"output_field='{self.output_field}')"
        )


@dataclass
class GroupingOperation:
    """
    Represents a grouping operation.
    
    Attributes:
        dimensions: List of dimensions to group by
    """
    
    dimensions: List[str] = field(default_factory=list)
    
    def __repr__(self) -> str:
        """Return representation of the grouping operation."""
        dims_str = ", ".join(self.dimensions) if self.dimensions else "none"
        return f"GroupingOperation(dimensions=[{dims_str}])"


@dataclass
class MetricPlan:
    """
    Execution plan for a single metric.
    
    Represents what needs to be done to compute one metric:
    - What data to filter
    - How to group the data
    - What aggregations to perform
    - What the output should be
    
    Attributes:
        metric: The metric being planned
        aggregations: List of aggregation operations needed
        grouping: Grouping operation (by dimensions)
        time_filter: Optional time-based filter
        filters: Additional filter conditions
        dependencies: Other metrics this metric depends on
        execution_order: Order in which this metric should be executed
    """
    
    metric: Metric
    aggregations: List[AggregationOperation] = field(default_factory=list)
    grouping: GroupingOperation = field(default_factory=GroupingOperation)
    time_filter: Optional[TimeFilter] = None
    filters: List[FilterCondition] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    execution_order: int = 0
    
    def __repr__(self) -> str:
        """Return representation of the metric plan."""
        return (
            f"MetricPlan(metric='{self.metric.name}', "
            f"aggregations={len(self.aggregations)}, "
            f"grouping={len(self.grouping.dimensions)} dims, "
            f"time_filter={'yes' if self.time_filter else 'no'}, "
            f"order={self.execution_order})"
        )


@dataclass
class ExecutionPlan:
    """
    Complete execution plan for a set of metrics.
    
    This is the main data structure representing what work needs to be done.
    It describes the execution strategy without specifying implementation details.
    
    Attributes:
        metric_plans: List of plans for each metric
        reference_time: Reference time used for time window calculations
        total_metrics: Total number of metrics to compute
        execution_stages: Metrics grouped by execution stage (for dependencies)
        shared_groupings: Dimensions that are common across multiple metrics
        shared_filters: Filters that apply to multiple metrics
    """
    
    metric_plans: List[MetricPlan] = field(default_factory=list)
    reference_time: Optional[datetime] = None
    total_metrics: int = 0
    execution_stages: Dict[int, List[str]] = field(default_factory=dict)
    shared_groupings: Set[str] = field(default_factory=set)
    shared_filters: List[FilterCondition] = field(default_factory=list)
    
    def __repr__(self) -> str:
        """Return representation of the execution plan."""
        return (
            f"ExecutionPlan(metrics={self.total_metrics}, "
            f"stages={len(self.execution_stages)}, "
            f"reference_time={self.reference_time})"
        )
    
    def get_plan_by_metric_name(self, metric_name: str) -> Optional[MetricPlan]:
        """Get the plan for a specific metric by name."""
        for plan in self.metric_plans:
            if plan.metric.name == metric_name:
                return plan
        return None
    
    def get_metrics_by_stage(self, stage: int) -> List[MetricPlan]:
        """Get all metric plans for a specific execution stage."""
        metric_names = self.execution_stages.get(stage, [])
        return [
            plan for plan in self.metric_plans
            if plan.metric.name in metric_names
        ]
    
    def get_all_dimensions(self) -> Set[str]:
        """Get all unique dimensions used across all metrics."""
        dimensions = set()
        for plan in self.metric_plans:
            dimensions.update(plan.grouping.dimensions)
        return dimensions
    
    def get_all_time_filters(self) -> List[TimeFilter]:
        """Get all time filters from all metric plans."""
        return [
            plan.time_filter for plan in self.metric_plans
            if plan.time_filter is not None
        ]

