"""
Error handling and explainability for MetricForge.

Provides clear, contextual error messages that explain which metric,
dimension, or time window caused query failures.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field as dataclass_field


@dataclass
class ErrorContext:
    """
    Context information for query errors.
    
    Helps explain which part of the query caused the failure.
    """
    
    metric_name: Optional[str] = None
    dimension: Optional[str] = None
    time_window: Optional[str] = None
    aggregation: Optional[str] = None
    expression: Optional[str] = None
    field: Optional[str] = None
    stage: Optional[int] = None
    additional_info: Dict[str, Any] = dataclass_field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary."""
        return {
            "metric": self.metric_name,
            "dimension": self.dimension,
            "time_window": self.time_window,
            "aggregation": self.aggregation,
            "expression": self.expression,
            "field": self.field,
            "stage": self.stage,
            **self.additional_info
        }


class QueryError(Exception):
    """
    Base exception for query execution errors.
    
    Provides clear, actionable error messages with context about
    which metric, dimension, or time window caused the issue.
    """
    
    def __init__(
        self,
        message: str,
        context: Optional[ErrorContext] = None,
        suggestion: Optional[str] = None
    ):
        """
        Initialize query error.
        
        Args:
            message: Human-readable error message
            context: Optional error context
            suggestion: Optional suggestion for fixing the error
        """
        self.message = message
        self.context = context or ErrorContext()
        self.suggestion = suggestion
        super().__init__(self.message)
    
    def __str__(self) -> str:
        """Return formatted error message with context."""
        parts = [self.message]
        
        # Add context information
        context_parts = []
        if self.context.metric_name:
            context_parts.append(f"Metric: '{self.context.metric_name}'")
        if self.context.dimension:
            context_parts.append(f"Dimension: '{self.context.dimension}'")
        if self.context.time_window:
            context_parts.append(f"Time Window: '{self.context.time_window}'")
        if self.context.aggregation:
            context_parts.append(f"Aggregation: '{self.context.aggregation}'")
        if self.context.field:
            context_parts.append(f"Field: '{self.context.field}'")
        if self.context.expression:
            context_parts.append(f"Expression: '{self.context.expression}'")
        
        if context_parts:
            parts.append(f"Context: {', '.join(context_parts)}")
        
        if self.suggestion:
            parts.append(f"Suggestion: {self.suggestion}")
        
        return " | ".join(parts)
    
    def explain(self) -> str:
        """
        Return a detailed explanation of the error.
        
        Returns:
            Detailed error explanation with context and suggestions
        """
        explanation = [f"Error: {self.message}"]
        explanation.append("")
        
        if self.context.metric_name:
            explanation.append(f"Affected Metric: {self.context.metric_name}")
        if self.context.dimension:
            explanation.append(f"Affected Dimension: {self.context.dimension}")
        if self.context.time_window:
            explanation.append(f"Time Window: {self.context.time_window}")
        if self.context.aggregation:
            explanation.append(f"Aggregation Type: {self.context.aggregation}")
        if self.context.expression:
            explanation.append(f"Expression: {self.context.expression}")
        if self.context.field:
            explanation.append(f"Field: {self.context.field}")
        
        if self.suggestion:
            explanation.append("")
            explanation.append(f"How to fix: {self.suggestion}")
        
        return "\n".join(explanation)


class MetricExecutionError(QueryError):
    """Raised when a metric fails to execute."""
    pass


class DimensionError(QueryError):
    """Raised when there's an issue with dimensions."""
    pass


class TimeWindowError(QueryError):
    """Raised when there's an issue with time windows."""
    pass


class AggregationError(QueryError):
    """Raised when aggregation fails."""
    pass


class DataError(QueryError):
    """Raised when there's an issue with the data."""
    pass


class ExpressionError(QueryError):
    """Raised when there's an issue with metric expressions."""
    pass


@dataclass
class QueryErrorReport:
    """
    Comprehensive error report for a failed query.
    
    Collects all errors that occurred during query execution
    and provides a detailed explanation.
    """
    
    errors: List[QueryError] = dataclass_field(default_factory=list)
    successful_metrics: List[str] = dataclass_field(default_factory=list)
    failed_metrics: List[str] = dataclass_field(default_factory=list)
    
    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return len(self.errors) > 0
    
    def explain(self) -> str:
        """
        Return detailed explanation of all errors.
        
        Returns:
            Multi-line explanation of all errors
        """
        if not self.errors:
            return "Query executed successfully."
        
        explanation = ["Query Execution Failed"]
        explanation.append("=" * 70)
        explanation.append("")
        
        if self.successful_metrics:
            explanation.append(f"Successfully computed {len(self.successful_metrics)} metric(s):")
            for metric in self.successful_metrics:
                explanation.append(f"  ✓ {metric}")
            explanation.append("")
        
        if self.failed_metrics:
            explanation.append(f"Failed to compute {len(self.failed_metrics)} metric(s):")
            for metric in self.failed_metrics:
                explanation.append(f"  ✗ {metric}")
            explanation.append("")
        
        explanation.append("Error Details:")
        explanation.append("-" * 70)
        
        for i, error in enumerate(self.errors, 1):
            explanation.append(f"\nError {i}:")
            explanation.append(error.explain())
            if i < len(self.errors):
                explanation.append("")
        
        return "\n".join(explanation)
    
    def __str__(self) -> str:
        """Return summary of errors."""
        if not self.errors:
            return "No errors"
        
        return f"{len(self.errors)} error(s): " + "; ".join(str(e) for e in self.errors)

