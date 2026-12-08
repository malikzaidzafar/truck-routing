import pytest

from services.domain.units import UnknownUnitError, to_fahrenheit, to_inches, to_mph


def test_open_meteo_writes_mph_as_mp_h() -> None:
    # Recorded in tests/fixtures/openmeteo: hourly_units.wind_speed_10m == "mp/h".
    assert to_mph(40, "mp/h") == 40


def test_km_h_converts_to_mph() -> None:
    assert to_mph(100, "km/h") == pytest.approx(62.1371)


def test_snowfall_in_inches_is_unchanged() -> None:
    assert to_inches(1.2, "inch") == 1.2


def test_snowfall_in_cm_converts_to_inches() -> None:
    assert to_inches(2.54, "cm") == pytest.approx(1.0)


def test_rain_in_mm_converts_to_inches() -> None:
    assert to_inches(25.4, "mm") == pytest.approx(1.0)


@pytest.mark.parametrize(("value", "unit", "f"), [(0, "°C", 32), (-40, "°C", -40), (20, "°F", 20)])
def test_temperature_to_fahrenheit(value: float, unit: str, f: float) -> None:
    assert to_fahrenheit(value, unit) == pytest.approx(f)


@pytest.mark.parametrize(
    "convert", [to_mph, to_inches, to_fahrenheit], ids=["speed", "length", "temperature"]
)
def test_unknown_unit_is_an_error_not_a_guess(convert: object) -> None:
    with pytest.raises(UnknownUnitError):
        convert(1, "furlongs")  # type: ignore[operator]
