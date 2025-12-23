"""
Tests for core data models.
"""

from metricforge.core import Metric, Dimension, TimeWindow, AggregationType


def test_metric_example():
    """Test the example metric from the requirements."""
    metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    assert metric.name == "conversion_rate"
    assert metric.expression == "purchases / sessions"
    assert metric.aggregation == "ratio"
    assert len(metric.dimensions) == 2
    assert metric.dimensions[0].name == "channel"
    assert metric.dimensions[1].name == "country"
    assert str(metric.window) == "7d"
    print("✓ Example metric test passed!")


def test_time_window():
    """Test TimeWindow creation."""
    # String format
    window1 = TimeWindow(value="7d")
    assert window1.value == 7
    assert window1.unit == "d"
    assert str(window1) == "7d"
    
    # Explicit format
    window2 = TimeWindow(value=30, unit="d")
    assert str(window2) == "30d"
    
    print("✓ TimeWindow test passed!")


def test_dimension():
    """Test Dimension creation."""
    dim = Dimension(name="channel", dtype="string", description="Marketing channel")
    assert dim.name == "channel"
    assert dim.dtype == "string"
    assert str(dim) == "channel"
    
    print("✓ Dimension test passed!")


def test_metric_with_enum():
    """Test Metric with AggregationType enum."""
    metric = Metric(
        name="total_revenue",
        expression="sum(revenue)",
        aggregation=AggregationType.SUM,
        dimensions=[Dimension(name="country")],
        window=TimeWindow(value="30d")
    )
    
    assert metric.aggregation == "sum"
    assert len(metric.dimensions) == 1
    assert isinstance(metric.dimensions[0], Dimension)
    
    print("✓ Metric with enum test passed!")


if __name__ == "__main__":
    test_metric_example()
    test_time_window()
    test_dimension()
    test_metric_with_enum()
    print("\n✅ All core model tests passed!")

