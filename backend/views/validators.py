import math

from voluptuous import All, Email, Invalid, Lower, Range

# Limits of the database columns
MAX_INTEGER = 2 ** 31 - 1
MAX_PRICE = 99999999.99

LowerCaseEmail = All(Email(), Lower)


def finite_number(value):
    """Like Coerce(float), but without nan and infinity."""
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        raise Invalid('expected float')
    if not math.isfinite(number):
        raise Invalid('expected float')
    return number


def integer(value):
    try:
        return int(value)
    except (ValueError, TypeError, OverflowError):
        raise Invalid('expected int')


Price = All(finite_number, Range(min=-MAX_PRICE, max=MAX_PRICE))
Amount = All(finite_number, Range(min=-MAX_INTEGER, max=MAX_INTEGER))
Id = All(integer, Range(min=1, max=MAX_INTEGER))
