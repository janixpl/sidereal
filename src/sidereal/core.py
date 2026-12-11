from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Tuple
from zoneinfo import ZoneInfo

import swisseph as swe


ZODIAC_SIGNS = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

PLANETS: Dict[str, int] = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mercury": swe.MERCURY,
    "Venus": swe.VENUS,
    "Mars": swe.MARS,
    "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN,
    "Uranus": swe.URANUS,
    "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO,
    "North Node": swe.MEAN_NODE,
}

ASPECT_DEFINITIONS = (
    ("Conjunction", 0.0),
    ("Sextile", 60.0),
    ("Square", 90.0),
    ("Trine", 120.0),
    ("Opposition", 180.0),
)


@dataclass(frozen=True)
class Location:
    name: str
    latitude: float
    longitude: float
    timezone_name: str


@dataclass(frozen=True)
class BirthData:
    local_datetime: datetime
    location: Location


@dataclass(frozen=True)
class PlanetPosition:
    name: str
    longitude: float
    latitude: float
    distance: float
    speed: float
    sign: str
    degree_in_sign: float


@dataclass(frozen=True)
class Aspect:
    planet_a: str
    planet_b: str
    name: str
    angle: float
    orb: float


@dataclass(frozen=True)
class MoonPhase:
    name: str
    description: str
    elongation: float
    illumination: float


@dataclass(frozen=True)
class ChartData:
    birth_utc: datetime
    julian_day: float
    zodiac: str
    ayanamsa: str
    positions: Tuple[PlanetPosition, ...]
    houses: Tuple[float, ...]
    aspects: Tuple[Aspect, ...]
    moon_phase: MoonPhase


def local_datetime_to_utc(
    local_datetime: datetime, timezone_name: str
) -> datetime:
    """Convert a naive local birth time to UTC."""
    if local_datetime.tzinfo is not None:
        local_datetime = local_datetime.replace(tzinfo=None)

    local_tz = ZoneInfo(timezone_name)
    aware_local = local_datetime.replace(tzinfo=local_tz)
    return aware_local.astimezone(timezone.utc)


def julian_day_for_datetime(utc_datetime: datetime) -> float:
    """Return a Julian Day in the UT calendar."""
    utc_datetime = utc_datetime.astimezone(timezone.utc)
    decimal_hour = (
        utc_datetime.hour
        + utc_datetime.minute / 60.0
        + utc_datetime.second / 3600.0
        + utc_datetime.microsecond / 3_600_000_000.0
    )
    return swe.julday(
        utc_datetime.year,
        utc_datetime.month,
        utc_datetime.day,
        decimal_hour,
        swe.GREG_CAL,
    )


