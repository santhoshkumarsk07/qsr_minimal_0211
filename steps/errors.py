"""Our own error types, so main.py can catch exactly what it expects."""

class DataError(Exception):
    """An input file is missing, empty, or has the wrong columns."""


class BadRow(Exception):
    """One row is not valid. The message is the reason."""


class ReportError(Exception):
    """The report could not be written."""
