"""Unit conversion driven by the unit label the provider sends, never assumed.

Labels are Open-Meteo's ``hourly_units`` strings (it writes "mp/h", not "mph").
"""

_TO_MPH = {"mp/h": 1.0, "mph": 1.0, "km/h": 0.621371, "m/s": 2.236936, "kn": 1.150779}
_TO_INCHES = {"inch": 1.0, "in": 1.0, "mm": 1 / 25.4, "cm": 1 / 2.54}


class UnknownUnitError(ValueError):
    """The provider sent a unit label this app doesn't know how to convert."""


def _factor(table: dict[str, float], unit: str) -> float:
    try:
        return table[unit]
    except KeyError:
        raise UnknownUnitError(unit) from None


def to_mph(value: float, unit: str) -> float:
    return value * _factor(_TO_MPH, unit)


def to_inches(value: float, unit: str) -> float:
    return value * _factor(_TO_INCHES, unit)


def to_fahrenheit(value: float, unit: str) -> float:
    if unit == "°F":
        return value
    if unit == "°C":
        return value * 9 / 5 + 32
    raise UnknownUnitError(unit)
