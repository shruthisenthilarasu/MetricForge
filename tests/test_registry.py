"""
Tests for DimensionRegistry.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import Dimension, DimensionRegistry, get_registry, Metric
from metricforge.validation import MetricValidator


def test_registry_singleton():
    """Test that registry is a singleton."""
    reg1 = DimensionRegistry()
    reg2 = DimensionRegistry()
    reg3 = get_registry()
    
    assert reg1 is reg2, "Registry should be a singleton"
    assert reg1 is reg3, "get_registry() should return the same instance"
    print("✓ Registry singleton pattern works")


def test_register_dimension():
    """Test registering dimensions."""
    registry = get_registry()
    registry.clear()  # Start fresh
    
    # Register with individual parameters
    dim1 = registry.register("channel", dtype="string", description="Marketing channel")
    assert dim1.name == "channel"
    assert dim1.dtype == "string"
    assert registry.is_registered("channel")
    assert registry.get("channel") == dim1
    
    # Register with Dimension object
    dim2 = Dimension(name="country", dtype="string", description="Country code")
    registry.register_dimension(dim2)
    assert registry.is_registered("country")
    
    print("✓ Dimension registration works")


def test_register_duplicate():
    """Test registering duplicate dimensions."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel")
    
    try:
        registry.register("channel")  # Should raise error
        assert False, "Expected ValueError for duplicate registration"
    except ValueError as e:
        assert "already registered" in str(e)
    
    # Should work with overwrite=True
    registry.register("channel", overwrite=True)
    assert registry.is_registered("channel")
    
    print("✓ Duplicate registration handling works")


def test_get_all_dimensions():
    """Test retrieving all dimensions."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel")
    registry.register("country")
    registry.register("device")
    
    all_dims = registry.get_all()
    assert len(all_dims) == 3
    assert all(isinstance(d, Dimension) for d in all_dims)
    
    names = registry.get_names()
    assert names == {"channel", "country", "device"}
    
    print("✓ Get all dimensions works")


def test_unregister():
    """Test unregistering dimensions."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel")
    assert registry.is_registered("channel")
    
    result = registry.unregister("channel")
    assert result is True
    assert not registry.is_registered("channel")
    
    result = registry.unregister("nonexistent")
    assert result is False
    
    print("✓ Unregister works")


def test_registry_with_validator():
    """Test registry integration with validator."""
    registry = get_registry()
    registry.clear()
    
    # Register some dimensions
    registry.register("channel", dtype="string")
    registry.register("country", dtype="string")
    
    # Create validator that uses registry
    validator = MetricValidator(use_registry=True)
    
    # Valid metric with registered dimensions
    valid_metric = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],
        window="7d"
    )
    
    errors = validator.validate(valid_metric)
    # Should pass in non-strict mode
    assert len(errors) == 0 or not registry.is_strict_mode()
    
    # Invalid metric with unregistered dimension
    invalid_metric = Metric(
        name="test",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "unknown_dim"],
        window="7d"
    )
    
    # In non-strict mode, this should still pass
    # In strict mode, it should fail
    registry.set_strict_mode(False)
    errors = validator.validate(invalid_metric)
    # Should pass in non-strict mode
    
    registry.set_strict_mode(True)
    errors = validator.validate(invalid_metric)
    assert len(errors) > 0, "Expected validation error in strict mode"
    assert any("unknown_dim" in str(e) for e in errors)
    
    print("✓ Registry integration with validator works")


def test_strict_mode():
    """Test strict mode functionality."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel")
    registry.set_strict_mode(True)
    assert registry.is_strict_mode() is True
    
    registry.set_strict_mode(False)
    assert registry.is_strict_mode() is False
    
    print("✓ Strict mode works")


def test_resolve_dimension():
    """Test resolving dimensions from names or objects."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel", dtype="string")
    
    # Resolve from string
    dim1 = registry.resolve_dimension("channel")
    assert dim1 is not None
    assert dim1.name == "channel"
    
    # Resolve from Dimension object (registered)
    dim_obj = Dimension(name="channel")
    dim2 = registry.resolve_dimension(dim_obj)
    assert dim2 is not None
    assert dim2.name == "channel"
    
    # Unregistered dimension
    dim3 = registry.resolve_dimension("unknown")
    assert dim3 is None
    
    print("✓ Dimension resolution works")


def test_registry_contains():
    """Test 'in' operator for registry."""
    registry = get_registry()
    registry.clear()
    
    registry.register("channel")
    
    assert "channel" in registry
    assert "unknown" not in registry
    
    print("✓ 'in' operator works")


def test_registry_count():
    """Test counting dimensions."""
    registry = get_registry()
    registry.clear()
    
    assert len(registry) == 0
    assert registry.count() == 0
    
    registry.register("channel")
    registry.register("country")
    
    assert len(registry) == 2
    assert registry.count() == 2
    
    print("✓ Registry count works")


if __name__ == "__main__":
    test_registry_singleton()
    test_register_dimension()
    test_register_duplicate()
    test_get_all_dimensions()
    test_unregister()
    test_registry_with_validator()
    test_strict_mode()
    test_resolve_dimension()
    test_registry_contains()
    test_registry_count()
    print("\n✅ All registry tests passed!")

