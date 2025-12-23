"""
Example demonstrating DimensionRegistry usage.

This example shows how to use the DimensionRegistry to manage
dimensions globally and prevent metrics from using undefined dimensions.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from metricforge.core import (
    Metric,
    Dimension,
    DimensionRegistry,
    get_registry,
)
from metricforge.validation import MetricValidator


def main():
    """Demonstrate DimensionRegistry features."""
    
    print("=" * 70)
    print("MetricForge DimensionRegistry Examples")
    print("=" * 70)
    print()
    
    # Get the global registry
    registry = get_registry()
    registry.clear()  # Start fresh
    
    # Example 1: Register dimensions
    print("Example 1: Registering Dimensions")
    print("-" * 70)
    
    registry.register(
        name="channel",
        dtype="string",
        description="Marketing channel (e.g., email, social, paid search)"
    )
    
    registry.register(
        name="country",
        dtype="string",
        description="ISO country code"
    )
    
    registry.register(
        name="device",
        dtype="string",
        description="Device type (mobile, desktop, tablet)"
    )
    
    registry.register(
        name="platform",
        dtype="string",
        description="Platform (iOS, Android, Web)"
    )
    
    print(f"Registered {len(registry)} dimensions:")
    for dim in registry.get_all():
        print(f"  - {dim.name} ({dim.dtype}): {dim.description}")
    print()
    
    # Example 2: Query dimensions
    print("Example 2: Querying Dimensions")
    print("-" * 70)
    
    channel_dim = registry.get("channel")
    print(f"Retrieved 'channel' dimension: {channel_dim}")
    print(f"Is 'channel' registered? {registry.is_registered('channel')}")
    print(f"Is 'unknown' registered? {registry.is_registered('unknown')}")
    print(f"All dimension names: {sorted(registry.get_names())}")
    print()
    
    # Example 3: Create metrics with registered dimensions
    print("Example 3: Using Registered Dimensions in Metrics")
    print("-" * 70)
    
    metric1 = Metric(
        name="conversion_rate",
        expression="purchases / sessions",
        aggregation="ratio",
        dimensions=["channel", "country"],  # Using registered dimensions
        window="7d"
    )
    
    validator = MetricValidator(use_registry=True)
    errors = validator.validate(metric1)
    
    if errors:
        print(f"❌ Validation failed: {errors}")
    else:
        print("✅ Metric with registered dimensions is valid!")
        print(f"   Metric: {metric1.name}")
        print(f"   Dimensions: {[d.name for d in metric1.dimensions]}")
    print()
    
    # Example 4: Strict mode - prevent unregistered dimensions
    print("Example 4: Strict Mode - Preventing Unregistered Dimensions")
    print("-" * 70)
    
    registry.set_strict_mode(True)
    print(f"Strict mode enabled: {registry.is_strict_mode()}")
    
    # Try to create metric with unregistered dimension
    invalid_metric = Metric(
        name="revenue",
        expression="sum(revenue)",
        aggregation="sum",
        dimensions=["channel", "unknown_dimension"],  # 'unknown_dimension' not registered
        window="7d"
    )
    
    errors = validator.validate(invalid_metric)
    if errors:
        print(f"❌ Validation caught unregistered dimension:")
        for error in errors:
            if "unknown_dimension" in str(error):
                print(f"   {error}")
    print()
    
    # Example 5: Non-strict mode - allow unregistered dimensions
    print("Example 5: Non-Strict Mode - Allowing Unregistered Dimensions")
    print("-" * 70)
    
    registry.set_strict_mode(False)
    print(f"Strict mode disabled: {registry.is_strict_mode()}")
    
    errors = validator.validate(invalid_metric)
    if errors:
        print(f"❌ Validation errors: {len(errors)}")
    else:
        print("✅ Metric with unregistered dimension passes (non-strict mode)")
    print()
    
    # Example 6: Resolve dimensions
    print("Example 6: Resolving Dimensions")
    print("-" * 70)
    
    # Resolve from string
    dim1 = registry.resolve_dimension("channel")
    print(f"Resolved 'channel' from string: {dim1}")
    
    # Resolve from Dimension object
    dim_obj = Dimension(name="country")
    dim2 = registry.resolve_dimension(dim_obj)
    print(f"Resolved 'country' from Dimension object: {dim2}")
    
    # Try to resolve unregistered
    dim3 = registry.resolve_dimension("unknown")
    print(f"Resolved 'unknown': {dim3}")
    print()
    
    # Example 7: Using 'in' operator
    print("Example 7: Using 'in' Operator")
    print("-" * 70)
    
    print(f"'channel' in registry: {'channel' in registry}")
    print(f"'unknown' in registry: {'unknown' in registry}")
    print()
    
    # Example 8: Real-world scenario
    print("Example 8: Real-World Scenario - BI System Simulation")
    print("-" * 70)
    
    print("Simulating a BI system where dimensions are defined in a catalog:")
    print()
    
    # Clear and set up a production-like registry
    registry.clear()
    registry.set_strict_mode(True)
    
    # Register all available dimensions (like a data dictionary)
    dimensions_catalog = [
        ("channel", "string", "Marketing channel"),
        ("country", "string", "ISO country code"),
        ("device", "string", "Device type"),
        ("platform", "string", "Platform"),
        ("product_category", "string", "Product category"),
        ("user_segment", "string", "User segment"),
    ]
    
    for name, dtype, desc in dimensions_catalog:
        registry.register(name, dtype, desc)
    
    print(f"Data Dictionary: {len(registry)} dimensions registered")
    print("Available dimensions:")
    for dim in registry.get_all():
        print(f"  • {dim.name} ({dim.dtype})")
    print()
    
    # Now create metrics - only registered dimensions allowed
    metrics = [
        Metric(
            name="conversion_rate",
            expression="purchases / sessions",
            aggregation="ratio",
            dimensions=["channel", "country"],
            window="7d"
        ),
        Metric(
            name="revenue",
            expression="sum(revenue)",
            aggregation="sum",
            dimensions=["device", "platform"],
            window="30d"
        ),
    ]
    
    print("Creating metrics with registered dimensions:")
    for metric in metrics:
        errors = validator.validate(metric)
        if errors:
            print(f"  ❌ {metric.name}: Validation failed")
        else:
            print(f"  ✅ {metric.name}: Valid (dimensions: {[d.name for d in metric.dimensions]})")
    
    print()
    print("=" * 70)
    print("Registry examples complete!")
    print("=" * 70)


if __name__ == "__main__":
    main()

