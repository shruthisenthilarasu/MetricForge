"""
Example demonstrating MetricForge validation capabilities.

This example shows how to use the validation module to validate
metric definitions and get clear, actionable error messages.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric
from metricforge.validation import (
    MetricValidator,
    ValidationError,
    MissingFieldError,
    InvalidAggregationError,
    InvalidDimensionError,
    InvalidTimeWindowError,
)


def main():
    """Demonstrate validation features."""
    
    print("=" * 60)
    print("MetricForge Validation Examples")
    print("=" * 60)
    print()
    
    # Example 1: Valid metric
    print("Example 1: Valid Metric")
    print("-" * 60)
    validator = MetricValidator()
    valid_metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    errors = validator.validate(valid_metric)
    if errors:
        print(f"❌ Validation failed with {len(errors)} errors:")
        for error in errors:
            print(f"   - {error}")
    else:
        print("✅ Metric is valid!")
    print()
    
    # Example 2: Missing required fields
    print("Example 2: Missing Required Fields")
    print("-" * 60)
    invalid_metric = Metric(
        name="",  # Missing name
        expression="",  # Missing expression
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(invalid_metric)
    print(f"Found {len(errors)} validation errors:")
    for error in errors:
        print(f"   ❌ {error}")
    print()
    
    # Example 3: Invalid aggregation type
    print("Example 3: Invalid Aggregation Type")
    print("-" * 60)
    invalid_agg_metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="invalid_aggregation",  # Invalid
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(invalid_agg_metric)
    for error in errors:
        if isinstance(error, InvalidAggregationError):
            print(f"   ❌ {error}")
            print(f"      This error message shows valid options!")
    print()
    
    # Example 4: Invalid time window
    print("Example 4: Invalid Time Window")
    print("-" * 60)
    invalid_window_metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7x"  # Invalid unit 'x'
    )
    
    errors = validator.validate(invalid_window_metric)
    for error in errors:
        if isinstance(error, InvalidTimeWindowError):
            print(f"   ❌ {error}")
    print()
    
    # Example 5: Unknown dimensions (with allowlist)
    print("Example 5: Unknown Dimensions (with Allowlist)")
    print("-" * 60)
    allowed_dims = {"channel", "country", "device", "platform"}
    strict_validator = MetricValidator(allowed_dimensions=allowed_dims)
    
    unknown_dim_metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "unknown_dimension"],  # 'unknown_dimension' not allowed
        window="7d"
    )
    
    errors = strict_validator.validate(unknown_dim_metric)
    for error in errors:
        if isinstance(error, InvalidDimensionError):
            print(f"   ❌ {error}")
    print()
    
    # Example 6: Multiple errors
    print("Example 6: Multiple Validation Errors")
    print("-" * 60)
    very_invalid_metric = Metric(
        name="",  # Missing
        expression="",  # Missing
        aggregation="invalid",  # Invalid
        dimensions=["channel", "channel"],  # Duplicate
        window="7x"  # Invalid
    )
    
    errors = validator.validate(very_invalid_metric)
    print(f"Found {len(errors)} validation errors:")
    for i, error in enumerate(errors, 1):
        print(f"   {i}. {error}")
    print()
    
    # Example 7: Using validate_or_raise
    print("Example 7: Using validate_or_raise (Fail Fast)")
    print("-" * 60)
    try:
        validator.validate_or_raise(invalid_metric)
        print("✅ Validation passed (unexpected)")
    except ValidationError as e:
        print(f"   ❌ Validation failed: {e}")
        print("   This is useful when you want to fail fast on the first error.")
    print()
    
    print("=" * 60)
    print("Validation examples complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()

