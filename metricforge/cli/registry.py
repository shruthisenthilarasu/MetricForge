"""
Metric registry for CLI persistence.

Stores and manages metrics in a JSON file for the CLI.
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from metricforge.core import Metric


class MetricRegistry:
    """
    Registry for persisting and managing metrics.
    
    Stores metrics in a JSON file in the user's home directory
    under .metricforge/metrics.json
    """
    
    def __init__(self, registry_path: Optional[str] = None):
        """
        Initialize metric registry.
        
        Args:
            registry_path: Optional path to registry file.
                Defaults to ~/.metricforge/metrics.json
        """
        if registry_path:
            self.registry_path = Path(registry_path)
        else:
            home = Path.home()
            self.registry_dir = home / ".metricforge"
            self.registry_path = self.registry_dir / "metrics.json"
        
        self.registry_path = Path(self.registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing metrics
        self._metrics: Dict[str, Dict[str, Any]] = {}
        self._load()
    
    def _load(self) -> None:
        """Load metrics from registry file."""
        if self.registry_path.exists():
            try:
                with open(self.registry_path, 'r') as f:
                    data = json.load(f)
                    self._metrics = data.get('metrics', {})
            except (json.JSONDecodeError, IOError):
                self._metrics = {}
        else:
            self._metrics = {}
    
    def _save(self) -> None:
        """Save metrics to registry file."""
        data = {
            'version': '1.0',
            'updated_at': datetime.now().isoformat(),
            'metrics': self._metrics
        }
        
        with open(self.registry_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def register(self, metric: Metric) -> None:
        """
        Register a metric.
        
        Args:
            metric: Metric to register
        """
        metric_dict = {
            'name': metric.name,
            'expression': metric.expression,
            'aggregation': str(metric.aggregation),
            'dimensions': [d if isinstance(d, str) else d.name for d in metric.dimensions],
            'window': str(metric.window) if metric.window else None,
            'description': metric.description,
            'metadata': metric.metadata,
            'created_at': datetime.now().isoformat()
        }
        
        self._metrics[metric.name] = metric_dict
        self._save()
    
    def get(self, name: str) -> Optional[Metric]:
        """
        Get a metric by name.
        
        Args:
            name: Metric name
            
        Returns:
            Metric object or None if not found
        """
        if name not in self._metrics:
            return None
        
        metric_dict = self._metrics[name]
        return Metric(
            name=metric_dict['name'],
            expression=metric_dict['expression'],
            aggregation=metric_dict['aggregation'],
            dimensions=metric_dict.get('dimensions', []),
            window=metric_dict.get('window'),
            description=metric_dict.get('description'),
            metadata=metric_dict.get('metadata', {})
        )
    
    def list_all(self) -> List[Metric]:
        """
        List all registered metrics.
        
        Returns:
            List of Metric objects
        """
        return [self.get(name) for name in self._metrics.keys()]
    
    def list_names(self) -> List[str]:
        """
        List all registered metric names.
        
        Returns:
            List of metric names
        """
        return list(self._metrics.keys())
    
    def delete(self, name: str) -> bool:
        """
        Delete a metric.
        
        Args:
            name: Metric name to delete
            
        Returns:
            True if deleted, False if not found
        """
        if name in self._metrics:
            del self._metrics[name]
            self._save()
            return True
        return False
    
    def exists(self, name: str) -> bool:
        """
        Check if a metric exists.
        
        Args:
            name: Metric name
            
        Returns:
            True if exists, False otherwise
        """
        return name in self._metrics
    
    def get_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get metric information as dictionary.
        
        Args:
            name: Metric name
            
        Returns:
            Metric info dict or None
        """
        return self._metrics.get(name)

