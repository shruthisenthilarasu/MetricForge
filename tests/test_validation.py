"""
Tests for metric validation module.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Metric, Dimension, TimeWindow, AggregationType
from metricforge.validation import (
    MetricValidator,
    ValidationError,
    MissingFieldError,
    InvalidAggregationError,
    InvalidDimensionError,
    InvalidTimeWindowError,
)


def test_valid_metric():
    """Test that a valid metric passes validation."""
    validator = MetricValidator()
    metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) == 0, f"Expected no errors, got: {errors}"
    print("✓ Valid metric passes validation")


def test_missing_name():
    """Test validation catches missing metric name."""
    validator = MetricValidator()
    
    # Empty name
    metric = Metric(
        name="",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for empty name"
    assert any(isinstance(e, MissingFieldError) and e.field == "name" for e in errors)
    print("✓ Missing name validation works")


def test_missing_expression():
    """Test validation catches missing expression."""
    validator = MetricValidator()
    
    metric = Metric(
        name="test_metric",
        expression="",
        aggregation="ratio",
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for empty expression"
    assert any(isinstance(e, MissingFieldError) and e.field == "expression" for e in errors)
    print("✓ Missing expression validation works")


def test_invalid_aggregation():
    """Test validation catches invalid aggregation type."""
    validator = MetricValidator()
    
    metric = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="invalid_agg",
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for invalid aggregation"
    assert any(isinstance(e, InvalidAggregationError) for e in errors)
    
    # Check error message is helpful
    agg_error = next(e for e in errors if isinstance(e, InvalidAggregationError))
    assert "invalid_agg" in str(agg_error)
    assert "Valid aggregation types" in str(agg_error)
    print("✓ Invalid aggregation validation works")


def test_invalid_time_window_format():
    """Test validation catches invalid time window format."""
    validator = MetricValidator()
    
    # Test with invalid string format (missing unit)
    window_str = "7"  # Missing unit
    errors = validator._validate_time_window(window_str)
    assert len(errors) > 0, "Expected validation error for invalid time window format"
    assert any(isinstance(e, InvalidTimeWindowError) for e in errors)
    print("✓ Invalid time window format validation works")


def test_invalid_time_window_unit():
    """Test validation catches invalid time window unit."""
    validator = MetricValidator()
    
    metric = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7x"  # 'x' is not a valid unit
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for invalid unit"
    assert any(isinstance(e, InvalidTimeWindowError) for e in errors)
    
    unit_error = next(e for e in errors if isinstance(e, InvalidTimeWindowError))
    assert "7x" in str(unit_error)
    assert "Valid units are" in str(unit_error)
    print("✓ Invalid time window unit validation works")


def test_time_window_value_range():
    """Test validation catches time window values outside allowed range."""
    validator = MetricValidator(min_time_value=1, max_time_value=30)
    
    # Too large
    metric = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="100d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for value too large"
    assert any(isinstance(e, InvalidTimeWindowError) for e in errors)
    
    # Too small
    metric2 = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="0d"
    )
    
    errors2 = validator.validate(metric2)
    assert len(errors2) > 0, "Expected validation error for value too small"
    print("✓ Time window value range validation works")


def test_dimension_allowlist():
    """Test validation with dimension allowlist."""
    allowed_dims = {"channel", "country", "device"}
    validator = MetricValidator(allowed_dimensions=allowed_dims)
    
    # Valid dimensions
    metric = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) == 0, f"Expected no errors for valid dimensions, got: {errors}"
    
    # Invalid dimension
    metric2 = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "unknown_dim"],
        window="7d"
    )
    
    errors2 = validator.validate(metric2)
    assert len(errors2) > 0, "Expected validation error for unknown dimension"
    assert any(isinstance(e, InvalidDimensionError) for e in errors2)
    
    dim_error = next(e for e in errors2 if isinstance(e, InvalidDimensionError))
    assert "unknown_dim" in str(dim_error)
    assert "Allowed dimensions" in str(dim_error)
    print("✓ Dimension allowlist validation works")


def test_duplicate_dimensions():
    """Test validation catches duplicate dimensions."""
    validator = MetricValidator()
    
    metric = Metric(
        name="test_metric",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "country", "channel"],  # duplicate
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for duplicate dimensions"
    assert any(isinstance(e, InvalidDimensionError) for e in errors)
    
    dup_error = next(e for e in errors if isinstance(e, InvalidDimensionError) and "Duplicate" in str(e))
    assert "channel" in str(dup_error)
    print("✓ Duplicate dimension validation works")


def test_invalid_metric_name_format():
    """Test validation catches invalid metric name format."""
    validator = MetricValidator()
    
    metric = Metric(
        name="123invalid",  # starts with number
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    errors = validator.validate(metric)
    assert len(errors) > 0, "Expected validation error for invalid name format"
    assert any("invalid" in str(e).lower() for e in errors)
    print("✓ Invalid metric name format validation works")


def test_multiple_errors():
    """Test that validator collects multiple errors."""
    validator = MetricValidator()
    
    metric = Metric(
        name="",  # missing
        expression="",  # missing
        aggregation="invalid",  # invalid
        dimensions=["channel", "channel"],  # duplicate
        window="7x"  # invalid unit
    )
    
    errors = validator.validate(metric)
    assert len(errors) >= 4, f"Expected at least 4 errors, got {len(errors)}"
    print(f"✓ Multiple errors collected: {len(errors)} errors found")


def test_validate_or_raise():
    """Test validate_or_raise convenience method."""
    validator = MetricValidator()
    
    metric = Metric(
        name="",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel"],
        window="7d"
    )
    
    try:
        validator.validate_or_raise(metric)
        assert False, "Expected ValidationError to be raised"
    except ValidationError as e:
        assert "name" in str(e).lower() or "required" in str(e).lower()
        print("✓ validate_or_raise works correctly")


if __name__ == "__main__":
    test_valid_metric()
    test_missing_name()
    test_missing_expression()
    test_invalid_aggregation()
    test_invalid_time_window_format()
    test_invalid_time_window_unit()
    test_time_window_value_range()
    test_dimension_allowlist()
    test_duplicate_dimensions()
    test_invalid_metric_name_format()
    test_multiple_errors()
    test_validate_or_raise()
    print("\n✅ All validation tests passed!")

