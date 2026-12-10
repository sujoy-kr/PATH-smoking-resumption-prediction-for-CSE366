"""Shared error types. Messages never include respondent IDs."""


class CohortError(ValueError):
    """An input/contract/integrity error."""


class BoundaryError(CohortError):
    """A sanitized model/input protocol violation."""
