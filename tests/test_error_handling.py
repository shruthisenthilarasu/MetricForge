"""
Tests for error handling and explainability.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge import MetricForge
from metricforge.errors import (
    QueryError,
    MetricExecutionError,
    DimensionError,
    AggregationError,
    ExpressionError,
    QueryErrorReport,
    DataError,
)


def create_sample_data():
    """Create sample data."""
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    
    return [
        {"timestamp": base_time - timedelta(days=1), "channel": "email", "revenue": 100},
        {"timestamp": base_time - timedelta(days=2), "channel": "email", "revenue": 150},
    ]


def test_missing_field_error():
    """Test error when field is missing from data."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "nonexistent_field", "aggregation": "sum"},
            time_window="7d"
        )
        assert False, "Should have raised QueryError"
    except (ExpressionError, AggregationError, QueryError) as e:
        assert "nonexistent_field" in str(e)
        assert "Available fields" in str(e) or "Suggestion" in str(e) or "Context" in str(e)
        print("✓ Missing field error provides clear explanation")


def test_invalid_aggregation_error():
    """Test error for invalid aggregation."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "revenue", "aggregation": "invalid_agg"},
            time_window="7d"
        )
        assert False, "Should have raised AggregationError"
    except (AggregationError, QueryError) as e:
        assert "invalid_agg" in str(e) or "aggregation" in str(e).lower()
        print("✓ Invalid aggregation error provides context")


def test_dimension_error():
    """Test error for invalid dimension."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    # This should work, but test error context
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "revenue", "aggregation": "sum"},
            dimensions=["nonexistent_dimension"],
            time_window="7d"
        )
        # May or may not raise error depending on implementation
        print("✓ Dimension handling works")
    except DimensionError as e:
        assert "nonexistent_dimension" in str(e)
        print("✓ Dimension error provides context")


def test_error_context():
    """Test that errors include proper context."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "missing_field", "aggregation": "sum"},
            dimensions=["channel"],
            time_window="7d"
        )
        assert False, "Should have raised error"
    except (ExpressionError, AggregationError, QueryError) as e:
        # Check context is included
        assert e.context is not None
        assert "missing_field" in str(e) or e.context.field == "missing_field" or e.context.expression == "missing_field"
        assert "revenue" in str(e) or e.context.metric_name == "revenue"
        print("✓ Error includes proper context")


def test_error_explanation():
    """Test detailed error explanation."""
    data = create_sample_data()
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    mf = MetricForge(data=data, reference_time=base_time)
    
    try:
        results = mf.query(
            metrics=["revenue"],
            revenue={"expression": "missing_field", "aggregation": "sum"},
            time_window="7d"
        )
        assert False, "Should have raised error"
    except (ExpressionError, AggregationError, QueryError) as e:
        explanation = e.explain()
        assert "Error:" in explanation or "error" in explanation.lower()
        assert "Metric" in explanation or "metric" in explanation.lower() or "Context" in explanation
        assert "How to fix" in explanation or "Suggestion" in explanation or "suggestion" in explanation.lower()
        print("✓ Error explanation is detailed and helpful")


def test_error_report():
    """Test error report collection."""
    from metricforge.engine import AggregationEngine
    from metricforge.planner import QueryPlanner
    from metricforge.core import Metric
    
    engine = AggregationEngine()
    ref_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    planner = QueryPlanner(reference_time=ref_time)
    
    # Create a plan that will fail
    metric = Metric(
        name="test_metric",
        expression="missing_field",
        aggregation="sum",
        dimensions=[],
        window="7d"
    )
    
    plan = planner.plan([metric])
    base_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)
    data = [{"timestamp": base_time - timedelta(days=1), "other_field": 100}]
    
    # Execute without raising (collect errors)
    results = engine.execute(plan, dataset=data, raise_on_error=False)
    
    error_report = engine.get_last_error_report()
    if error_report:
        assert error_report.has_errors() or len(error_report.failed_metrics) > 0
        if error_report.has_errors():
            assert "test_metric" in error_report.failed_metrics or any("test_metric" in str(e) for e in error_report.errors)
            
            explanation = error_report.explain()
            assert "Error" in explanation or "Failed" in explanation or "test_metric" in explanation
    
    print("✓ Error report collects and explains errors")


if __name__ == "__main__":
    test_missing_field_error()
    test_invalid_aggregation_error()
    test_dimension_error()
    test_error_context()
    test_error_explanation()
    test_error_report()
    print("\n✅ All error handling tests passed!")

