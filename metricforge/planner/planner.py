"""
Query planner for MetricForge.

Analyzes metric definitions and produces explicit execution plans
that describe required aggregations, groupings, filters, and time windows.
"""

from typing import List, Optional, Set, Dict
from datetime import datetime, timezone

from metricforge.core.models import Metric, TimeWindow
from metricforge.utils.time_window import TimeWindowCalculator
from metricforge.planner.models import (
    ExecutionPlan,
    MetricPlan,
    AggregationOperation,
    GroupingOperation,
    TimeFilter,
    FilterCondition,
)


class QueryPlanner:
    """
    Planner that creates execution plans from metric definitions.
    
    Analyzes metrics and produces explicit data structures describing:
    - Required aggregations
    - Grouping operations
    - Time window filters
    - Additional filters
    - Execution dependencies and order
    
    The planner focuses on describing WHAT needs to be done,
    not HOW to do it (that's the execution engine's job).
    """
    
    def __init__(self, reference_time: Optional[datetime] = None):
        """
        Initialize the query planner.
        
        Args:
            reference_time: Reference time for computing time windows.
                Defaults to current time in UTC.
        """
        self.reference_time = reference_time or datetime.now(timezone.utc)
        self.calculator = TimeWindowCalculator()
    
    def plan(self, metrics: List[Metric]) -> ExecutionPlan:
        """
        Create an execution plan for a list of metrics.
        
        Analyzes each metric and produces a comprehensive execution plan
        that describes all the work needed to compute the metrics.
        
        Args:
            metrics: List of Metric objects to plan for
            
        Returns:
            ExecutionPlan containing plans for all metrics
        """
        if not metrics:
            return ExecutionPlan(reference_time=self.reference_time)
        
        metric_plans = []
        
        # Create a plan for each metric
        for metric in metrics:
            plan = self._plan_metric(metric)
            metric_plans.append(plan)
        
        # Analyze dependencies and determine execution order
        self._analyze_dependencies(metric_plans)
        
        # Organize into execution stages
        execution_stages = self._organize_stages(metric_plans)
        
        # Find shared patterns
        shared_groupings = self._find_shared_groupings(metric_plans)
        shared_filters = self._find_shared_filters(metric_plans)
        
        return ExecutionPlan(
            metric_plans=metric_plans,
            reference_time=self.reference_time,
            total_metrics=len(metrics),
            execution_stages=execution_stages,
            shared_groupings=shared_groupings,
            shared_filters=shared_filters,
        )
    
    def _plan_metric(self, metric: Metric) -> MetricPlan:
        """
        Create an execution plan for a single metric.
        
        Args:
            metric: Metric to plan for
            
        Returns:
            MetricPlan describing how to compute this metric
        """
        # Extract aggregations
        aggregations = self._extract_aggregations(metric)
        
        # Extract grouping
        grouping = self._extract_grouping(metric)
        
        # Extract time filter
        time_filter = self._extract_time_filter(metric)
        
        # Extract additional filters (from metadata or other sources)
        filters = self._extract_filters(metric)
        
        return MetricPlan(
            metric=metric,
            aggregations=aggregations,
            grouping=grouping,
            time_filter=time_filter,
            filters=filters,
        )
    
    def _extract_aggregations(self, metric: Metric) -> List[AggregationOperation]:
        """
        Extract aggregation operations from a metric.
        
        Analyzes the metric's expression and aggregation type to determine
        what aggregation operations are needed.
        
        Args:
            metric: Metric to analyze
            
        Returns:
            List of AggregationOperation objects
        """
        aggregations = []
        
        # Determine if this is a distinct aggregation
        distinct = "distinct" in metric.expression.lower()
        
        # For ratio metrics, we need to handle numerator and denominator
        if metric.aggregation == "ratio":
            # Parse expression like "purchases / sessions"
            # This is a post-aggregation operation, but we still need
            # to aggregate the numerator and denominator separately
            parts = metric.expression.split("/")
            if len(parts) == 2:
                numerator = parts[0].strip()
                denominator = parts[1].strip()
                
                # Add aggregations for both parts
                # Typically ratios need sum or count
                agg_type = "sum"  # Default, could be inferred from context
                
                aggregations.append(AggregationOperation(
                    type=agg_type,
                    expression=numerator,
                    output_field=f"{metric.name}_numerator",
                    distinct=distinct
                ))
                
                aggregations.append(AggregationOperation(
                    type=agg_type,
                    expression=denominator,
                    output_field=f"{metric.name}_denominator",
                    distinct=distinct
                ))
            else:
                # Fallback: treat entire expression as single aggregation
                aggregations.append(AggregationOperation(
                    type=metric.aggregation,
                    expression=metric.expression,
                    output_field=metric.name,
                    distinct=distinct
                ))
        else:
            # Standard aggregation
            aggregations.append(AggregationOperation(
                type=metric.aggregation,
                expression=metric.expression,
                output_field=metric.name,
                distinct=distinct
            ))
        
        return aggregations
    
    def _extract_grouping(self, metric: Metric) -> GroupingOperation:
        """
        Extract grouping operation from a metric.
        
        Args:
            metric: Metric to analyze
            
        Returns:
            GroupingOperation describing how to group data
        """
        dimension_names = [dim.name if hasattr(dim, 'name') else str(dim) 
                          for dim in metric.dimensions]
        
        return GroupingOperation(dimensions=dimension_names)
    
    def _extract_time_filter(self, metric: Metric) -> Optional[TimeFilter]:
        """
        Extract time filter from a metric's time window.
        
        Args:
            metric: Metric to analyze
            
        Returns:
            TimeFilter if metric has a time window, None otherwise
        """
        if metric.window is None:
            return None
        
        # Compute the time range for this window
        start_time, end_time = self.calculator.compute_range(
            metric.window,
            self.reference_time
        )
        
        return TimeFilter(
            start_time=start_time,
            end_time=end_time,
            field="timestamp",  # Default field name
            window=metric.window
        )
    
    def _extract_filters(self, metric: Metric) -> List[FilterCondition]:
        """
        Extract additional filter conditions from a metric.
        
        Can extract filters from metadata or other metric properties.
        
        Args:
            metric: Metric to analyze
            
        Returns:
            List of FilterCondition objects
        """
        filters = []
        
        # Check metadata for additional filters
        if "filters" in metric.metadata:
            # Assume metadata["filters"] is a list of filter definitions
            for filter_def in metric.metadata.get("filters", []):
                # This is a placeholder - actual implementation would
                # parse filter definitions into FilterCondition objects
                pass
        
        return filters
    
    def _analyze_dependencies(self, metric_plans: List[MetricPlan]) -> None:
        """
        Analyze dependencies between metrics.
        
        Determines if one metric depends on another (e.g., if a metric's
        expression references another metric's output).
        
        Args:
            metric_plans: List of metric plans to analyze
        """
        # Create a map of metric names to plans
        metric_map = {plan.metric.name: plan for plan in metric_plans}
        
        # Check each metric's expression for references to other metrics
        for plan in metric_plans:
            expression = plan.metric.expression.lower()
            
            # Check if expression references another metric
            for other_metric_name, other_plan in metric_map.items():
                if other_metric_name != plan.metric.name:
                    # Simple check: if metric name appears in expression
                    if other_metric_name.lower() in expression:
                        plan.dependencies.append(other_metric_name)
    
    def _organize_stages(self, metric_plans: List[MetricPlan]) -> Dict[int, List[str]]:
        """
        Organize metrics into execution stages based on dependencies.
        
        Metrics with no dependencies go in stage 0.
        Metrics that depend on stage 0 metrics go in stage 1, etc.
        
        Args:
            metric_plans: List of metric plans to organize
            
        Returns:
            Dictionary mapping stage number to list of metric names
        """
        stages: Dict[int, List[str]] = {}
        remaining = {plan.metric.name: plan for plan in metric_plans}
        stage = 0
        
        while remaining:
            # Find metrics with no unresolved dependencies
            ready = []
            for name, plan in remaining.items():
                # Check if all dependencies are resolved (in previous stages)
                deps_resolved = all(
                    dep_name not in remaining
                    for dep_name in plan.dependencies
                )
                
                if deps_resolved:
                    ready.append(name)
                    plan.execution_order = stage
            
            if not ready:
                # Circular dependency or error - put remaining in current stage
                ready = list(remaining.keys())
                for name in ready:
                    remaining[name].execution_order = stage
            
            stages[stage] = ready
            
            # Remove ready metrics from remaining
            for name in ready:
                del remaining[name]
            
            stage += 1
        
        return stages
    
    def _find_shared_groupings(self, metric_plans: List[MetricPlan]) -> Set[str]:
        """
        Find dimensions that are shared across multiple metrics.
        
        These can be optimized by computing once and reusing.
        
        Args:
            metric_plans: List of metric plans to analyze
            
        Returns:
            Set of dimension names that appear in multiple metrics
        """
        dimension_counts: Dict[str, int] = {}
        
        for plan in metric_plans:
            for dim in plan.grouping.dimensions:
                dimension_counts[dim] = dimension_counts.get(dim, 0) + 1
        
        # Return dimensions that appear in more than one metric
        return {
            dim for dim, count in dimension_counts.items()
            if count > 1
        }
    
    def _find_shared_filters(self, metric_plans: List[MetricPlan]) -> List[FilterCondition]:
        """
        Find filters that are shared across multiple metrics.
        
        Args:
            metric_plans: List of metric plans to analyze
            
        Returns:
            List of shared filter conditions
        """
        # This is a simplified version - in practice, you'd compare
        # time filters and other filters to find commonalities
        shared = []
        
        # Check for common time windows
        time_filters = [plan.time_filter for plan in metric_plans if plan.time_filter]
        if len(time_filters) > 1:
            # Check if all time filters are the same
            first_filter = time_filters[0]
            if all(
                f.start_time == first_filter.start_time and
                f.end_time == first_filter.end_time
                for f in time_filters[1:]
            ):
                # All metrics share the same time window - could be optimized
                pass
        
        return shared

