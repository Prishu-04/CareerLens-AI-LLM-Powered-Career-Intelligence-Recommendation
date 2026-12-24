"""Domain-level errors without transport or infrastructure dependencies."""


class DomainError(Exception):
    """Base class for expected domain rule violations."""
