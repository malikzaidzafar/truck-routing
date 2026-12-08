"""Place suggestions: Photon first, Nominatim when Photon fails. US towns and cities only."""

from dataclasses import dataclass
from functools import cache
from typing import Any

from django.core.cache import cache as django_cache
from timezonefinder import TimezoneFinder

from services.infra.errors import RateLimited, UpstreamError, UpstreamTimeout, ValidationFailed
from services.infra.http import request_json
from services.places.us_states import postal_code

PHOTON_URL = "https://photon.komoot.io/api/"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
US_CENTER = (39.8, -98.6)  # biases Photon towards the US
SETTLEMENTS = {"city", "town", "village", "hamlet"}
MAX_RESULTS = 8
QUERY_LENGTH = (2, 100)
CACHE_SECONDS = 3600


@dataclass(frozen=True)
class Place:
    label: str  # "Springfield, IL"
    lat: float
    lon: float
    timezone: str


@cache
def _timezones() -> TimezoneFinder:
    return TimezoneFinder(in_memory=True)


def timezone_at(lat: float, lon: float) -> str:
    """IANA time zone at a point, offline. Points at sea fall back to UTC."""
    return _timezones().timezone_at(lat=lat, lng=lon) or "UTC"


def _place(name: str | None, state: str | None, lat: float, lon: float) -> Place | None:
    code = postal_code(state)
    if not name or not code:
        return None
    return Place(f"{name}, {code}", lat, lon, timezone_at(lat, lon))


def _from_photon(body: dict[str, Any]) -> list[Place | None]:
    places: list[Place | None] = []
    for feature in body.get("features", []):
        props = feature["properties"]
        if props.get("countrycode") == "US" and props.get("osm_value") in SETTLEMENTS:
            lon, lat = feature["geometry"]["coordinates"]
            places.append(_place(props.get("name"), props.get("state"), lat, lon))
    return places


def _from_nominatim(body: list[dict[str, Any]]) -> list[Place | None]:
    places: list[Place | None] = []
    for result in body:
        address = result.get("address", {})
        if result.get("addresstype") in SETTLEMENTS:
            iso = address.get("ISO3166-2-lvl4", "")  # "US-IL"
            name = address.get(result["addresstype"]) or result.get("name")
            places.append(
                _place(name, iso.removeprefix("US-"), float(result["lat"]), float(result["lon"]))
            )
    return places


def suggest_places(query: str) -> list[Place]:
    """Up to eight distinct "City, ST" suggestions for what the driver has typed."""
    query = " ".join(query.split())
    if not QUERY_LENGTH[0] <= len(query) <= QUERY_LENGTH[1]:
        raise ValidationFailed("Type 2 to 100 characters.", {"field": "q"})
    key = f"places:{query.lower()}"
    if (cached := django_cache.get(key)) is not None:
        return list(cached)

    try:
        params = {
            "q": query,
            "limit": 15,
            "osm_tag": "place",
            "lat": US_CENTER[0],
            "lon": US_CENTER[1],
        }
        found = _from_photon(request_json("photon", "GET", PHOTON_URL, params=params))
    except (UpstreamError, UpstreamTimeout, RateLimited):
        params = {
            "q": query,
            "format": "jsonv2",
            "countrycodes": "us",
            "addressdetails": 1,
            "limit": 15,
        }
        found = _from_nominatim(request_json("nominatim", "GET", NOMINATIM_URL, params=params))

    # Two places with the same label look identical to the driver: keep the first.
    places: list[Place] = []
    for place in found:
        if place and place.label not in {p.label for p in places}:
            places.append(place)
    places = places[:MAX_RESULTS]
    django_cache.set(key, places, CACHE_SECONDS)
    return places
