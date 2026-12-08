"""Decode the encoded polyline format used by TomTom (precision 5) and OSRM (precision 6)."""

from services.domain.types import LatLon


def decode(encoded: str, precision: int) -> list[LatLon]:
    """Points as (lat, lon); each value is a zigzag varint delta in 5-bit chunks."""
    factor = 10**precision
    points: list[LatLon] = []
    index = lat = lon = 0
    while index < len(encoded):
        deltas = []
        for _ in range(2):
            shift = result = 0
            while True:
                chunk = ord(encoded[index]) - 63
                index += 1
                result |= (chunk & 0x1F) << shift
                shift += 5
                if chunk < 0x20:
                    break
            deltas.append(~(result >> 1) if result & 1 else result >> 1)
        lat += deltas[0]
        lon += deltas[1]
        points.append((lat / factor, lon / factor))
    return points
