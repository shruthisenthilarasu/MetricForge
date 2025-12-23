"""
Custom exception classes for validation errors.
"""


class ValidationError(Exception):
    """
    Base exception for validation errors.
    
    Provides a clear, human-readable error message that helps users
    understand what went wrong and how to fix it.
    """
    
    def __init__(self, message: str, field: str = None, value: any = None):
        """
        Initialize validation error.
        
        Args:
            message: Human-readable error message
            field: Optional field name that caused the error
            value: Optional value that caused the error
        """
        self.message = message
        self.field = field
        self.value = value
        super().__init__(self.message)
    
    def __str__(self) -> str:
        """Return formatted error message."""
        if self.field:
            return f"Validation error in field '{self.field}': {self.message}"
        return f"Validation error: {self.message}"


class MissingFieldError(ValidationError):
    """Raised when a required field is missing."""
    pass


class InvalidAggregationError(ValidationError):
    """Raised when an invalid aggregation type is specified."""
    pass


class InvalidDimensionError(ValidationError):
    """Raised when a dimension is invalid or unknown."""
    pass


class InvalidTimeWindowError(ValidationError):
    """Raised when a time window format is invalid."""
    pass


class InvalidExpressionError(ValidationError):
    """Raised when an expression is invalid."""
    pass

