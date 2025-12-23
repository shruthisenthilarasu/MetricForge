"""
Storage adapter for integrating storage with the aggregation engine.

Provides a bridge between the storage abstraction and the aggregation engine,
allowing the engine to work with any storage backend.
"""

from typing import List, Dict, Any
from datetime import datetime

from metricforge.storage.base import Storage
from metricforge.planner.models import TimeFilter, FilterCondition, FilterOperator


class StorageAdapter:
    """
    Adapter that bridges storage backends with the aggregation engine.
    
    Converts execution plan filters into storage queries and retrieves
    data in the format expected by the aggregation engine.
    """
    
    def __init__(self, storage: Storage):
        """
        Initialize the storage adapter.
        
        Args:
            storage: Storage backend instance
        """
        self.storage = storage
    
    def get_data_for_plan(
        self,
        time_filter: TimeFilter = None,
        filters: List[FilterCondition] = None
    ) -> List[Dict[str, Any]]:
        """
        Get data from storage based on execution plan filters.
        
        Args:
            time_filter: Optional time filter from execution plan
            filters: Optional list of filter conditions
            
        Returns:
            List of row dictionaries
        """
        # Convert time filter
        time_filter_dict = None
        if time_filter:
            time_filter_dict = {
                "start": time_filter.start_time,
                "end": time_filter.end_time,
            }
        
        # Convert filter conditions
        filter_list = None
        if filters:
            filter_list = []
            for fc in filters:
                filter_list.append({
                    "field": fc.field,
                    "operator": fc.operator.value if hasattr(fc.operator, 'value') else str(fc.operator),
                    "value": fc.value,
                })
        
        # Query storage
        return self.storage.query(
            time_filter=time_filter_dict,
            filters=filter_list
        )
    
    def get_all_data(self) -> List[Dict[str, Any]]:
        """
        Get all data from storage.
        
        Returns:
            List of all row dictionaries
        """
        return self.storage.get_all()

