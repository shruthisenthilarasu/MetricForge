"""
In-memory storage backend.

Simple storage implementation using Python lists and dictionaries.
Suitable for small datasets and testing.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

from metricforge.storage.base import Storage


class InMemoryStorage(Storage):
    """
    In-memory storage backend using Python lists.
    
    Stores data as a list of dictionaries in memory.
    Simple and fast for small to medium datasets.
    """
    
    def __init__(self, data: Optional[List[Dict[str, Any]]] = None):
        """
        Initialize in-memory storage.
        
        Args:
            data: Optional initial data (list of row dictionaries)
        """
        self._data = data if data is not None else []
        self._timestamp_field = "timestamp"  # Default timestamp field name
    
    def add(self, row: Dict[str, Any]) -> None:
        """
        Add a single row to storage.
        
        Args:
            row: Dictionary representing a row
        """
        self._data.append(row)
    
    def add_batch(self, rows: List[Dict[str, Any]]) -> None:
        """
        Add multiple rows to storage.
        
        Args:
            rows: List of row dictionaries
        """
        self._data.extend(rows)
    
    def query(
        self,
        time_filter: Optional[Dict[str, datetime]] = None,
        filters: Optional[List[Dict[str, Any]]] = None,
        fields: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Query data with optional filters."""
        result = list(self._data)
        
        # Apply time filter
        if time_filter:
            start = time_filter.get("start")
            end = time_filter.get("end")
            result = self._apply_time_filter(result, start, end)
        
        # Apply other filters
        if filters:
            for filter_cond in filters:
                result = self._apply_filter(result, filter_cond)
        
        # Select fields
        if fields:
            result = [{k: row.get(k) for k in fields if k in row} for row in result]
        
        return result
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all data."""
        return list(self._data)
    
    def count(self) -> int:
        """Get total row count."""
        return len(self._data)
    
    def clear(self) -> None:
        """Clear all data."""
        self._data = []
    
    def _apply_time_filter(
        self,
        data: List[Dict[str, Any]],
        start: Optional[datetime],
        end: Optional[datetime]
    ) -> List[Dict[str, Any]]:
        """Apply time-based filter."""
        filtered = []
        
        for row in data:
            if self._timestamp_field not in row:
                continue
            
            timestamp = row[self._timestamp_field]
            
            # Handle string timestamps
            if isinstance(timestamp, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    continue
            
            if not isinstance(timestamp, datetime):
                continue
            
            # Make timezone-aware if needed
            if timestamp.tzinfo is None:
                from datetime import timezone
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            
            # Check range
            if start and timestamp < start:
                continue
            if end and timestamp > end:
                continue
            
            filtered.append(row)
        
        return filtered
    
    def _apply_filter(
        self,
        data: List[Dict[str, Any]],
        filter_cond: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Apply a filter condition."""
        filtered = []
        field = filter_cond.get("field")
        operator = filter_cond.get("operator", "equals")
        value = filter_cond.get("value")
        
        for row in data:
            if field not in row:
                continue
            
            row_value = row[field]
            
            if operator == "equals" and row_value == value:
                filtered.append(row)
            elif operator == "not_equals" and row_value != value:
                filtered.append(row)
            elif operator == "greater_than" and row_value > value:
                filtered.append(row)
            elif operator == "less_than" and row_value < value:
                filtered.append(row)
            elif operator == "in" and row_value in value:
                filtered.append(row)
            elif operator == "not_in" and row_value not in value:
                filtered.append(row)
            elif operator == "is_null" and row_value is None:
                filtered.append(row)
            elif operator == "is_not_null" and row_value is not None:
                filtered.append(row)
        
        return filtered

