"""
Command-line interface for MetricForge.

Provides commands for managing metrics, executing queries, and managing data.
"""

import click
import json
import sys
from pathlib import Path
from typing import List, Optional
from datetime import datetime, timezone

from metricforge import MetricForge
from metricforge.core import Metric
from metricforge.core.registry import get_registry as get_dimension_registry
from metricforge.cli.registry import MetricRegistry
from metricforge.storage import InMemoryStorage, PandasStorage, DuckDBStorage
from metricforge.errors import QueryError


# Global registry instance
_registry: Optional[MetricRegistry] = None


def get_registry() -> MetricRegistry:
    """Get or create global metric registry."""
    global _registry
    if _registry is None:
        _registry = MetricRegistry()
    return _registry


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    MetricForge - A programmable analytics framework for defining and querying metrics.
    
    Use this CLI to register metrics, execute queries, and manage your analytics data.
    """
    pass


# ============================================================================
# Metrics Commands
# ============================================================================

@cli.group()
def metrics():
    """Manage metrics."""
    pass


@metrics.command("list")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def metrics_list(output_json: bool):
    """List all registered metrics."""
    registry = get_registry()
    metric_names = registry.list_names()
    
    if not metric_names:
        click.echo("No metrics registered. Use 'metricforge metrics register' to add one.")
        return
    
    if output_json:
        metrics_data = []
        for name in metric_names:
            info = registry.get_info(name)
            if info:
                metrics_data.append(info)
        click.echo(json.dumps(metrics_data, indent=2))
    else:
        click.echo(f"\nRegistered Metrics ({len(metric_names)}):")
        click.echo("=" * 70)
        for name in metric_names:
            metric = registry.get(name)
            if metric:
                click.echo(f"\n  {click.style(name, fg='cyan', bold=True)}")
                if metric.description:
                    click.echo(f"    Description: {metric.description}")
                click.echo(f"    Expression: {metric.expression}")
                click.echo(f"    Aggregation: {metric.aggregation}")
                if metric.dimensions:
                    click.echo(f"    Dimensions: {', '.join(str(d) for d in metric.dimensions)}")
                if metric.window:
                    click.echo(f"    Time Window: {metric.window}")
        click.echo()


@metrics.command("register")
@click.argument("name")
@click.option("--expression", "-e", required=True, help="Metric expression (e.g., 'revenue', 'purchases / sessions')")
@click.option("--aggregation", "-a", required=True, help="Aggregation type (sum, count, average, ratio, etc.)")
@click.option("--dimensions", "-d", multiple=True, help="Dimensions (can specify multiple times)")
@click.option("--window", "-w", help="Time window (e.g., '7d', '30d', 'monthly')")
@click.option("--description", help="Metric description")
@click.option("--metadata", help="JSON metadata string")
def metrics_register(
    name: str,
    expression: str,
    aggregation: str,
    dimensions: tuple,
    window: Optional[str],
    description: Optional[str],
    metadata: Optional[str]
):
    """Register a new metric."""
    registry = get_registry()
    
    if registry.exists(name):
        if not click.confirm(f"Metric '{name}' already exists. Overwrite?"):
            click.echo("Cancelled.")
            return
    
    # Parse metadata
    metadata_dict = {}
    if metadata:
        try:
            metadata_dict = json.loads(metadata)
        except json.JSONDecodeError:
            click.echo(f"Error: Invalid JSON in metadata: {metadata}", err=True)
            sys.exit(1)
    
    # Create metric
    try:
        metric = Metric(
            name=name,
            expression=expression,
            aggregation=aggregation,
            dimensions=list(dimensions) if dimensions else [],
            window=window,
            description=description,
            metadata=metadata_dict
        )
        
        registry.register(metric)
        click.echo(click.style(f"✓ Metric '{name}' registered successfully!", fg='green'))
        
    except Exception as e:
        click.echo(click.style(f"Error registering metric: {e}", fg='red'), err=True)
        sys.exit(1)


@metrics.command("show")
@click.argument("name")
@click.option("--json", "output_json", is_flag=True, help="Output as JSON")
def metrics_show(name: str, output_json: bool):
    """Show details of a specific metric."""
    registry = get_registry()
    
    if not registry.exists(name):
        click.echo(click.style(f"Error: Metric '{name}' not found.", fg='red'), err=True)
        sys.exit(1)
    
    metric = registry.get(name)
    info = registry.get_info(name)
    
    if output_json:
        click.echo(json.dumps(info, indent=2))
    else:
        click.echo(f"\nMetric: {click.style(name, fg='cyan', bold=True)}")
        click.echo("=" * 70)
        if metric:
            if metric.description:
                click.echo(f"Description: {metric.description}")
            click.echo(f"Expression: {metric.expression}")
            click.echo(f"Aggregation: {metric.aggregation}")
            if metric.dimensions:
                click.echo(f"Dimensions: {', '.join(str(d) for d in metric.dimensions)}")
            else:
                click.echo("Dimensions: (none)")
            if metric.window:
                click.echo(f"Time Window: {metric.window}")
            else:
                click.echo("Time Window: (none)")
            if metric.metadata:
                click.echo(f"Metadata: {json.dumps(metric.metadata, indent=2)}")
            if info and 'created_at' in info:
                click.echo(f"Created: {info['created_at']}")
        click.echo()


@metrics.command("delete")
@click.argument("name")
@click.option("--force", "-f", is_flag=True, help="Skip confirmation")
def metrics_delete(name: str, force: bool):
    """Delete a metric."""
    registry = get_registry()
    
    if not registry.exists(name):
        click.echo(click.style(f"Error: Metric '{name}' not found.", fg='red'), err=True)
        sys.exit(1)
    
    if not force:
        if not click.confirm(f"Delete metric '{name}'?"):
            click.echo("Cancelled.")
            return
    
    if registry.delete(name):
        click.echo(click.style(f"✓ Metric '{name}' deleted.", fg='green'))
    else:
        click.echo(click.style(f"Error: Failed to delete metric '{name}'.", fg='red'), err=True)
        sys.exit(1)


# ============================================================================
# Query Commands
# ============================================================================

@cli.command("query")
@click.argument("metrics", nargs=-1, required=True)
@click.option("--dimensions", "-d", multiple=True, help="Dimensions to group by")
@click.option("--start-date", help="Start date (YYYY-MM-DD or ISO format)")
@click.option("--end-date", help="End date (YYYY-MM-DD or ISO format)")
@click.option("--time-window", "-w", help="Time window (e.g., '7d', '30d')")
@click.option("--data", help="Path to JSON data file")
@click.option("--storage", type=click.Choice(['memory', 'pandas', 'duckdb']), default='memory',
              help="Storage backend to use")
@click.option("--output", "-o", type=click.Choice(['table', 'json', 'csv']), default='table',
              help="Output format")
@click.option("--output-file", help="Output file path (for JSON/CSV)")
def query(
    metrics: tuple,
    dimensions: tuple,
    start_date: Optional[str],
    end_date: Optional[str],
    time_window: Optional[str],
    data: Optional[str],
    storage: str,
    output: str,
    output_file: Optional[str]
):
    """Execute a metric query."""
    registry = get_registry()
    
    # Load metrics
    metric_objects = []
    metric_definitions = {}
    
    for metric_name in metrics:
        # Check if it's a registered metric
        metric = registry.get(metric_name)
        if metric:
            metric_objects.append(metric)
        else:
            # Try to parse as inline definition (name=expression:aggregation)
            if '=' in metric_name and ':' in metric_name:
                parts = metric_name.split('=', 1)
                name = parts[0]
                expr_agg = parts[1].split(':', 1)
                if len(expr_agg) == 2:
                    metric_definitions[name] = {
                        'expression': expr_agg[0],
                        'aggregation': expr_agg[1]
                    }
                    click.echo(click.style(f"Warning: Using inline metric definition for '{name}'", fg='yellow'))
            else:
                click.echo(click.style(f"Error: Metric '{metric_name}' not found in registry.", fg='red'), err=True)
                click.echo("Register it with: metricforge metrics register")
                sys.exit(1)
    
    if not metric_objects and not metric_definitions:
        click.echo(click.style("Error: No valid metrics found.", fg='red'), err=True)
        sys.exit(1)
    
    # Load data
    data_list = []
    if data:
        try:
            with open(data, 'r') as f:
                data_list = json.load(f)
            
            # Parse timestamp strings to datetime objects if needed
            for row in data_list:
                if 'timestamp' in row and isinstance(row['timestamp'], str):
                    try:
                        # Try ISO format first
                        row['timestamp'] = datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00'))
                    except ValueError:
                        # Try common formats
                        for fmt in ['%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d']:
                            try:
                                row['timestamp'] = datetime.strptime(row['timestamp'], fmt)
                                break
                            except ValueError:
                                continue
        except (IOError, json.JSONDecodeError) as e:
            click.echo(click.style(f"Error loading data file: {e}", fg='red'), err=True)
            sys.exit(1)
    else:
        click.echo(click.style("Warning: No data file specified. Query will run on empty dataset.", fg='yellow'))
    
    # Set up storage
    if storage == 'pandas':
        try:
            storage_backend = PandasStorage(data_list)
        except ImportError:
            click.echo(click.style("Error: pandas not installed. Install with: pip install pandas", fg='red'), err=True)
            sys.exit(1)
    elif storage == 'duckdb':
        try:
            storage_backend = DuckDBStorage(data_list)
        except ImportError:
            click.echo(click.style("Error: duckdb not installed. Install with: pip install duckdb", fg='red'), err=True)
            sys.exit(1)
    else:
        storage_backend = InMemoryStorage(data_list)
    
    # Create MetricForge instance with reference time
    # Use current time as reference for time window calculations
    reference_time = datetime.now(timezone.utc)
    mf = MetricForge(storage=storage_backend, reference_time=reference_time)
    
    # Parse dates
    start_dt = None
    end_dt = None
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        except ValueError:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            except ValueError:
                click.echo(click.style(f"Error: Invalid start date format: {start_date}", fg='red'), err=True)
                sys.exit(1)
    
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        except ValueError:
            try:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d')
            except ValueError:
                click.echo(click.style(f"Error: Invalid end date format: {end_date}", fg='red'), err=True)
                sys.exit(1)
    
    # Execute query
    try:
        results = mf.query(
            metrics=metric_objects if metric_objects else list(metric_definitions.keys()),
            dimensions=list(dimensions) if dimensions else None,
            start_date=start_dt,
            end_date=end_dt,
            time_window=time_window,
            return_dataframe=(output == 'csv'),
            **metric_definitions
        )
        
        # Output results
        if output == 'json':
            output_data = json.dumps(results, indent=2, default=str)
            if output_file:
                with open(output_file, 'w') as f:
                    f.write(output_data)
            else:
                click.echo(output_data)
        elif output == 'csv':
            try:
                import pandas as pd
                # Convert results to CSV
                for metric_name, metric_results in results.items():
                    if isinstance(metric_results, list):
                        df = pd.DataFrame(metric_results)
                        csv_data = df.to_csv(index=False)
                        if output_file:
                            filename = output_file if len(results) == 1 else f"{output_file}.{metric_name}.csv"
                            with open(filename, 'w') as f:
                                f.write(csv_data)
                        else:
                            click.echo(f"\n{metric_name}:")
                            click.echo(csv_data)
            except ImportError:
                click.echo(click.style("Error: pandas required for CSV output", fg='red'), err=True)
                sys.exit(1)
        else:  # table
            _print_table_results(results)
    
    except QueryError as e:
        click.echo(click.style(f"\nQuery Error: {e}", fg='red'), err=True)
        if hasattr(e, 'explain'):
            click.echo("\n" + e.explain())
        sys.exit(1)
    except Exception as e:
        click.echo(click.style(f"\nError executing query: {e}", fg='red'), err=True)
        sys.exit(1)


def _print_table_results(results: dict):
    """Print query results in table format."""
    click.echo("\n" + "=" * 70)
    click.echo("Query Results")
    click.echo("=" * 70)
    
    for metric_name, metric_results in results.items():
        click.echo(f"\n{click.style(metric_name, fg='cyan', bold=True)}:")
        click.echo("-" * 70)
        
        if not metric_results:
            click.echo("  (no results)")
            continue
        
        if isinstance(metric_results, list) and len(metric_results) > 0:
            # Get all keys from all result rows
            all_keys = set()
            for row in metric_results:
                all_keys.update(row.keys())
            
            # Print header
            headers = sorted(all_keys)
            header_line = "  " + " | ".join(f"{h:15}" for h in headers)
            click.echo(header_line)
            click.echo("  " + "-" * (len(header_line) - 2))
            
            # Print rows
            for row in metric_results:
                row_line = "  " + " | ".join(f"{str(row.get(h, '')):15}" for h in headers)
                click.echo(row_line)
        else:
            click.echo(f"  {metric_results}")
    
    click.echo()


# ============================================================================
# Data Commands
# ============================================================================

@cli.group()
def data():
    """Manage data."""
    pass


@data.command("add")
@click.argument("file", type=click.Path(exists=True))
@click.option("--format", "file_format", type=click.Choice(['json', 'jsonl']), default='json',
              help="File format")
def data_add(file: str, file_format: str):
    """Add data from a file (for future use with persistent storage)."""
    click.echo(click.style("Note: Data is currently loaded per-query. This command is for future use.", fg='yellow'))
    click.echo(f"To use data in queries, specify --data {file} with the query command.")


# ============================================================================
# Dimensions Commands
# ============================================================================

@cli.group()
def dimensions():
    """Manage dimensions."""
    pass


@dimensions.command("list")
def dimensions_list():
    """List all registered dimensions."""
    registry = get_dimension_registry()
    dimensions = registry.get_all()
    
    if not dimensions:
        click.echo("No dimensions registered.")
        return
    
    click.echo(f"\nRegistered Dimensions ({len(dimensions)}):")
    click.echo("=" * 70)
    for dim in dimensions:
        click.echo(f"  {click.style(dim.name, fg='cyan', bold=True)}")
        click.echo(f"    Type: {dim.dtype}")
        if dim.description:
            click.echo(f"    Description: {dim.description}")
    click.echo()


@dimensions.command("register")
@click.argument("name")
@click.option("--dtype", "-t", default="string", help="Data type (string, int, float, etc.)")
@click.option("--description", help="Dimension description")
def dimensions_register(name: str, dtype: str, description: Optional[str]):
    """Register a new dimension."""
    from metricforge.core import Dimension
    
    registry = get_dimension_registry()
    
    if registry.is_registered(name):
        if not click.confirm(f"Dimension '{name}' already exists. Overwrite?"):
            click.echo("Cancelled.")
            return
    
    registry.register(name=name, dtype=dtype, description=description, overwrite=True)
    click.echo(click.style(f"✓ Dimension '{name}' registered successfully!", fg='green'))


def main():
    """Main CLI entry point."""
    cli()


if __name__ == "__main__":
    main()
