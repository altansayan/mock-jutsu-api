"""
mock-jutsu — exception hierarchy.

Every invalid input raises instead of silently falling back to a default
(e.g. an unknown card network used to produce a Visa number). All errors
subclass ValueError so existing ``except ValueError`` handlers keep working.
"""


class MockJutsuError(ValueError):
    """Base class for all mock-jutsu input errors."""


class UnknownDataTypeError(MockJutsuError):
    """The requested data type does not exist."""


class InvalidParameterError(MockJutsuError):
    """A parameter name, value or locale is not supported for this data type."""


def check_choice(param: str, value, allowed, data_type: str = '') -> None:
    """Raise InvalidParameterError unless ``value`` is in ``allowed``."""
    if value not in allowed:
        where = f" for '{data_type}'" if data_type else ''
        raise InvalidParameterError(
            f"Invalid {param} {value!r}{where}. Allowed: {', '.join(sorted(map(str, allowed)))}"
        )
