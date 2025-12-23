"""
Aggregation engine for executing query plans.

This module provides a simple, correct aggregation engine that executes
execution plans against datasets, performing aggregations, groupings, and filters.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from datetime import datetime, timezone
from collections import defaultdict
import sys

from metricforge.planner.models import (
    ExecutionPlan,
    MetricPlan,
    AggregationOperation,
    TimeFilter,
    FilterCondition,
    FilterOperator,
)
from metricforge.errors import (
    QueryError,
    MetricExecutionError,
    DimensionError,
    AggregationError,
    DataError,
    ExpressionError,
    ErrorContext,
    QueryErrorReport,
)


class AggregationEngine:
    """
    Engine for executing aggregation plans against datasets.
    
    Executes query plans by:
    1. Filtering data based on time windows and other filters
    2. Grouping data by dimensions
    3. Performing aggregations (sum, count, average, ratio, etc.)
    4. Returning structured results
    
    The engine prioritizes correctness over speed and works with
    simple in-memory datasets (list of dictionaries).
    """
    
    def __init__(self):
        """Initialize the aggregation engine."""
        pass
    
    def execute(
        self,
        plan: ExecutionPlan,
        dataset: List[Dict[str, Any]] = None,
        storage_adapter = None,
        raise_on_error: bool = False
    ) -> Dict[str, Any]:
        """
        Execute an execution plan against a dataset or storage.
        
        Args:
            plan: ExecutionPlan to execute
            dataset: Optional list of row dictionaries (for backward compatibility)
            storage_adapter: Optional StorageAdapter instance for storage-backed execution
            raise_on_error: If True, raise exceptions on errors. If False, collect errors.
            
        Returns:
            Dictionary mapping metric names to their results.
            Results are lists of dictionaries, one per group.
            
        Raises:
            QueryError: If raise_on_error=True and an error occurs
        """
        results = {}
        error_report = QueryErrorReport()
        
        # Execute metrics in order of execution stages
        for stage in sorted(plan.execution_stages.keys()):
            stage_plans = plan.get_metrics_by_stage(stage)
            
            for metric_plan in stage_plans:
                metric_name = metric_plan.metric.name
                
                try:
                    # Get data for this metric plan
                    if storage_adapter:
                        try:
                            data = storage_adapter.get_data_for_plan(
                                time_filter=metric_plan.time_filter,
                                filters=metric_plan.filters
                            )
                        except Exception as e:
                            context = ErrorContext(
                                metric_name=metric_name,
                                time_window=str(metric_plan.time_filter.window) if metric_plan.time_filter else None,
                                stage=stage
                            )
                            raise DataError(
                                f"Failed to retrieve data for metric '{metric_name}'",
                                context=context,
                                suggestion="Check that the data source is accessible and time window is valid"
                            ) from e
                    else:
                        data = dataset
                    
                    if data is None:
                        context = ErrorContext(metric_name=metric_name, stage=stage)
                        raise DataError(
                            f"No data available for metric '{metric_name}'",
                            context=context,
                            suggestion="Ensure data is provided via dataset parameter or storage adapter"
                        )
                    
                    metric_result = self._execute_metric_plan(metric_plan, data, results)
                    results[metric_name] = metric_result
                    error_report.successful_metrics.append(metric_name)
                
                except QueryError:
                    # Re-raise query errors if raise_on_error
                    if raise_on_error:
                        raise
                    # Otherwise collect
                    error_report.errors.append(sys.exc_info()[1])
                    error_report.failed_metrics.append(metric_name)
                
                except Exception as e:
                    # Wrap unexpected errors
                    context = ErrorContext(
                        metric_name=metric_name,
                        aggregation=metric_plan.metric.aggregation,
                        expression=metric_plan.metric.expression,
                        stage=stage
                    )
                    error = MetricExecutionError(
                        f"Unexpected error executing metric '{metric_name}': {str(e)}",
                        context=context,
                        suggestion="Check metric definition and data format"
                    )
                    
                    if raise_on_error:
                        raise error from e
                    
                    error_report.errors.append(error)
                    error_report.failed_metrics.append(metric_name)
        
        # Store error report for inspection
        self._last_error_report = error_report
        
        if raise_on_error and error_report.has_errors():
            # Raise the first error with full context
            raise error_report.errors[0]
        
        return results
    
    def get_last_error_report(self) -> Optional[QueryErrorReport]:
        """Get the error report from the last execution."""
        return getattr(self, '_last_error_report', None)
    
    def _execute_metric_plan(
        self,
        plan: MetricPlan,
        dataset: List[Dict[str, Any]],
        previous_results: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Execute a single metric plan.
        
        Args:
            plan: MetricPlan to execute
            dataset: Full dataset
            previous_results: Results from previously executed metrics (for dependencies)
            
        Returns:
            List of result dictionaries, one per group
            
        Raises:
            QueryError: If execution fails
        """
        metric_name = plan.metric.name
        context = ErrorContext(
            metric_name=metric_name,
            aggregation=plan.metric.aggregation,
            expression=plan.metric.expression,
            time_window=str(plan.time_filter.window) if plan.time_filter else None
        )
        
        try:
            # Step 1: Filter the dataset
            filtered_data = self._apply_filters(plan, dataset)
        except Exception as e:
            raise DataError(
                f"Failed to filter data for metric '{metric_name}'",
                context=context,
                suggestion="Check time window and filter conditions"
            ) from e
        
        # Step 2: Group the data
        try:
            grouped_data = self._group_data(filtered_data, plan.grouping.dimensions)
        except Exception as e:
            context.dimension = ', '.join(plan.grouping.dimensions) if plan.grouping.dimensions else None
            raise DimensionError(
                f"Failed to group data by dimensions for metric '{metric_name}'",
                context=context,
                suggestion="Verify that dimension fields exist in the data"
            ) from e
        
        # Step 3: Perform aggregations for each group
        results = []
        for group_key, group_rows in grouped_data.items():
            try:
                result = self._aggregate_group(group_rows, plan, group_key, previous_results)
                if result:
                    results.append(result)
            except Exception as e:
                context.aggregation = plan.metric.aggregation
                if plan.grouping.dimensions:
                    dim_values = dict(zip(plan.grouping.dimensions, group_key))
                    context.dimension = ', '.join(f"{k}={v}" for k, v in dim_values.items())
                
                raise AggregationError(
                    f"Failed to aggregate data for metric '{metric_name}'",
                    context=context,
                    suggestion=f"Check that aggregation '{plan.metric.aggregation}' is valid and data types are compatible"
                ) from e
        
        return results
    
    def _apply_filters(
        self,
        plan: MetricPlan,
        dataset: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Apply all filters to the dataset."""
        filtered = dataset
        
        # Apply time filter
        if plan.time_filter:
            filtered = self._apply_time_filter(filtered, plan.time_filter)
        
        # Apply other filters
        for filter_cond in plan.filters:
            filtered = self._apply_filter_condition(filtered, filter_cond)
        
        return filtered
    
    def _apply_time_filter(
        self,
        data: List[Dict[str, Any]],
        time_filter: TimeFilter
    ) -> List[Dict[str, Any]]:
        """Apply time-based filter."""
        filtered = []
        field = time_filter.field
        
        for row in data:
            if field not in row:
                continue
            
            timestamp = row[field]
            
            # Handle both datetime objects and strings
            if isinstance(timestamp, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    continue
            
            if not isinstance(timestamp, datetime):
                continue
            
            # Make timezone-aware if needed
            if timestamp.tzinfo is None:
                # Assume UTC if no timezone
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            
            # Check if timestamp is within range
            if time_filter.start_time <= timestamp <= time_filter.end_time:
                filtered.append(row)
        
        return filtered
    
    def _apply_filter_condition(
        self,
        data: List[Dict[str, Any]],
        condition: FilterCondition
    ) -> List[Dict[str, Any]]:
        """Apply a filter condition."""
        filtered = []
        
        for row in data:
            if condition.field not in row:
                if condition.operator == FilterOperator.IS_NULL:
                    filtered.append(row)
                continue
            
            value = row[condition.field]
            
            if self._evaluate_filter(value, condition):
                filtered.append(row)
        
        return filtered
    
    def _evaluate_filter(self, value: Any, condition: FilterCondition) -> bool:
        """Evaluate a filter condition against a value."""
        if condition.operator == FilterOperator.EQUALS:
            return value == condition.value
        elif condition.operator == FilterOperator.NOT_EQUALS:
            return value != condition.value
        elif condition.operator == FilterOperator.GREATER_THAN:
            return value > condition.value
        elif condition.operator == FilterOperator.GREATER_THAN_OR_EQUAL:
            return value >= condition.value
        elif condition.operator == FilterOperator.LESS_THAN:
            return value < condition.value
        elif condition.operator == FilterOperator.LESS_THAN_OR_EQUAL:
            return value <= condition.value
        elif condition.operator == FilterOperator.IN:
            return value in condition.value
        elif condition.operator == FilterOperator.NOT_IN:
            return value not in condition.value
        elif condition.operator == FilterOperator.BETWEEN:
            start, end = condition.value
            return start <= value <= end
        elif condition.operator == FilterOperator.IS_NULL:
            return value is None
        elif condition.operator == FilterOperator.IS_NOT_NULL:
            return value is not None
        else:
            return True  # Unknown operator, pass through
    
    def _group_data(
        self,
        data: List[Dict[str, Any]],
        dimensions: List[str]
    ) -> Dict[Tuple, List[Dict[str, Any]]]:
        """
        Group data by dimensions.
        
        Returns:
            Dictionary mapping group keys (tuples) to lists of rows
        """
        if not dimensions:
            # No grouping - all data in one group
            return {(): data}
        
        grouped = defaultdict(list)
        
        for row in data:
            # Extract dimension values
            group_key_parts = []
            for dim in dimensions:
                value = row.get(dim, None)
                group_key_parts.append(value)
            
            group_key = tuple(group_key_parts)
            grouped[group_key].append(row)
        
        return dict(grouped)
    
    def _aggregate_group(
        self,
        group_rows: List[Dict[str, Any]],
        plan: MetricPlan,
        group_key: Tuple,
        previous_results: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Perform aggregations on a group of rows.
        
        Args:
            group_rows: Rows in this group
            plan: MetricPlan being executed
            group_key: Tuple of dimension values for this group
            previous_results: Results from previous metrics
            
        Returns:
            Dictionary with dimension values and aggregated results
        """
        if not group_rows:
            return None
        
        result = {}
        
        # Add dimension values to result
        if plan.grouping.dimensions:
            for i, dim in enumerate(plan.grouping.dimensions):
                result[dim] = group_key[i] if i < len(group_key) else None
        
        # Perform each aggregation
        for agg in plan.aggregations:
            value = self._compute_aggregation(group_rows, agg, previous_results)
            result[agg.output_field] = value
        
        # For ratio metrics, compute the final ratio
        if plan.metric.aggregation == "ratio" and len(plan.aggregations) >= 2:
            numerator_field = plan.aggregations[0].output_field
            denominator_field = plan.aggregations[1].output_field
            
            numerator = result.get(numerator_field, 0)
            denominator = result.get(denominator_field, 0)
            
            if denominator != 0:
                result[plan.metric.name] = numerator / denominator
            else:
                result[plan.metric.name] = None
        
        return result
    
    def _compute_aggregation(
        self,
        rows: List[Dict[str, Any]],
        agg: AggregationOperation,
        previous_results: Dict[str, Any]
    ) -> Any:
        """
        Compute a single aggregation operation.
        
        Args:
            rows: Rows to aggregate over
            agg: AggregationOperation to perform
            previous_results: Results from previous metrics (for dependencies)
            
        Returns:
            Aggregated value
            
        Raises:
            AggregationError: If aggregation fails
        """
        context = ErrorContext(
            aggregation=agg.type,
            expression=agg.expression,
            field=agg.output_field
        )
        
        # Check for custom aggregation plugin
        try:
            from metricforge.plugins.registry import get_registry
            registry = get_registry()
            plugin = registry.get_aggregation_plugin(agg.type)
            
            if plugin:
                # Use plugin aggregation
                try:
                    values = self._extract_values(rows, agg.expression, agg.distinct)
                    if not values:
                        return 0 if agg.type in ["sum", "average"] else None
                    return plugin.aggregate(values, agg.distinct)
                except Exception as e:
                    raise AggregationError(
                        f"Custom aggregation '{agg.type}' failed: {str(e)}",
                        context=context,
                        suggestion="Check plugin implementation and data types"
                    ) from e
        except ImportError:
            # Plugins not available, fall through to built-in
            pass
        
        # For count, just count rows (don't extract values)
        if agg.type == "count":
            return len(rows)
        
        # Extract values from expression
        try:
            values = self._extract_values(rows, agg.expression, agg.distinct)
        except Exception as e:
            raise ExpressionError(
                f"Failed to extract values from expression '{agg.expression}': {str(e)}",
                context=context,
                suggestion="Verify that the expression references valid field names in the data"
            ) from e
        
        if not values:
            return 0 if agg.type in ["sum", "average"] else None
        
        # Perform aggregation
        try:
            if agg.type == "sum":
                return sum(values)
            elif agg.type == "distinct_count":
                return len(set(values))
            elif agg.type == "average":
                return sum(values) / len(values) if values else None
            elif agg.type == "min":
                return min(values)
            elif agg.type == "max":
                return max(values)
            elif agg.type == "ratio":
                # Ratio is handled at the metric level, not here
                return sum(values)
            else:
                # Check if it's a registered plugin
                try:
                    from metricforge.plugins.registry import get_registry
                    registry = get_registry()
                    plugin = registry.get_aggregation_plugin(agg.type)
                    if plugin:
                        return plugin.aggregate(values, agg.distinct)
                except ImportError:
                    pass
                
                # Unknown aggregation type
                raise AggregationError(
                    f"Unknown aggregation type '{agg.type}'",
                    context=context,
                    suggestion=f"Valid aggregations are: sum, count, average, min, max, distinct_count, ratio. "
                               f"Or register a custom aggregation plugin for '{agg.type}'"
                )
        except TypeError as e:
            raise AggregationError(
                f"Type error in aggregation '{agg.type}': {str(e)}",
                context=context,
                suggestion="Ensure all values in the expression are numeric and compatible with the aggregation"
            ) from e
        except Exception as e:
            raise AggregationError(
                f"Unexpected error in aggregation '{agg.type}': {str(e)}",
                context=context,
                suggestion="Check data types and aggregation implementation"
            ) from e
    
    def _extract_values(
        self,
        rows: List[Dict[str, Any]],
        expression: str,
        distinct: bool = False
    ) -> List[Any]:
        """
        Extract values from rows based on an expression.
        
        For now, handles simple field names. More complex expressions
        would require an expression parser.
        
        Args:
            rows: Rows to extract from
            expression: Expression to evaluate (e.g., "revenue", "sum(revenue)")
            distinct: Whether to return distinct values only
            
        Returns:
            List of extracted values
            
        Raises:
            ExpressionError: If field not found or extraction fails
        """
        # Simple extraction: remove function names and get field name
        # "sum(revenue)" -> "revenue"
        # "count(session_id)" -> "session_id"
        # "revenue" -> "revenue"
        
        field_name = expression
        
        # Remove function wrappers
        if "(" in expression and ")" in expression:
            start = expression.find("(") + 1
            end = expression.find(")")
            field_name = expression[start:end].strip()
        
        # Check if field exists in any row
        if rows and field_name not in rows[0]:
            available_fields = list(rows[0].keys()) if rows else []
            raise ExpressionError(
                f"Field '{field_name}' not found in data",
                context=ErrorContext(
                    field=field_name,
                    expression=expression
                ),
                suggestion=f"Available fields: {', '.join(available_fields)}"
            )
        
        # Extract values
        values = []
        for row in rows:
            if field_name in row:
                value = row[field_name]
                # Skip None values for numeric aggregations
                if value is not None:
                    values.append(value)
        
        if distinct:
            values = list(set(values))
        
        return values

