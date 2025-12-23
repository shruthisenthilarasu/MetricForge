# MetricForge CLI

The MetricForge CLI provides a command-line interface for managing metrics, executing queries, and working with analytics data.

## Installation

After installing MetricForge, the CLI is available as the `metricforge` command:

```bash
metricforge --help
```

## Commands

### Metrics Management

#### Register a Metric

```bash
metricforge metrics register <name> \
  --expression "revenue" \
  --aggregation "sum" \
  --dimensions channel country \
  --window "7d" \
  --description "Total revenue"
```

#### List All Metrics

```bash
metricforge metrics list
```

#### Show Metric Details

```bash
metricforge metrics show <name>
```

#### Delete a Metric

```bash
metricforge metrics delete <name>
```

### Query Execution

#### Basic Query

```bash
metricforge query revenue \
  --data data.json \
  --dimensions channel
```

#### Query with Time Window

```bash
metricforge query revenue \
  --data data.json \
  --time-window "7d" \
  --dimensions channel
```

#### Query with Date Range

```bash
metricforge query revenue \
  --data data.json \
  --start-date "2024-01-01" \
  --end-date "2024-01-31" \
  --dimensions channel country
```

#### Query Multiple Metrics

```bash
metricforge query revenue sessions \
  --data data.json \
  --dimensions channel
```

#### Output Formats

**JSON:**
```bash
metricforge query revenue --data data.json --output json
```

**CSV:**
```bash
metricforge query revenue --data data.json --output csv --output-file results.csv
```

**Table (default):**
```bash
metricforge query revenue --data data.json
```

### Dimensions Management

#### Register a Dimension

```bash
metricforge dimensions register channel \
  --dtype string \
  --description "Marketing channel"
```

#### List Dimensions

```bash
metricforge dimensions list
```

### Data Management

#### Add Data (Future)

```bash
metricforge data add data.json
```

Note: Currently, data is loaded per-query using the `--data` option.

## Storage Backends

You can specify different storage backends for query execution:

```bash
# In-memory (default)
metricforge query revenue --data data.json --storage memory

# Pandas (requires pandas)
metricforge query revenue --data data.json --storage pandas

# DuckDB (requires duckdb)
metricforge query revenue --data data.json --storage duckdb
```

## Data File Format

Data files should be JSON arrays of objects. Each object should have a `timestamp` field:

```json
[
  {
    "timestamp": "2024-01-14T12:00:00+00:00",
    "channel": "email",
    "country": "US",
    "revenue": 100.0,
    "sessions": 10
  },
  {
    "timestamp": "2024-01-13T12:00:00+00:00",
    "channel": "social",
    "country": "UK",
    "revenue": 200.0,
    "sessions": 20
  }
]
```

## Metric Registry

Metrics are stored in `~/.metricforge/metrics.json`. This file is automatically created when you register your first metric.

## Examples

### Complete Workflow

```bash
# 1. Register a metric
metricforge metrics register revenue \
  --expression "revenue" \
  --aggregation "sum" \
  --dimensions channel country \
  --window "7d" \
  --description "Total revenue"

# 2. Register dimensions
metricforge dimensions register channel --dtype string
metricforge dimensions register country --dtype string

# 3. Execute a query
metricforge query revenue \
  --data my_data.json \
  --dimensions channel \
  --time-window "7d"

# 4. View results as JSON
metricforge query revenue \
  --data my_data.json \
  --output json
```

### Advanced Query

```bash
# Query multiple metrics with date range
metricforge query revenue conversion_rate \
  --data data.json \
  --dimensions channel country \
  --start-date "2024-01-01" \
  --end-date "2024-01-31" \
  --output json
```

## Error Handling

The CLI provides clear error messages when queries fail:

```bash
$ metricforge query invalid_metric --data data.json
Error: Metric 'invalid_metric' not found in registry.
Register it with: metricforge metrics register
```

## Tips

1. **Use descriptive metric names**: Choose names that clearly describe what the metric measures.

2. **Register dimensions**: Register dimensions before using them in metrics for better validation.

3. **Time windows vs date ranges**: Use `--time-window` for relative time periods (e.g., "7d") and `--start-date`/`--end-date` for absolute date ranges.

4. **Output formats**: Use JSON output for programmatic processing, CSV for spreadsheet analysis, and table for quick viewing.

5. **Storage backends**: Use `pandas` or `duckdb` for larger datasets for better performance.

