"""Record real provider responses as test fixtures.

Run from backend/:  uv run python scripts/record_fixtures.py
TomTom is recorded only when TOMTOM_API_KEY is set in the environment.
Open-Meteo's free tier is limited per IP, so run this from your own machine.
"""

import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
USER_AGENT = "truck-routing (https://github.com/malikzaidzafar/truck-routing)"

CHICAGO = (41.8781, -87.6298)
DENVER = (39.7392, -104.9903)
LARAMIE = (41.3114, -105.5911)
KANSAS_CITY = (39.0997, -94.5786)
HONOLULU = (21.3069, -157.8583)

OPEN_METEO_HOURLY = (
    "wind_speed_10m,wind_gusts_10m,wind_direction_10m,rain,showers,snowfall,temperature_2m"
)


def _tomtom(key: str, *stops: tuple[float, float]) -> tuple[str, dict[str, Any]]:
    path = ":".join(f"{lat},{lon}" for lat, lon in stops)
    return f"https://api.tomtom.com/routing/1/calculateRoute/{path}/json", {
        "key": key,
        "travelMode": "truck",
        "vehicleWeight": 27_216,  # 25,000 lb cargo + 35,000 lb tare, in kg
        "vehicleMaxSpeed": 105,
        "maxAlternatives": 5 if len(stops) == 2 else 0,
        "traffic": "true",
        # Encoded geometry is ~20x smaller than point lists.
        "routeRepresentation": "encodedPolyline",
        # Coded guidance pairs route offsets with travel times: the time profile.
        "instructionsType": "coded",
    }


def _requests() -> list[tuple[str, str, dict[str, Any], int]]:
    """(fixture path, url, query params, expected status) for every recorded call."""
    lats = ",".join(str(p[0]) for p in (CHICAGO, LARAMIE))
    lons = ",".join(str(p[1]) for p in (CHICAGO, LARAMIE))
    calls: list[tuple[str, str, dict[str, Any], int]] = [
        (
            "photon/springfield_places.json",
            "https://photon.komoot.io/api/",
            {"q": "Springfield", "limit": 8, "osm_tag": "place", "lat": 39.8, "lon": -98.6},
            200,
        ),
        (
            "nominatim/springfield.json",
            "https://nominatim.openstreetmap.org/search",
            {
                "q": "Springfield",
                "format": "jsonv2",
                "countrycodes": "us",
                "addressdetails": 1,
                "limit": 8,
            },
            200,
        ),
        (
            "nws/points_laramie.json",
            f"https://api.weather.gov/points/{LARAMIE[0]},{LARAMIE[1]}",
            {},
            200,
        ),
        (
            "nws/gridpoint_cys_84_23.json",
            "https://api.weather.gov/gridpoints/CYS/84,23",
            {},
            200,
        ),
        (
            "osrm/chicago_denver.json",
            "https://router.project-osrm.org/route/v1/driving/"
            f"{CHICAGO[1]},{CHICAGO[0]};{DENVER[1]},{DENVER[0]}",
            {"alternatives": 3, "overview": "full", "geometries": "polyline6", "steps": "true"},
            200,
        ),
        (
            "openmeteo/chicago_laramie.json",
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": lats,
                "longitude": lons,
                "hourly": OPEN_METEO_HOURLY,
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "timezone": "GMT",
                "forecast_days": 3,
            },
            200,
        ),
    ]
    if key := os.environ.get("TOMTOM_API_KEY"):
        calls += [
            ("tomtom/chicago_denver.json", *_tomtom(key, CHICAGO, DENVER), 200),
            (
                "tomtom/chicago_via_kansas_city.json",
                *_tomtom(key, CHICAGO, KANSAS_CITY, DENVER),
                200,
            ),
            ("tomtom/no_route.json", *_tomtom(key, HONOLULU, DENVER), 400),
        ]
    return calls


def _record_trip_window(client: httpx.Client) -> None:
    """Open-Meteo answering exactly what the app asks for (an hour window, US units)."""
    now = datetime.now(UTC)
    params = {
        "hourly": OPEN_METEO_HOURLY,
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "temperature_unit": "fahrenheit",
        "timezone": "GMT",
        "start_hour": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:00"),
        "end_hour": (now + timedelta(hours=21)).strftime("%Y-%m-%dT%H:00"),
    }
    points = {"latitude": "41.9,41.3", "longitude": "-87.65,-105.6"}
    response = client.post("https://api.open-meteo.com/v1/forecast", data=params | points)
    response.raise_for_status()
    path = OUT / "openmeteo/trip_window.json"
    path.write_text(json.dumps({"params": params, "response": response.json()}, indent=1) + "\n")
    print(f"ok   openmeteo/trip_window.json ({path.stat().st_size // 1024} KB)")


def main() -> int:
    failures = 0
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        _record_trip_window(client)
        for name, url, params, expected in _requests():
            response = client.get(url, params=params)
            if response.status_code != expected:
                print(f"FAIL {name}: HTTP {response.status_code} {response.text[:200]}")
                failures += 1
                continue
            path = OUT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(response.json(), indent=1) + "\n")
            print(f"ok   {name} ({path.stat().st_size // 1024} KB)")
    if "TOMTOM_API_KEY" not in os.environ:
        print("skip tomtom: TOMTOM_API_KEY is not set")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