def _zodiac_position(longitude: float) -> Tuple[str, float]:
    normalized = longitude % 360.0
    sign_index = int(normalized // 30.0)
    return ZODIAC_SIGNS[sign_index], normalized % 30.0


def _planet_positions(julian_day: float, flags: int) -> Tuple[PlanetPosition, ...]:
    positions = []
    for name, planet_id in PLANETS.items():
        values, return_flag = swe.calc_ut(julian_day, planet_id, flags)
        if return_flag < 0:
            raise RuntimeError(f"Swiss Ephemeris could not calculate {name}")

        sign, degree = _zodiac_position(values[0])
        positions.append(
            PlanetPosition(
                name=name,
                longitude=values[0],
                latitude=values[1],
                distance=values[2],
                speed=values[3],
                sign=sign,
                degree_in_sign=degree,
            )
        )

    north_node = next(
        position for position in positions if position.name == "North Node"
    )
    south_node_sign, south_node_degree = _zodiac_position(
        north_node.longitude + 180.0
    )
    positions.append(
        PlanetPosition(
            name="South Node",
            longitude=(north_node.longitude + 180.0) % 360.0,
            latitude=-north_node.latitude,
            distance=north_node.distance,
            speed=north_node.speed,
            sign=south_node_sign,
            degree_in_sign=south_node_degree,
        )
    )
    return tuple(positions)


def _angular_distance(a: float, b: float) -> float:
    difference = abs(a - b) % 360.0
    return min(difference, 360.0 - difference)


def calculate_aspects(
    positions: Tuple[PlanetPosition, ...], orb: float = 6.0
) -> Tuple[Aspect, ...]:
    """Calculate major aspects between planet positions."""
    aspects = []
    for index, planet_a in enumerate(positions):
        for planet_b in positions[index + 1 :]:
            distance = _angular_distance(
                planet_a.longitude, planet_b.longitude
            )
            for aspect_name, aspect_angle in ASPECT_DEFINITIONS:
                aspect_orb = abs(distance - aspect_angle)
                if aspect_orb <= orb:
                    aspects.append(
                        Aspect(
                            planet_a=planet_a.name,
                            planet_b=planet_b.name,
                            name=aspect_name,
                            angle=distance,
                            orb=aspect_orb,
                        )
                    )
                    break
    return tuple(aspects)


def calculate_moon_phase(
    sun_longitude: float, moon_longitude: float
) -> MoonPhase:
    """Describe the Moon phase from the Sun-Moon elongation."""
    elongation = (moon_longitude - sun_longitude) % 360.0
    illumination = (1.0 - math.cos(math.radians(elongation))) / 2.0

    phase_definitions = (
        (22.5, "Nów", "Księżyc znajduje się pomiędzy Ziemią a Słońcem."),
        (67.5, "Sierp przybywający", "Widoczna jest wąska część Księżyca."),
        (112.5, "Pierwsza kwadra", "Widoczna jest połowa tarczy Księżyca."),
        (157.5, "Księżyc garbaty przybywający", "Widoczna jest więcej niż połowa tarczy."),
        (202.5, "Pełnia", "Ziemia znajduje się pomiędzy Słońcem a Księżycem."),
        (247.5, "Księżyc garbaty ubywający", "Widoczna część tarczy stopniowo maleje."),
        (292.5, "Ostatnia kwadra", "Widoczna jest połowa tarczy Księżyca."),
        (337.5, "Sierp ubywający", "Widoczna jest wąska część tarczy."),
    )

    for boundary, name, description in phase_definitions:
        if elongation < boundary:
            return MoonPhase(name, description, elongation, illumination)

    return MoonPhase(
        "Nów",
        "Księżyc znajduje się pomiędzy Ziemią a Słońcem.",
        elongation,
        illumination,
    )


def calculate_chart(
    birth: BirthData,
    zodiac: str = "sidereal",
    ayanamsa: str = "lahiri",
) -> ChartData:
    """Calculate a planetary chart for a birth date, time and location."""
    if zodiac not in ("sidereal", "tropical"):
        raise ValueError("zodiac must be 'sidereal' or 'tropical'")

    ayanamsa_name = ayanamsa.lower()
    if zodiac == "sidereal" and ayanamsa_name != "lahiri":
        raise ValueError("Currently only the Lahiri ayanamsa is supported")

    birth_utc = local_datetime_to_utc(
        birth.local_datetime, birth.location.timezone_name
    )
    julian_day = julian_day_for_datetime(birth_utc)

    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    if zodiac == "sidereal":
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        flags |= swe.FLG_SIDEREAL

    positions = _planet_positions(julian_day, flags)
    house_flags = swe.FLG_SIDEREAL if zodiac == "sidereal" else 0
    cusps, _ = swe.houses_ex(
        julian_day,
        birth.location.latitude,
        birth.location.longitude,
        b"P",
        house_flags,
    )
    aspects = calculate_aspects(positions)
    sun = next(position for position in positions if position.name == "Sun")
    moon = next(position for position in positions if position.name == "Moon")
    moon_phase = calculate_moon_phase(sun.longitude, moon.longitude)

    return ChartData(
        birth_utc=birth_utc,
        julian_day=julian_day,
        zodiac=zodiac,
        ayanamsa=ayanamsa_name if zodiac == "sidereal" else "none",
        positions=positions,
        houses=tuple(cusps),
        aspects=aspects,
        moon_phase=moon_phase,
    )

