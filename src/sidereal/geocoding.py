from __future__ import annotations

from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

from .core import Location


def geocode_place(place: str) -> Location:
    """Resolve a place name to coordinates and an IANA timezone."""
    geolocator = Nominatim(user_agent="sidereal-project")
    result = geolocator.geocode(place, exactly_one=True, addressdetails=True)
    if result is None:
        raise ValueError(f"Place was not found: {place}")

    timezone_name = TimezoneFinder().timezone_at(
        lng=result.longitude, lat=result.latitude
    )
    if timezone_name is None:
        raise ValueError(f"No timezone found for: {place}")

    display_name = result.raw.get("display_name", place)
    return Location(
        name=display_name,
        latitude=float(result.latitude),
        longitude=float(result.longitude),
        timezone_name=timezone_name,
    )

