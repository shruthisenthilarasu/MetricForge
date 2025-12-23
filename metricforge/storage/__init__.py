"""
Storage layer for metric data persistence.
"""

from metricforge.storage.base import Storage
from metricforge.storage.memory import InMemoryStorage
from metricforge.storage.pandas_backend import PandasStorage
from metricforge.storage.adapter import StorageAdapter

try:
    from metricforge.storage.duckdb_backend import DuckDBStorage
    DUCKDB_AVAILABLE = True
except ImportError:
    DUCKDB_AVAILABLE = False
    DuckDBStorage = None

__all__ = [
    "Storage",
    "InMemoryStorage",
    "PandasStorage",
    "StorageAdapter",
]

if DUCKDB_AVAILABLE:
    __all__.append("DuckDBStorage")

