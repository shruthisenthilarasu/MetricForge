"""
Base storage interface for MetricForge.

Defines the abstraction for data storage backends, allowing
the system to work with different data sources (in-memory, Pandas, SQL, etc.)
without changing the aggregation engine.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime


class Storage(ABC):
    """
    Abstract base class for storage backends.
    
    This interface defines the contract that all storage backends must implement.
    It abstracts away the underlying data source, allowing the aggregation engine
    to work with in-memory data, Pandas DataFrames, SQL databases, or other sources.
    
    The interface is designed to be simple but extensible, supporting:
    - Basic query operations
    - Time-based filtering
    - Field selection
    - Future extensions for SQL-like operations
    """
    
    @abstractmethod
    def query(
        self,
        time_filter: Optional[Dict[str, datetime]] = None,
        filters: Optional[List[Dict[str, Any]]] = None,
        fields: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Query data from storage.
        
        Args:
            time_filter: Optional dict with 'start' and 'end' datetime keys
            filters: Optional list of filter conditions
            fields: Optional list of field names to return (None = all fields)
            
        Returns:
            List of row dictionaries matching the query
        """
        pass
    
    @abstractmethod
    def get_all(self) -> List[Dict[str, Any]]:
        """
        Get all data from storage.
        
        Returns:
            List of all row dictionaries
        """
        pass
    
    @abstractmethod
    def count(self) -> int:
        """
        Get the total number of rows in storage.
        
        Returns:
            Number of rows
        """
        pass
    
    def get_fields(self) -> List[str]:
        """
        Get list of available field names.
        
        Default implementation queries one row and extracts keys.
        Backends can override for better performance.
        
        Returns:
            List of field names
        """
        sample = self.query(limit=1) if hasattr(self, 'query') else self.get_all()[:1]
        if sample:
            return list(sample[0].keys())
        return []

