"""
Public API for MetricForge.

Provides a high-level, user-friendly interface for querying metrics.
This is the main entry point that users interact with.
"""

from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import warnings

from metricforge.core import Metric
from metricforge.planner import QueryPlanner
from metricforge.engine import AggregationEngine
from metricforge.storage import Storage, StorageAdapter, InMemoryStorage
from metricforge.errors import (
    QueryError,
    QueryErrorReport,
    MetricExecutionError,
    ErrorContext,
    ExpressionError,
    AggregationError,
)


class MetricForge:
    """
    Main API class for MetricForge.
    
    Provides a simple, high-level interface for querying metrics.
    Handles all the complexity of planning, execution, and storage.
    
    Example:
        mf = MetricForge(data=my_data)
        results = mf.query(
            metrics=["revenue", "sessions"],
            dimensions=["channel", "country"],
            start_date="2024-01-01",
            end_date="2024-01-31"
        )
    """
    
    def __init__(
        self,
        data: Optional[List[Dict[str, Any]]] = None,
        storage: Optional[Storage] = None,
        reference_time: Optional[datetime] = None
    ):
        """
        Initialize MetricForge.
        
        Args:
            data: Optional dataset (list of dictionaries).
                If provided, uses in-memory storage.
            storage: Optional storage backend. If provided, uses this storage.
                If neither data nor storage provided, creates empty in-memory storage.
            reference_time: Optional reference time for time window calculations.
                Defaults to current time.
        """
        # Set up storage
        if storage:
            self.storage = storage
        elif data:
            self.storage = InMemoryStorage(data)
        else:
            self.storage = InMemoryStorage()
        
        self.storage_adapter = StorageAdapter(self.storage)
        self.reference_time = reference_time
        self.planner = QueryPlanner(reference_time=reference_time)
        self.engine = AggregationEngine()
    
    def query(
        self,
        metrics: Union[List[str], List[Metric], List[Dict[str, Any]]],
        dimensions: Optional[List[str]] = None,
        start_date: Optional[Union[str, datetime]] = None,
        end_date: Optional[Union[str, datetime]] = None,
        time_window: Optional[str] = None,
        return_dataframe: bool = False,
        **metric_definitions: Dict[str, Any]
    ) -> Union[Dict[str, List[Dict[str, Any]]], Any]:
        """
        Query metrics programmatically.
        
        This is the main query method that users interact with.
        It handles metric definition, planning, and execution.
        
        Args:
            metrics: List of metric names (strings), Metric objects, or metric definitions (dicts).
                If strings, metric definitions must be provided via metric_definitions or
                metrics must be registered.
            dimensions: Optional list of dimensions to group by.
                Overrides dimensions from metric definitions.
            start_date: Optional start date for time filtering.
                Can be string (ISO format) or datetime object.
            end_date: Optional end date for time filtering.
                Can be string (ISO format) or datetime object.
            time_window: Optional time window string (e.g., "7d", "30d", "monthly").
                If provided, overrides start_date/end_date.
            return_dataframe: If True, return results as pandas DataFrame (if available).
                Default: False (returns dictionaries).
            **metric_definitions: Additional metric definitions as keyword arguments.
                Format: metric_name={"expression": "...", "aggregation": "..."}
        
        Returns:
            Dictionary mapping metric names to result lists, or DataFrame if return_dataframe=True.
            Each result list contains dictionaries with dimension values and metric values.
        
        Example:
            # Simple query
            results = mf.query(
                metrics=["revenue"],
                dimensions=["channel"],
                time_window="7d"
            )
            
            # Multiple metrics
            results = mf.query(
                metrics=["revenue", "sessions"],
                dimensions=["channel", "country"],
                start_date="2024-01-01",
                end_date="2024-01-31"
            )
            
            # With metric definitions
            results = mf.query(
                metrics=["revenue", "conversion_rate"],
                revenue={"expression": "sum(revenue)", "aggregation": "sum"},
                conversion_rate={"expression": "purchases / sessions", "aggregation": "ratio"},
                dimensions=["channel"],
                time_window="30d"
            )
        """
        # Parse dates
        start_dt = self._parse_date(start_date) if start_date else None
        end_dt = self._parse_date(end_date) if end_date else None
        
        # Build metric objects
        metric_objects = self._build_metrics(
            metrics,
            dimensions=dimensions,
            start_date=start_dt,
            end_date=end_dt,
            time_window=time_window,
            **metric_definitions
        )
        
        if not metric_objects:
            return {}
        
        # Create execution plan
        try:
            plan = self.planner.plan(metric_objects)
        except Exception as e:
            # Wrap planning errors with context
            metric_names = [m.name if hasattr(m, 'name') else str(m) for m in metric_objects]
            context = ErrorContext(
                metric_name=', '.join(metric_names) if len(metric_names) <= 3 else f"{len(metric_names)} metrics"
            )
            raise MetricExecutionError(
                f"Failed to create execution plan: {str(e)}",
                context=context,
                suggestion="Check metric definitions for errors"
            ) from e
        
        # Execute
        try:
            results = self.engine.execute(plan, storage_adapter=self.storage_adapter, raise_on_error=True)
        except QueryError as e:
            # Re-raise query errors with full context
            raise
        except Exception as e:
            # Wrap unexpected errors
            context = ErrorContext()
            raise MetricExecutionError(
                f"Unexpected error during query execution: {str(e)}",
                context=context,
                suggestion="Check data format and metric definitions"
            ) from e
        
        # Convert to DataFrame if requested
        if return_dataframe:
            return self._to_dataframe(results)
        
        return results
    
    def get_last_error_report(self) -> Optional[QueryErrorReport]:
        """
        Get error report from last query execution.
        
        Returns:
            QueryErrorReport if errors occurred, None otherwise
        """
        return self.engine.get_last_error_report()
    
    def _build_metrics(
        self,
        metrics: Union[List[str], List[Metric], List[Dict[str, Any]]],
        dimensions: Optional[List[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        time_window: Optional[str] = None,
        **metric_definitions: Dict[str, Any]
    ) -> List[Metric]:
        """Build Metric objects from various input formats."""
        metric_objects = []
        
        for metric_input in metrics:
            if isinstance(metric_input, Metric):
                # Already a Metric object
                metric = metric_input
            elif isinstance(metric_input, dict):
                # Dictionary definition
                metric = self._metric_from_dict(metric_input, dimensions, start_date, end_date, time_window)
            elif isinstance(metric_input, str):
                # String name - look up in metric_definitions
                if metric_input in metric_definitions:
                    defn = metric_definitions[metric_input]
                    metric = self._metric_from_dict(
                        {**defn, "name": metric_input},
                        dimensions, start_date, end_date, time_window
                    )
                else:
                    raise ValueError(
                        f"Metric '{metric_input}' not found. "
                        "Provide definition via metric_definitions or use Metric object."
                    )
            else:
                raise TypeError(f"Invalid metric type: {type(metric_input)}")
            
            # Override dimensions if provided
            if dimensions is not None:
                # Convert strings to Dimension objects if needed
                from metricforge.core import Dimension
                metric.dimensions = [
                    Dimension(name=d) if isinstance(d, str) else d
                    for d in dimensions
                ]
            
            # Override time window if provided
            if time_window:
                # Parse time window string to TimeWindow object
                from metricforge.utils.time_window import TimeWindowParser
                metric.window = TimeWindowParser.parse(time_window)
            elif start_date or end_date:
                # If dates provided but no window, we'll handle this in the planner
                # by creating a custom time filter
                pass
            
            metric_objects.append(metric)
        
        return metric_objects
    
    def _metric_from_dict(
        self,
        definition: Dict[str, Any],
        dimensions: Optional[List[str]],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        time_window: Optional[str]
    ) -> Metric:
        """Create a Metric from a dictionary definition."""
        name = definition.get("name")
        expression = definition.get("expression")
        aggregation = definition.get("aggregation", "sum")
        
        if not name or not expression:
            raise ValueError("Metric definition must include 'name' and 'expression'")
        
        # Get dimensions from definition or use provided
        metric_dimensions = definition.get("dimensions", dimensions or [])
        
        # Get time window from definition or use provided
        metric_window = definition.get("window", time_window)
        
        return Metric(
            name=name,
            expression=expression,
            aggregation=aggregation,
            dimensions=metric_dimensions,
            window=metric_window,
            description=definition.get("description"),
            metadata=definition.get("metadata", {})
        )
    
    def _parse_date(self, date: Union[str, datetime]) -> datetime:
        """Parse date string or return datetime object."""
        if isinstance(date, datetime):
            return date
        elif isinstance(date, str):
            try:
                # Try ISO format
                return datetime.fromisoformat(date.replace('Z', '+00:00'))
            except ValueError:
                # Try other formats
                for fmt in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S']:
                    try:
                        return datetime.strptime(date, fmt)
                    except ValueError:
                        continue
                raise ValueError(f"Unable to parse date: {date}")
        else:
            raise TypeError(f"Invalid date type: {type(date)}")
    
    def _to_dataframe(self, results: Dict[str, List[Dict[str, Any]]]) -> Any:
        """Convert results to pandas DataFrame if available."""
        try:
            import pandas as pd
        except ImportError:
            warnings.warn(
                "pandas not available. Returning dictionaries instead.",
                UserWarning
            )
            return results
        
        # Combine all metrics into a single DataFrame
        all_data = []
        for metric_name, result_list in results.items():
            for row in result_list:
                # Add metric name to row
                row_copy = row.copy()
                row_copy['_metric'] = metric_name
                all_data.append(row_copy)
        
        if not all_data:
            return pd.DataFrame()
        
        return pd.DataFrame(all_data)
    
    def add_data(self, data: Union[Dict[str, Any], List[Dict[str, Any]]]) -> None:
        """
        Add data to storage.
        
        Args:
            data: Single row dictionary or list of row dictionaries
        """
        if isinstance(data, dict):
            self.storage.add(data)
        elif isinstance(data, list):
            self.storage.add_batch(data)
        else:
            raise TypeError(f"Invalid data type: {type(data)}")
    
    def get_storage(self) -> Storage:
        """Get the underlying storage backend."""
        return self.storage


# Convenience function for quick queries
def query(
    data: List[Dict[str, Any]],
    metrics: Union[List[str], List[Metric], List[Dict[str, Any]]],
    dimensions: Optional[List[str]] = None,
    start_date: Optional[Union[str, datetime]] = None,
    end_date: Optional[Union[str, datetime]] = None,
    time_window: Optional[str] = None,
    return_dataframe: bool = False,
    reference_time: Optional[datetime] = None,
    **metric_definitions: Dict[str, Any]
) -> Union[Dict[str, List[Dict[str, Any]]], Any]:
    """
    Convenience function for quick metric queries.
    
    Creates a MetricForge instance, loads data, and executes query.
    
    Args:
        data: Dataset (list of dictionaries)
        metrics: List of metrics to query
        dimensions: Optional dimensions to group by
        start_date: Optional start date
        end_date: Optional end date
        time_window: Optional time window string
        return_dataframe: If True, return DataFrame
        reference_time: Optional reference time for time windows
        **metric_definitions: Metric definitions
    
    Returns:
        Query results
    
    Example:
        results = query(
            data=my_data,
            metrics=["revenue"],
            revenue={"expression": "sum(revenue)", "aggregation": "sum"},
            dimensions=["channel"],
            time_window="7d"
        )
    """
    mf = MetricForge(data=data, reference_time=reference_time)
    return mf.query(
        metrics=metrics,
        dimensions=dimensions,
        start_date=start_date,
        end_date=end_date,
        time_window=time_window,
        return_dataframe=return_dataframe,
        **metric_definitions
    )

