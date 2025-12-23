"""
Plugin registry for MetricForge.

Manages registration, discovery, and validation of plugins.
Provides a central registry for all custom metric logic and aggregations.
"""

from typing import Dict, List, Optional, Type, Set
from collections import defaultdict

from metricforge.plugins.base import (
    Plugin,
    AggregationPlugin,
    MetricLogicPlugin,
    PluginMetadata,
)


class PluginRegistry:
    """
    Registry for MetricForge plugins.
    
    Manages plugin registration, discovery, and validation.
    Provides a singleton pattern for global plugin access.
    
    Features:
    - Plugin registration and unregistration
    - Runtime discovery
    - Validation
    - Plugin lookup by name
    - Tag-based discovery
    """
    
    _instance: Optional['PluginRegistry'] = None
    
    def __new__(cls):
        """Singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._aggregation_plugins: Dict[str, AggregationPlugin] = {}
            cls._instance._metric_plugins: Dict[str, MetricLogicPlugin] = {}
            cls._instance._all_plugins: Dict[str, Plugin] = {}
            cls._instance._tags_index: Dict[str, Set[str]] = defaultdict(set)
        return cls._instance
    
    def register(self, plugin: Plugin) -> None:
        """
        Register a plugin.
        
        Args:
            plugin: Plugin instance to register
            
        Raises:
            ValueError: If plugin validation fails or name conflicts
        """
        # Validate plugin
        errors = plugin.validate()
        if errors:
            raise ValueError(
                f"Plugin validation failed for '{plugin.metadata.name}': "
                f"{'; '.join(errors)}"
            )
        
        plugin_name = plugin.metadata.name
        
        # Check for name conflicts
        if plugin_name in self._all_plugins:
            raise ValueError(
                f"Plugin with name '{plugin_name}' is already registered"
            )
        
        # Register based on type
        if isinstance(plugin, AggregationPlugin):
            agg_name = plugin.aggregation_name
            if agg_name in self._aggregation_plugins:
                raise ValueError(
                    f"Aggregation '{agg_name}' is already registered"
                )
            self._aggregation_plugins[agg_name] = plugin
        elif isinstance(plugin, MetricLogicPlugin):
            metric_name = plugin.metric_name
            if metric_name in self._metric_plugins:
                raise ValueError(
                    f"Metric logic for '{metric_name}' is already registered"
                )
            self._metric_plugins[metric_name] = plugin
        
        # Register in global registry
        self._all_plugins[plugin_name] = plugin
        
        # Index by tags
        for tag in plugin.metadata.tags:
            self._tags_index[tag].add(plugin_name)
        
        # Initialize plugin
        plugin.initialize()
    
    def unregister(self, plugin_name: str) -> bool:
        """
        Unregister a plugin.
        
        Args:
            plugin_name: Name of plugin to unregister
            
        Returns:
            True if plugin was removed, False if not found
        """
        if plugin_name not in self._all_plugins:
            return False
        
        plugin = self._all_plugins[plugin_name]
        
        # Remove from type-specific registries
        if isinstance(plugin, AggregationPlugin):
            agg_name = plugin.aggregation_name
            if agg_name in self._aggregation_plugins:
                del self._aggregation_plugins[agg_name]
        elif isinstance(plugin, MetricLogicPlugin):
            metric_name = plugin.metric_name
            if metric_name in self._metric_plugins:
                del self._metric_plugins[metric_name]
        
        # Remove from tags index
        for tag in plugin.metadata.tags:
            if plugin_name in self._tags_index[tag]:
                self._tags_index[tag].remove(plugin_name)
        
        # Cleanup and remove
        plugin.cleanup()
        del self._all_plugins[plugin_name]
        
        return True
    
    def get_aggregation_plugin(self, aggregation_name: str) -> Optional[AggregationPlugin]:
        """
        Get an aggregation plugin by name.
        
        Args:
            aggregation_name: Name of the aggregation function
            
        Returns:
            AggregationPlugin if found, None otherwise
        """
        return self._aggregation_plugins.get(aggregation_name)
    
    def get_metric_plugin(self, metric_name: str) -> Optional[MetricLogicPlugin]:
        """
        Get a metric logic plugin by name.
        
        Args:
            metric_name: Name of the metric
            
        Returns:
            MetricLogicPlugin if found, None otherwise
        """
        return self._metric_plugins.get(metric_name)
    
    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """
        Get any plugin by name.
        
        Args:
            plugin_name: Name of the plugin
            
        Returns:
            Plugin if found, None otherwise
        """
        return self._all_plugins.get(plugin_name)
    
    def list_plugins(self, tag: Optional[str] = None) -> List[PluginMetadata]:
        """
        List all registered plugins.
        
        Args:
            tag: Optional tag to filter by
            
        Returns:
            List of plugin metadata
        """
        if tag:
            plugin_names = self._tags_index.get(tag, set())
            plugins = [self._all_plugins[name] for name in plugin_names if name in self._all_plugins]
        else:
            plugins = list(self._all_plugins.values())
        
        return [plugin.metadata for plugin in plugins]
    
    def list_aggregation_plugins(self) -> List[str]:
        """
        List all registered aggregation function names.
        
        Returns:
            List of aggregation names
        """
        return list(self._aggregation_plugins.keys())
    
    def list_metric_plugins(self) -> List[str]:
        """
        List all registered metric logic plugin names.
        
        Returns:
            List of metric names
        """
        return list(self._metric_plugins.keys())
    
    def discover_plugins(self, package_name: str) -> List[str]:
        """
        Discover plugins in a package.
        
        Looks for classes that inherit from Plugin base classes
        and can be automatically registered.
        
        Args:
            package_name: Name of the package to search
            
        Returns:
            List of discovered plugin names
        """
        discovered = []
        
        try:
            import importlib
            import inspect
            
            module = importlib.import_module(package_name)
            
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (issubclass(obj, Plugin) and 
                    obj is not Plugin and 
                    obj is not AggregationPlugin and 
                    obj is not MetricLogicPlugin):
                    try:
                        plugin_instance = obj()
                        self.register(plugin_instance)
                        discovered.append(plugin_instance.metadata.name)
                    except Exception as e:
                        # Skip plugins that can't be instantiated
                        continue
        
        except ImportError:
            # Package not found
            pass
        
        return discovered
    
    def clear(self) -> None:
        """Clear all registered plugins."""
        # Cleanup all plugins
        for plugin in list(self._all_plugins.values()):
            plugin.cleanup()
        
        self._aggregation_plugins.clear()
        self._metric_plugins.clear()
        self._all_plugins.clear()
        self._tags_index.clear()
    
    def count(self) -> int:
        """Get total number of registered plugins."""
        return len(self._all_plugins)


def get_registry() -> PluginRegistry:
    """
    Get the global plugin registry instance.
    
    Returns:
        Singleton PluginRegistry instance
    """
    return PluginRegistry()

