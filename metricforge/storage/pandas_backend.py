"""
Pandas-based storage backend.

Storage implementation using pandas DataFrames.
More efficient for larger datasets and provides better performance
for filtering and aggregation operations.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

from metricforge.storage.base import Storage


class PandasStorage(Storage):
    """
    Pandas-based storage backend.
    
    Uses pandas DataFrame for efficient data storage and querying.
    Better performance for larger datasets compared to in-memory storage.
    """
    
    def __init__(self, data: Optional[List[Dict[str, Any]]] = None):
        """
        Initialize pandas storage.
        
        Args:
            data: Optional initial data (list of row dictionaries)
            
        Raises:
            ImportError: If pandas is not installed
        """
        if not PANDAS_AVAILABLE:
            raise ImportError(
                "pandas is required for PandasStorage. "
                "Install it with: pip install pandas"
            )
        
        if data:
            self._df = pd.DataFrame(data)
            # Convert timestamp column to datetime if it exists
            if "timestamp" in self._df.columns:
                self._df["timestamp"] = pd.to_datetime(self._df["timestamp"])
        else:
            self._df = pd.DataFrame()
        
        self._timestamp_field = "timestamp"
    
    def add(self, row: Dict[str, Any]) -> None:
        """Add a single row to storage."""
        new_df = pd.DataFrame([row])
        if "timestamp" in new_df.columns:
            new_df["timestamp"] = pd.to_datetime(new_df["timestamp"])
        self._df = pd.concat([self._df, new_df], ignore_index=True)
    
    def add_batch(self, rows: List[Dict[str, Any]]) -> None:
        """Add multiple rows to storage."""
        if not rows:
            return
        
        new_df = pd.DataFrame(rows)
        if "timestamp" in new_df.columns:
            new_df["timestamp"] = pd.to_datetime(new_df["timestamp"])
        self._df = pd.concat([self._df, new_df], ignore_index=True)
    
    def query(
        self,
        time_filter: Optional[Dict[str, datetime]] = None,
        filters: Optional[List[Dict[str, Any]]] = None,
        fields: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Query data with optional filters."""
        df = self._df.copy()
        
        # Apply time filter
        if time_filter and self._timestamp_field in df.columns:
            start = time_filter.get("start")
            end = time_filter.get("end")
            
            if start:
                df = df[df[self._timestamp_field] >= start]
            if end:
                df = df[df[self._timestamp_field] <= end]
        
        # Apply other filters
        if filters:
            for filter_cond in filters:
                df = self._apply_filter(df, filter_cond)
        
        # Select fields
        if fields:
            available_fields = [f for f in fields if f in df.columns]
            if available_fields:
                df = df[available_fields]
        
        # Convert to list of dicts
        return df.to_dict("records")
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all data."""
        return self._df.to_dict("records")
    
    def count(self) -> int:
        """Get total row count."""
        return len(self._df)
    
    def clear(self) -> None:
        """Clear all data."""
        self._df = pd.DataFrame()
    
    def _apply_filter(self, df: "pd.DataFrame", filter_cond: Dict[str, Any]) -> "pd.DataFrame":
        """Apply a filter condition to DataFrame."""
        field = filter_cond.get("field")
        operator = filter_cond.get("operator", "equals")
        value = filter_cond.get("value")
        
        if field not in df.columns:
            return df
        
        if operator == "equals":
            return df[df[field] == value]
        elif operator == "not_equals":
            return df[df[field] != value]
        elif operator == "greater_than":
            return df[df[field] > value]
        elif operator == "less_than":
            return df[df[field] < value]
        elif operator == "in":
            return df[df[field].isin(value)]
        elif operator == "not_in":
            return df[~df[field].isin(value)]
        elif operator == "is_null":
            return df[df[field].isna()]
        elif operator == "is_not_null":
            return df[df[field].notna()]
        else:
            return df
    
    def get_dataframe(self) -> "pd.DataFrame":
        """
        Get the underlying pandas DataFrame.
        
        Useful for advanced operations or debugging.
        
        Returns:
            pandas DataFrame
        """
        return self._df

