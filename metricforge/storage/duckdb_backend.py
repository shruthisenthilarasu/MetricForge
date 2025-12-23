"""
DuckDB-based SQL storage backend.

Provides a SQL storage implementation using DuckDB, an embedded analytical database.
Translates query plans into SQL queries and executes them efficiently.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import json

try:
    import duckdb
    DUCKDB_AVAILABLE = True
except ImportError:
    DUCKDB_AVAILABLE = False

from metricforge.storage.base import Storage


class DuckDBStorage(Storage):
    """
    DuckDB-based SQL storage backend.
    
    Uses DuckDB, an embedded analytical database, to store and query metric data.
    Translates execution plan filters into SQL queries for efficient execution.
    
    Features:
    - SQL query generation from abstract plans
    - Efficient filtering and aggregation
    - Embedded database (no server required)
    - Fast analytical queries
    """
    
    def __init__(
        self,
        connection_string: Optional[str] = None,
        table_name: str = "metrics",
        in_memory: bool = True
    ):
        """
        Initialize DuckDB storage.
        
        Args:
            connection_string: Optional path to DuckDB database file.
                If None and in_memory=True, uses in-memory database.
            table_name: Name of the table to store data in
            in_memory: If True, use in-memory database (default: True)
            
        Raises:
            ImportError: If duckdb is not installed
        """
        if not DUCKDB_AVAILABLE:
            raise ImportError(
                "duckdb is required for DuckDBStorage. "
                "Install it with: pip install duckdb"
            )
        
        self.table_name = table_name
        self.in_memory = in_memory
        
        # Create connection
        if in_memory:
            self.conn = duckdb.connect()
        else:
            self.conn = duckdb.connect(connection_string or ":memory:")
        
        self._timestamp_field = "timestamp"
        self._table_created = False
    
    def create_table_from_data(self, data: List[Dict[str, Any]]) -> None:
        """
        Create table schema from sample data.
        
        Args:
            data: Sample data to infer schema from
        """
        if not data:
            return
        
        # Infer column types from first row
        columns = []
        sample_row = data[0]
        
        for col_name, value in sample_row.items():
            if isinstance(value, (int, float)):
                col_type = "DOUBLE" if isinstance(value, float) else "BIGINT"
            elif isinstance(value, datetime):
                col_type = "TIMESTAMP"
            elif isinstance(value, bool):
                col_type = "BOOLEAN"
            else:
                col_type = "VARCHAR"
            
            columns.append(f"{self._escape_identifier(col_name)} {col_type}")
        
        # Create table
        create_sql = f"""
        CREATE TABLE IF NOT EXISTS {self._escape_identifier(self.table_name)} (
            {', '.join(columns)}
        )
        """
        
        self.conn.execute(create_sql)
        self._table_created = True
    
    def add(self, row: Dict[str, Any]) -> None:
        """Add a single row to storage."""
        self.add_batch([row])
    
    def add_batch(self, rows: List[Dict[str, Any]]) -> None:
        """Add multiple rows to storage."""
        if not rows:
            return
        
        # Create table if needed
        if not self._table_created:
            self.create_table_from_data(rows)
        
        # Convert rows to list of lists for insertion
        if not rows:
            return
        
        # Get column names
        columns = list(rows[0].keys())
        col_names = ', '.join(self._escape_identifier(c) for c in columns)
        
        # Prepare values
        values_list = []
        for row in rows:
            values = []
            for col in columns:
                val = row.get(col)
                # Format value for SQL
                if val is None:
                    values.append("NULL")
                elif isinstance(val, datetime):
                    # DuckDB expects TIMESTAMP format: 'YYYY-MM-DD HH:MM:SS'
                    # Convert to UTC and format
                    if val.tzinfo:
                        val = val.astimezone(timezone.utc)
                    formatted = val.strftime("'%Y-%m-%d %H:%M:%S'")
                    values.append(f"CAST({formatted} AS TIMESTAMP)")
                elif isinstance(val, str):
                    values.append(self._escape_string(val))
                elif isinstance(val, bool):
                    values.append("TRUE" if val else "FALSE")
                else:
                    values.append(str(val))
            values_list.append(f"({', '.join(values)})")
        
        # Insert data
        insert_sql = f"""
        INSERT INTO {self._escape_identifier(self.table_name)} ({col_names})
        VALUES {', '.join(values_list)}
        """
        
        self.conn.execute(insert_sql)
        self.conn.commit()
    
    def query(
        self,
        time_filter: Optional[Dict[str, datetime]] = None,
        filters: Optional[List[Dict[str, Any]]] = None,
        fields: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """Query data using SQL."""
        # Build SELECT clause
        if fields:
            select_fields = ', '.join(self._escape_identifier(f) for f in fields)
        else:
            select_fields = "*"
        
        sql = f"SELECT {select_fields} FROM {self._escape_identifier(self.table_name)}"
        
        # Build WHERE clause
        conditions = []
        
        # Add time filter
        if time_filter:
            start = time_filter.get("start")
            end = time_filter.get("end")
            
            if start:
                # Format datetime for DuckDB
                if start.tzinfo:
                    start = start.astimezone(timezone.utc)
                start_str = start.strftime("'%Y-%m-%d %H:%M:%S'")
                conditions.append(
                    f"{self._escape_identifier(self._timestamp_field)} >= CAST({start_str} AS TIMESTAMP)"
                )
            if end:
                # Format datetime for DuckDB
                if end.tzinfo:
                    end = end.astimezone(timezone.utc)
                end_str = end.strftime("'%Y-%m-%d %H:%M:%S'")
                conditions.append(
                    f"{self._escape_identifier(self._timestamp_field)} <= CAST({end_str} AS TIMESTAMP)"
                )
        
        # Add other filters
        if filters:
            for filter_cond in filters:
                condition = self._build_sql_condition(filter_cond)
                if condition:
                    conditions.append(condition)
        
        # Add WHERE clause if we have conditions
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        
        # Execute query
        try:
            result = self.conn.execute(sql)
            rows = result.fetchall()
            columns = [desc[0] for desc in result.description] if result.description else []
            
            # Convert to list of dictionaries
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            # If table doesn't exist, return empty list
            if "does not exist" in str(e).lower():
                return []
            raise
    
    def get_all(self) -> List[Dict[str, Any]]:
        """Get all data using SQL."""
        return self.query()
    
    def count(self) -> int:
        """Get row count using SQL."""
        sql = f"SELECT COUNT(*) as count FROM {self._escape_identifier(self.table_name)}"
        try:
            result = self.conn.execute(sql)
            row = result.fetchone()
            return row[0] if row else 0
        except Exception:
            # Table doesn't exist
            return 0
    
    def execute_sql(self, sql: str) -> List[Dict[str, Any]]:
        """
        Execute a raw SQL query.
        
        Useful for advanced operations or debugging.
        
        Args:
            sql: SQL query string
            
        Returns:
            List of result dictionaries
        """
        result = self.conn.execute(sql)
        rows = result.fetchall()
        columns = [desc[0] for desc in result.description] if result.description else []
        return [dict(zip(columns, row)) for row in rows]
    
    def close(self) -> None:
        """Close the database connection."""
        if hasattr(self, 'conn'):
            self.conn.close()
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def _build_sql_condition(self, filter_cond: Dict[str, Any]) -> Optional[str]:
        """Build SQL WHERE condition from filter."""
        field = filter_cond.get("field")
        operator = filter_cond.get("operator", "equals")
        value = filter_cond.get("value")
        
        if not field:
            return None
        
        field_escaped = self._escape_identifier(field)
        
        # Map operators to SQL
        if operator == "equals":
            return f"{field_escaped} = {self._format_value(value)}"
        elif operator == "not_equals":
            return f"{field_escaped} != {self._format_value(value)}"
        elif operator == "greater_than":
            return f"{field_escaped} > {self._format_value(value)}"
        elif operator == "greater_than_or_equal":
            return f"{field_escaped} >= {self._format_value(value)}"
        elif operator == "less_than":
            return f"{field_escaped} < {self._format_value(value)}"
        elif operator == "less_than_or_equal":
            return f"{field_escaped} <= {self._format_value(value)}"
        elif operator == "in":
            if isinstance(value, (list, tuple)):
                values_str = ', '.join(self._format_value(v) for v in value)
                return f"{field_escaped} IN ({values_str})"
        elif operator == "not_in":
            if isinstance(value, (list, tuple)):
                values_str = ', '.join(self._format_value(v) for v in value)
                return f"{field_escaped} NOT IN ({values_str})"
        elif operator == "is_null":
            return f"{field_escaped} IS NULL"
        elif operator == "is_not_null":
            return f"{field_escaped} IS NOT NULL"
        elif operator == "between":
            if isinstance(value, (list, tuple)) and len(value) == 2:
                return f"{field_escaped} BETWEEN {self._format_value(value[0])} AND {self._format_value(value[1])}"
        
        return None
    
    def _format_value(self, value: Any) -> str:
        """Format a value for SQL."""
        if value is None:
            return "NULL"
        elif isinstance(value, datetime):
            return f"'{value.isoformat()}'"
        elif isinstance(value, str):
            return self._escape_string(value)
        elif isinstance(value, (int, float)):
            return str(value)
        elif isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        else:
            return f"'{str(value)}'"
    
    def _escape_identifier(self, identifier: str) -> str:
        """Escape SQL identifier."""
        # Simple escaping - wrap in double quotes
        return f'"{identifier}"'
    
    def _escape_string(self, value: str) -> str:
        """Escape SQL string value."""
        # Escape single quotes
        escaped = value.replace("'", "''")
        return f"'{escaped}'"

