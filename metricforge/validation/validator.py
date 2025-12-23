"""
Metric validation module.

This module provides comprehensive validation for metric definitions,
ensuring they meet the requirements for the MetricForge analytics framework.
"""

import re
from typing import List, Optional, Set, Union

from metricforge.core.models import Metric, Dimension, TimeWindow, AggregationType
from metricforge.core.registry import DimensionRegistry, get_registry
from metricforge.validation.errors import (
    ValidationError,
    MissingFieldError,
    InvalidAggregationError,
    InvalidDimensionError,
    InvalidTimeWindowError,
    InvalidExpressionError,
)


class MetricValidator:
    """
    Validator for Metric definitions.
    
    Performs comprehensive validation including:
    - Required field checks
    - Aggregation type validation
    - Dimension structure and allowlist validation
    - Time window format validation
    - Expression basic validation
    
    Attributes:
        allowed_dimensions: Optional set of allowed dimension names.
            If None, only structural validation is performed.
        allowed_time_units: Set of allowed time window units (default: {'d', 'h', 'm', 'w'})
        min_time_value: Minimum allowed time window value (default: 1)
        max_time_value: Maximum allowed time window value (default: 365)
    """
    
    # Valid time window units
    VALID_TIME_UNITS = {'d', 'h', 'm', 'w', 'M'}  # days, hours, minutes, weeks, months
    
    # Valid metric name pattern (alphanumeric and underscores)
    METRIC_NAME_PATTERN = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*$')
    
    # Valid dimension name pattern
    DIMENSION_NAME_PATTERN = re.compile(r'^[a-zA-Z][a-zA-Z0-9_]*$')
    
    def __init__(
        self,
        allowed_dimensions: Optional[Set[str]] = None,
        allowed_time_units: Optional[Set[str]] = None,
        min_time_value: int = 1,
        max_time_value: int = 365,
        use_registry: bool = True,
        registry: Optional[DimensionRegistry] = None,
    ):
        """
        Initialize the validator.
        
        Args:
            allowed_dimensions: Optional set of allowed dimension names.
                If provided, dimensions must be in this set.
                If use_registry=True and registry has strict mode, this is ignored.
            allowed_time_units: Set of allowed time window units.
                Defaults to {'d', 'h', 'm', 'w', 'M'}
            min_time_value: Minimum allowed time window value
            max_time_value: Maximum allowed time window value
            use_registry: If True, use the global DimensionRegistry for validation.
                If registry is in strict mode, only registered dimensions are allowed.
            registry: Optional DimensionRegistry instance. If None and use_registry=True,
                uses the global registry via get_registry().
        """
        self.allowed_dimensions = allowed_dimensions
        self.allowed_time_units = allowed_time_units or self.VALID_TIME_UNITS
        self.min_time_value = min_time_value
        self.max_time_value = max_time_value
        self.use_registry = use_registry
        self.registry = registry if registry is not None else (get_registry() if use_registry else None)
    
    def validate(self, metric: Metric) -> List[ValidationError]:
        """
        Perform comprehensive validation on a metric.
        
        Collects all validation errors and returns them as a list.
        This allows users to see all issues at once rather than
        stopping at the first error.
        
        Args:
            metric: The metric to validate
            
        Returns:
            List of ValidationError objects. Empty list if validation passes.
        """
        errors = []
        
        # Validate required fields
        errors.extend(self._validate_required_fields(metric))
        
        # Validate field formats
        errors.extend(self._validate_field_formats(metric))
        
        # Validate aggregation type
        errors.extend(self._validate_aggregation(metric))
        
        # Validate dimensions
        errors.extend(self._validate_dimensions(metric))
        
        # Validate time window
        if metric.window is not None:
            errors.extend(self._validate_time_window(metric.window))
        
        # Validate expression (basic checks)
        errors.extend(self._validate_expression(metric))
        
        return errors
    
    def validate_or_raise(self, metric: Metric) -> None:
        """
        Validate a metric and raise the first error if validation fails.
        
        This is a convenience method for cases where you want to fail fast
        on the first validation error.
        
        Args:
            metric: The metric to validate
            
        Raises:
            ValidationError: If validation fails
        """
        errors = self.validate(metric)
        if errors:
            raise errors[0]
    
    def _validate_required_fields(self, metric: Metric) -> List[ValidationError]:
        """Validate that all required fields are present."""
        errors = []
        
        if not metric.name or not metric.name.strip():
            errors.append(
                MissingFieldError(
                    message="Metric name is required and cannot be empty",
                    field="name",
                    value=metric.name
                )
            )
        
        if not metric.expression or not metric.expression.strip():
            errors.append(
                MissingFieldError(
                    message="Metric expression is required and cannot be empty",
                    field="expression",
                    value=metric.expression
                )
            )
        
        if not metric.aggregation or not str(metric.aggregation).strip():
            errors.append(
                MissingFieldError(
                    message="Aggregation type is required and cannot be empty",
                    field="aggregation",
                    value=metric.aggregation
                )
            )
        
        return errors
    
    def _validate_field_formats(self, metric: Metric) -> List[ValidationError]:
        """Validate field formats (name patterns, etc.)."""
        errors = []
        
        if metric.name and not self.METRIC_NAME_PATTERN.match(metric.name):
            errors.append(
                ValidationError(
                    message=(
                        f"Metric name '{metric.name}' is invalid. "
                        "Metric names must start with a letter and contain only "
                        "letters, numbers, and underscores."
                    ),
                    field="name",
                    value=metric.name
                )
            )
        
        return errors
    
    def _validate_aggregation(self, metric: Metric) -> List[ValidationError]:
        """Validate aggregation type."""
        errors = []
        
        if not metric.aggregation:
            return errors  # Already handled in required fields
        
        # Get aggregation as string
        agg_str = str(metric.aggregation).strip().lower()
        
        # Check against valid aggregation types
        valid_aggregations = {at.value for at in AggregationType}
        
        if agg_str not in valid_aggregations:
            valid_list = ", ".join(sorted(valid_aggregations))
            errors.append(
                InvalidAggregationError(
                    message=(
                        f"Invalid aggregation type '{metric.aggregation}'. "
                        f"Valid aggregation types are: {valid_list}"
                    ),
                    field="aggregation",
                    value=metric.aggregation
                )
            )
        
        return errors
    
    def _validate_dimensions(self, metric: Metric) -> List[ValidationError]:
        """Validate dimensions structure and allowlist."""
        errors = []
        
        if not metric.dimensions:
            return errors  # Dimensions are optional
        
        seen_dimensions = set()
        
        for i, dim in enumerate(metric.dimensions):
            # Handle both Dimension objects and strings
            if isinstance(dim, Dimension):
                dim_name = dim.name
                dim_obj = dim
            elif isinstance(dim, str):
                dim_name = dim
                dim_obj = None
            else:
                errors.append(
                    InvalidDimensionError(
                        message=(
                            f"Dimension at index {i} has invalid type '{type(dim).__name__}'. "
                            "Dimensions must be strings or Dimension objects."
                        ),
                        field=f"dimensions[{i}]",
                        value=dim
                    )
                )
                continue
            
            # Check for empty dimension name
            if not dim_name or not dim_name.strip():
                errors.append(
                    InvalidDimensionError(
                        message="Dimension name cannot be empty",
                        field=f"dimensions[{i}]",
                        value=dim_name
                    )
                )
                continue
            
            # Check dimension name format
            if not self.DIMENSION_NAME_PATTERN.match(dim_name):
                errors.append(
                    InvalidDimensionError(
                        message=(
                            f"Dimension name '{dim_name}' is invalid. "
                            "Dimension names must start with a letter and contain only "
                            "letters, numbers, and underscores."
                        ),
                        field=f"dimensions[{i}]",
                        value=dim_name
                    )
                )
            
            # Check for duplicate dimensions
            if dim_name in seen_dimensions:
                errors.append(
                    InvalidDimensionError(
                        message=(
                            f"Duplicate dimension '{dim_name}' found. "
                            "Each dimension can only be specified once."
                        ),
                        field=f"dimensions[{i}]",
                        value=dim_name
                    )
                )
            else:
                seen_dimensions.add(dim_name)
            
            # Check against registry if enabled
            if self.use_registry and self.registry is not None:
                if not self.registry.is_registered(dim_name):
                    if self.registry.is_strict_mode():
                        valid_list = ", ".join(sorted(self.registry.get_names()))
                        errors.append(
                            InvalidDimensionError(
                                message=(
                                    f"Unknown dimension '{dim_name}'. "
                                    f"Dimension must be registered in the DimensionRegistry. "
                                    f"Registered dimensions are: {valid_list}"
                                ),
                                field=f"dimensions[{i}]",
                                value=dim_name
                            )
                        )
                    # In non-strict mode, we allow unregistered dimensions but could warn
            # Check against allowlist if provided (only if not using registry or registry not strict)
            elif self.allowed_dimensions is not None:
                if dim_name not in self.allowed_dimensions:
                    valid_list = ", ".join(sorted(self.allowed_dimensions))
                    errors.append(
                        InvalidDimensionError(
                            message=(
                                f"Unknown dimension '{dim_name}'. "
                                f"Allowed dimensions are: {valid_list}"
                            ),
                            field=f"dimensions[{i}]",
                            value=dim_name
                        )
                    )
        
        return errors
    
    def _validate_time_window(self, window: Union[str, TimeWindow]) -> List[ValidationError]:
        """Validate time window format and values."""
        errors = []
        
        if window is None:
            return errors
        
        # If it's a string, try to parse it
        if isinstance(window, str):
            window_str = window.strip()
            
            if not window_str:
                errors.append(
                    InvalidTimeWindowError(
                        message="Time window cannot be an empty string",
                        field="window",
                        value=window
                    )
                )
                return errors
            
            # Check format: should be number followed by unit
            if not window_str[-1].isalpha():
                errors.append(
                    InvalidTimeWindowError(
                        message=(
                            f"Invalid time window format '{window}'. "
                            "Time windows must be in the format '<number><unit>' "
                            "(e.g., '7d', '24h', '30d')."
                        ),
                        field="window",
                        value=window
                    )
                )
                return errors
            
            unit = window_str[-1]
            try:
                value = int(window_str[:-1])
            except ValueError:
                errors.append(
                    InvalidTimeWindowError(
                        message=(
                            f"Invalid time window value in '{window}'. "
                            "The numeric part must be a valid integer."
                        ),
                        field="window",
                        value=window
                    )
                )
                return errors
        elif isinstance(window, TimeWindow):
            # TimeWindow might have been created with invalid format
            # Check if it has valid structure
            value = window.value
            unit = window.unit
            
            if unit is None:
                errors.append(
                    InvalidTimeWindowError(
                        message=(
                            f"TimeWindow object has no unit specified. "
                            "Time windows must include a unit (e.g., 'd', 'h', 'm')."
                        ),
                        field="window",
                        value=window
                    )
                )
                return errors
        else:
            errors.append(
                InvalidTimeWindowError(
                    message=(
                        f"Time window must be a string or TimeWindow object, "
                        f"got {type(window).__name__}"
                    ),
                    field="window",
                    value=window
                )
            )
            return errors
        
        # Validate unit
        if unit not in self.allowed_time_units:
            valid_units = ", ".join(sorted(self.allowed_time_units))
            errors.append(
                InvalidTimeWindowError(
                    message=(
                        f"Invalid time window unit '{unit}' in '{window}'. "
                        f"Valid units are: {valid_units}"
                    ),
                    field="window",
                    value=window
                )
            )
        
        # Validate value range
        if value < self.min_time_value:
            errors.append(
                InvalidTimeWindowError(
                    message=(
                        f"Time window value {value} is too small. "
                        f"Minimum allowed value is {self.min_time_value}."
                    ),
                    field="window",
                    value=window
                )
            )
        
        if value > self.max_time_value:
            errors.append(
                InvalidTimeWindowError(
                    message=(
                        f"Time window value {value} is too large. "
                        f"Maximum allowed value is {self.max_time_value}."
                    ),
                    field="window",
                    value=window
                )
            )
        
        return errors
    
    def _validate_expression(self, metric: Metric) -> List[ValidationError]:
        """
        Perform basic validation on the expression.
        
        This is a basic check - full expression validation would require
        parsing and understanding the expression language.
        """
        errors = []
        
        if not metric.expression:
            return errors  # Already handled in required fields
        
        expression = metric.expression.strip()
        
        # Check for empty expression
        if not expression:
            errors.append(
                InvalidExpressionError(
                    message="Expression cannot be empty",
                    field="expression",
                    value=metric.expression
                )
            )
        
        # Basic check: expression should not be just whitespace
        if not expression or expression.isspace():
            errors.append(
                InvalidExpressionError(
                    message="Expression cannot be just whitespace",
                    field="expression",
                    value=metric.expression
                )
            )
        
        return errors

