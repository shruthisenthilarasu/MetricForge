"""
Dimension registry for MetricForge.

This module provides a global registry for dimensions, mimicking real BI systems
where dimensions are defined in a central catalog and referenced by metrics.
"""

from typing import Dict, List, Optional, Set, Union
from metricforge.core.models import Dimension


class DimensionRegistry:
    """
    Global registry for dimensions.
    
    Stores available dimensions and their metadata (data types, descriptions).
    Prevents metrics from using undefined dimensions by maintaining a central
    catalog of valid dimensions.
    
    This mimics real BI systems where dimensions are typically defined
    in a data dictionary or metadata catalog.
    
    Attributes:
        _dimensions: Internal dictionary mapping dimension names to Dimension objects
        _strict_mode: If True, only registered dimensions can be used
    """
    
    _instance: Optional['DimensionRegistry'] = None
    _dimensions: Dict[str, Dimension] = {}
    _strict_mode: bool = False
    
    def __new__(cls):
        """Singleton pattern - ensure only one registry instance exists."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._dimensions = {}
            cls._instance._strict_mode = False
        return cls._instance
    
    def register(
        self,
        name: str,
        dtype: Optional[str] = None,
        description: Optional[str] = None,
        overwrite: bool = False
    ) -> Dimension:
        """
        Register a dimension in the global registry.
        
        Args:
            name: The name of the dimension (e.g., "channel", "country")
            dtype: Optional data type (e.g., "string", "integer", "date")
            description: Optional description of the dimension
            overwrite: If True, allow overwriting existing dimensions
            
        Returns:
            The registered Dimension object
            
        Raises:
            ValueError: If dimension already exists and overwrite=False
        """
        if name in self._dimensions and not overwrite:
            raise ValueError(
                f"Dimension '{name}' is already registered. "
                "Use overwrite=True to replace it."
            )
        
        dimension = Dimension(name=name, dtype=dtype, description=description)
        self._dimensions[name] = dimension
        return dimension
    
    def register_dimension(self, dimension: Dimension, overwrite: bool = False) -> Dimension:
        """
        Register a Dimension object in the global registry.
        
        Args:
            dimension: The Dimension object to register
            overwrite: If True, allow overwriting existing dimensions
            
        Returns:
            The registered Dimension object
            
        Raises:
            ValueError: If dimension already exists and overwrite=False
        """
        return self.register(
            name=dimension.name,
            dtype=dimension.dtype,
            description=dimension.description,
            overwrite=overwrite
        )
    
    def get(self, name: str) -> Optional[Dimension]:
        """
        Retrieve a dimension by name.
        
        Args:
            name: The name of the dimension to retrieve
            
        Returns:
            The Dimension object if found, None otherwise
        """
        return self._dimensions.get(name)
    
    def is_registered(self, name: str) -> bool:
        """
        Check if a dimension is registered.
        
        Args:
            name: The name of the dimension to check
            
        Returns:
            True if the dimension is registered, False otherwise
        """
        return name in self._dimensions
    
    def get_all(self) -> List[Dimension]:
        """
        Get all registered dimensions.
        
        Returns:
            List of all registered Dimension objects, sorted by name
        """
        return sorted(self._dimensions.values(), key=lambda d: d.name)
    
    def get_names(self) -> Set[str]:
        """
        Get all registered dimension names.
        
        Returns:
            Set of all registered dimension names
        """
        return set(self._dimensions.keys())
    
    def unregister(self, name: str) -> bool:
        """
        Unregister a dimension from the registry.
        
        Args:
            name: The name of the dimension to unregister
            
        Returns:
            True if the dimension was removed, False if it didn't exist
        """
        if name in self._dimensions:
            del self._dimensions[name]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all registered dimensions."""
        self._dimensions.clear()
    
    def count(self) -> int:
        """Get the number of registered dimensions."""
        return len(self._dimensions)
    
    def set_strict_mode(self, strict: bool = True) -> None:
        """
        Enable or disable strict mode.
        
        In strict mode, only registered dimensions can be used in metrics.
        This is enforced by the validator when using the registry.
        
        Args:
            strict: If True, enable strict mode
        """
        self._strict_mode = strict
    
    def is_strict_mode(self) -> bool:
        """
        Check if strict mode is enabled.
        
        Returns:
            True if strict mode is enabled, False otherwise
        """
        return self._strict_mode
    
    def resolve_dimension(self, name_or_dim: Union[str, Dimension]) -> Optional[Dimension]:
        """
        Resolve a dimension name or object to a registered Dimension.
        
        If a string is provided, looks up the dimension in the registry.
        If a Dimension object is provided, returns it if registered, or None.
        
        Args:
            name_or_dim: Dimension name (str) or Dimension object
            
        Returns:
            The Dimension object if found/registered, None otherwise
        """
        if isinstance(name_or_dim, str):
            return self.get(name_or_dim)
        elif isinstance(name_or_dim, Dimension):
            # Check if this dimension is registered
            registered = self.get(name_or_dim.name)
            if registered:
                return registered
            # If not registered but we have the object, return it
            # (non-strict mode allows unregistered dimensions)
            return name_or_dim
        return None
    
    def __contains__(self, name: str) -> bool:
        """Check if a dimension is registered using 'in' operator."""
        return name in self._dimensions
    
    def __len__(self) -> int:
        """Get the number of registered dimensions."""
        return len(self._dimensions)
    
    def __repr__(self) -> str:
        """Return string representation of the registry."""
        return f"DimensionRegistry(dimensions={len(self._dimensions)}, strict_mode={self._strict_mode})"


# Global registry instance
def get_registry() -> DimensionRegistry:
    """
    Get the global dimension registry instance.
    
    Returns:
        The singleton DimensionRegistry instance
    """
    return DimensionRegistry()

