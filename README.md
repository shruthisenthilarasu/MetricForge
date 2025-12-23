# MetricForge

**A programmable analytics framework for defining and querying metrics.**

MetricForge provides a flexible, extensible platform for building analytics systems. It separates metric definition from execution, enabling powerful query planning, multiple storage backends, and a clean plugin architecture.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Core Abstractions](#core-abstractions)
- [Design Tradeoffs](#design-tradeoffs)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [CLI](#cli)
- [Plugins](#plugins)
- [Storage Backends](#storage-backends)
- [Error Handling](#error-handling)
- [Development](#development)

## Overview

MetricForge is designed for teams building analytics platforms, BI tools, or data products. It provides:

- **Declarative Metric Definitions**: Define metrics as data structures, not code
- **Query Planning**: Intelligent planning separates "what" from "how"
- **Multiple Storage Backends**: In-memory, Pandas, DuckDB, and extensible to SQL
- **Plugin System**: Extend aggregations and metric logic without modifying core
- **Comprehensive Validation**: Catch errors early with clear, contextual messages
- **CLI Interface**: Full command-line interface for metric management and queries
- **Production-Ready Error Handling**: Detailed error messages with context and suggestions

## Architecture

MetricForge follows a **layered architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                    Public API Layer                      │
│  (MetricForge class, query function, CLI)                │
└─────────────────────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼──────┐  ┌───────▼──────┐  ┌───────▼──────┐
│   Planner   │  │    Engine    │  │   Storage    │
│  (Planning) │  │ (Execution)  │  │  (Data)      │
└─────────────┘  └──────────────┘  └──────────────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────┐
│              Core Abstractions                           │
│  (Metric, Dimension, TimeWindow, ExecutionPlan)        │
└──────────────────────────────────────────────────────────┘
```

### Key Design Principles

1. **Separation of Planning and Execution**: The planner creates an abstract execution plan; the engine executes it. This enables optimization, testing, and multiple execution strategies.

2. **Storage Abstraction**: Storage backends implement a simple interface, allowing the engine to work with any data source (in-memory, Pandas, SQL, etc.).

3. **Validation at Boundaries**: Validation happens at API boundaries, not deep in the execution path, providing clear error messages.

4. **Plugin Architecture**: Core aggregations are built-in, but custom aggregations can be added via plugins without modifying core code.

## Core Abstractions

### Metric

A `Metric` is the fundamental unit of analytics. It defines:
- **What** to measure (expression)
- **How** to aggregate it (aggregation type)
- **How** to segment it (dimensions)
- **When** to measure it (time window)

```python
from metricforge import Metric

metric = Metric(
    name="conversion_rate",
    expression="purchases / sessions",
    aggregation="ratio",
    dimensions=["channel", "country"],
    window="7d",
    description="Conversion rate by channel and country"
)
```

### Dimension

Dimensions segment metrics for analysis. They can be registered globally:

```python
from metricforge import Dimension, get_registry

registry = get_registry()
registry.register(
    name="channel",
    dtype="string",
    description="Marketing channel"
)
```

### TimeWindow

Time windows define the temporal scope of metrics:

- **Duration-based**: `"7d"`, `"30d"`, `"1h"`
- **Calendar-based**: `"daily"`, `"weekly"`, `"monthly"`

### ExecutionPlan

An `ExecutionPlan` is the output of the planner. It describes:
- Required aggregations
- Grouping operations
- Time filters
- Execution stages (for dependencies)

The plan is **abstract** - it doesn't specify SQL or implementation details, just the logical operations needed.

## Design Tradeoffs

### 1. Planning vs. Execution Separation

**Decision**: Separate planner and engine into distinct components.

**Tradeoffs**:
- ✅ **Pros**: 
  - Enables query optimization before execution
  - Makes testing easier (test plans independently)
  - Allows multiple execution strategies (in-memory, SQL, distributed)
  - Clear separation of concerns
- ❌ **Cons**:
  - Slightly more complex architecture
  - Two-phase execution (planning then execution)

**Rationale**: The benefits of separation far outweigh the complexity. This is a standard pattern in query engines (SQL planners, Spark, etc.) and enables future optimizations.

### 2. Storage Abstraction

**Decision**: Abstract storage behind a simple interface.

**Tradeoffs**:
- ✅ **Pros**:
  - Works with any data source
  - Easy to add new backends (DuckDB, PostgreSQL, etc.)
  - Testable with in-memory storage
- ❌ **Cons**:
  - Some backends can't express all operations efficiently
  - May need backend-specific optimizations later

**Rationale**: Flexibility is crucial for analytics systems. Different use cases need different storage (small data → in-memory, large data → DuckDB/SQL).

### 3. Validation at Boundaries

**Decision**: Validate at API entry points, not deep in execution.

**Tradeoffs**:
- ✅ **Pros**:
  - Clear error messages with context
  - Fail fast with helpful suggestions
  - Doesn't pollute execution code
- ❌ **Cons**:
  - Some errors only discovered at execution time
  - Need to handle both validation and execution errors

**Rationale**: Better developer experience. Users get immediate feedback on invalid metrics.

### 4. Plugin System

**Decision**: Allow plugins for custom aggregations and metric logic.

**Tradeoffs**:
- ✅ **Pros**:
  - Extensible without modifying core
  - Users can add domain-specific aggregations
  - Keeps core lean
- ❌ **Cons**:
  - Plugin API must be stable
  - Need to validate plugins

**Rationale**: Extensibility is essential for analytics platforms. Different domains need different aggregations (median, percentile, custom business logic).

### 5. In-Memory First, SQL Later

**Decision**: Start with in-memory execution, add SQL backends later.

**Tradeoffs**:
- ✅ **Pros**:
  - Simpler initial implementation
  - Works for small-to-medium datasets
  - Easier to test and debug
- ❌ **Cons**:
  - Doesn't scale to very large datasets
  - SQL backends added later may need different optimizations

**Rationale**: Start simple, add complexity when needed. In-memory works for many use cases, and SQL backends can be added incrementally.

## Installation

```bash
pip install metricforge
```

Or install from source:

```bash
git clone https://github.com/shruthisenthilarasu/MetricForge.git
cd MetricForge
pip install -e .
```

## Quick Start

```python
from metricforge import MetricForge
from datetime import datetime, timezone

# Sample data
data = [
    {"timestamp": datetime.now(timezone.utc), "channel": "email", "revenue": 100},
    {"timestamp": datetime.now(timezone.utc), "channel": "social", "revenue": 200},
]

# Create MetricForge instance
mf = MetricForge(data=data)

# Query metrics
results = mf.query(
    metrics=["revenue"],
    revenue={"expression": "revenue", "aggregation": "sum"},
    dimensions=["channel"],
    time_window="7d"
)

print(results)
# {'revenue': [{'channel': 'email', 'revenue': 100}, {'channel': 'social', 'revenue': 200}]}
```

## Usage

### Programmatic API

```python
from metricforge import MetricForge, Metric

# Define metrics
revenue_metric = Metric(
    name="revenue",
    expression="revenue",
    aggregation="sum",
    dimensions=["channel", "country"],
    window="7d"
)

# Create instance and query
mf = MetricForge(data=my_data)
results = mf.query(metrics=[revenue_metric], dimensions=["channel"])
```

### CLI

```bash
# Register a metric
metricforge metrics register revenue \
  --expression "revenue" \
  --aggregation "sum" \
  --dimensions channel country \
  --window "7d"

# Execute query
metricforge query revenue --data data.json --dimensions channel
```

See [CLI_README.md](CLI_README.md) for full CLI documentation.

## CLI

MetricForge includes a full command-line interface:

- **Metric Management**: Register, list, show, delete metrics
- **Query Execution**: Execute queries with various options
- **Dimension Management**: Register and list dimensions
- **Multiple Output Formats**: Table, JSON, CSV

See [CLI_README.md](CLI_README.md) for details.

## Plugins

Extend MetricForge with custom aggregations:

```python
from metricforge import AggregationPlugin, PluginMetadata, get_registry

class MedianPlugin(AggregationPlugin):
    @property
    def metadata(self):
        return PluginMetadata(name='median', version='1.0.0')
    
    @property
    def aggregation_name(self):
        return 'median'
    
    def aggregate(self, values, distinct=False):
        return statistics.median(values) if values else None

# Register plugin
registry = get_registry()
registry.register(MedianPlugin())
```

See [examples/plugins_example.py](examples/plugins_example.py) for more.

## Storage Backends

### In-Memory Storage

Default backend for small datasets:

```python
from metricforge.storage import InMemoryStorage

storage = InMemoryStorage(data)
```

### Pandas Storage

For medium datasets with better performance:

```python
from metricforge.storage import PandasStorage

storage = PandasStorage(data)
```

### DuckDB Storage

For large datasets with SQL-like performance:

```python
from metricforge.storage import DuckDBStorage

storage = DuckDBStorage(data)
```

## Error Handling

MetricForge provides detailed, contextual error messages:

```python
from metricforge.errors import QueryError, ExpressionError

try:
    results = mf.query(metrics=["revenue"], ...)
except ExpressionError as e:
    print(e.explain())
    # Error: Field 'missing_field' not found in data
    # Affected Metric: revenue
    # Suggestion: Available fields: timestamp, channel, revenue
```

Errors include:
- **Context**: Which metric, dimension, or time window caused the issue
- **Suggestions**: How to fix the problem
- **Detailed Explanations**: Full context for debugging

## Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python tests/test_edge_cases.py
```

### Project Structure

```
metricforge/
├── core/          # Core models (Metric, Dimension, TimeWindow)
├── planner/       # Query planning logic
├── engine/        # Execution engine
├── storage/       # Storage backends
├── validation/    # Validation logic
├── cli/           # Command-line interface
├── utils/         # Utility functions
└── plugins/       # Plugin system
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

(To be determined)

## Design Documentation

For detailed design decisions, see [DESIGN.md](DESIGN.md).
