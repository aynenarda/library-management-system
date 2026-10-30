"""Exceptions used by the library system.

Each error type maps to one HTTP status code in the API:
    ValidationError   -> 400 (bad input)
    NotFoundError     -> 404 (unknown book, member or loan)
    BusinessRuleError -> 409 (input is fine, but a library rule forbids it)
"""


class LibraryError(Exception):
    """Base class. `code` is a short machine-readable reason, e.g. 'LIMIT_REACHED'."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code
        self.message = message or code


class ValidationError(LibraryError):
    pass


class NotFoundError(LibraryError):
    pass


class BusinessRuleError(LibraryError):
    pass
