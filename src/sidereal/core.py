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

SIGN_LORDS = (
    "Mars",
    "Venus",
    "Mercury",
    "Moon",
    "Sun",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Saturn",
    "Jupiter",
)

NAKSHATRA_NAMES = (
    "Aszwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigaszira",
    "Ardra",
    "Punarwasu",
    "Puszja",
    "Aszlesza",
    "Magha",
    "Purwa Falguni",
    "Uttara Falguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Wiszakha",
    "Anuradha",
    "Dżesztha",
    "Mula",
    "Purwa Aszadha",
    "Uttara Aszadha",
    "Śrawana",
    "Dhanishta",
    "Szatabhisza",
    "Purwa Bhadrapada",
    "Uttara Bhadrapada",
    "Rewati",
)

NAKSHATRA_LORDS = (
    "Ketu",
    "Venus",
    "Sun",
    "Moon",
    "Mars",
    "Rahu",
    "Jupiter",
    "Saturn",
    "Mercury",
)

PLANETS: Dict[str, int] = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mercury": swe.MERCURY,
    "Venus": swe.VENUS,
    "Mars": swe.MARS,
    "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN,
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
class Ascendant:
    longitude: float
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
class DivisionalChart:
    name: str
    positions: Tuple[PlanetPosition, ...]
    ascendant: Ascendant


@dataclass(frozen=True)
class ChartData:
    birth_utc: datetime
    julian_day: float
    zodiac: str
    ayanamsa: str
    positions: Tuple[PlanetPosition, ...]
    houses: Tuple[float, ...]
    ascendant: Ascendant
    divisional_charts: Dict[str, DivisionalChart]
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


def nakshatra_for_longitude(longitude: float) -> Tuple[str, str, int]:
    """Return nakshatra name, ruler and 1-based pada."""
    normalized = longitude % 360.0
    nakshatra_span = 360.0 / 27.0
    nakshatra_index = int(normalized // nakshatra_span)
    position_in_nakshatra = normalized - nakshatra_index * nakshatra_span
    pada = int(position_in_nakshatra // (nakshatra_span / 4.0)) + 1
    return (
        f"{nakshatra_index + 1}.{NAKSHATRA_NAMES[nakshatra_index]}",
        NAKSHATRA_LORDS[nakshatra_index % 9],
        pada,
    )


def sign_lord_for_longitude(longitude: float) -> str:
    """Return the traditional ruler of a zodiac sign."""
    sign_index = int(longitude % 360.0 // 30.0)
    return SIGN_LORDS[sign_index]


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


DIVISIONAL_CHARTS = {
    "D2": "Hora",
    "D3": "Drekkana",
    "D4": "Chaturthamsha",
    "D5": "Panchamsha",
    "D6": "Shashthamsha",
    "D7": "Saptamsa",
    "D8": "Ashtamsha",
    "D9": "Navamsa",
    "D10": "Dasamsa",
    "D11": "Ekadamsha",
    "D12": "Dwadasamsa",
    "D16": "Shodashamsha",
    "D20": "Vimshamsha",
    "D24": "Chaturvimshamsha",
    "D27": "Saptavimshamsha",
    "D30": "Trimshamsha",
    "D40": "Khavedamsha",
    "D45": "Akshavedamsha",
    "D60": "Shashtiamsha",
}


def _sign_modality(sign_index: int) -> str:
    if sign_index % 3 == 0:
        return "Movable"
    if sign_index % 3 == 1:
        return "Fixed"
    return "Dual"


def _sign_element(sign_index: int) -> str:
    return ("Fire", "Earth", "Air", "Water")[sign_index % 4]


def _varga_sign_number(
    sign_index: int, degree: float, divisions: int
) -> int:
    """Return a 1-based sign number for a Parashara Varga."""
    sign_number = sign_index + 1
    part_size = 30.0 / divisions
    part_index = int(degree // part_size)

    if divisions == 2:
        if sign_number % 2 == 1:
            return 5 if degree < 15.0 else 4
        return 4 if degree < 15.0 else 5

    if divisions == 3:
        return (sign_index + (0, 4, 8)[part_index]) % 12 + 1

    if divisions == 4:
        return (sign_index + (0, 3, 6, 9)[part_index]) % 12 + 1

    if divisions == 5:
        starts = (
            (1, 11, 9, 3, 7)
            if sign_number % 2 == 1
            else (2, 6, 12, 4, 8)
        )
        return starts[part_index]

    if divisions == 6:
        return (sign_index + part_index) % 12 + 1

    if divisions == 7:
        offset = 0 if sign_number % 2 == 1 else 6
        return (sign_index + offset + part_index) % 12 + 1

    if divisions == 8:
        modality = _sign_modality(sign_index)
        start = {"Movable": 1, "Fixed": 9, "Dual": 5}[modality]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 9:
        element = _sign_element(sign_index)
        start = {"Fire": 1, "Earth": 10, "Air": 7, "Water": 4}[element]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 10:
        offset = 0 if sign_number % 2 == 1 else 8
        return (sign_index + offset + part_index) % 12 + 1

    if divisions == 11:
        return (sign_index + part_index) % 12 + 1

    if divisions == 12:
        return (sign_index + part_index) % 12 + 1

    if divisions == 16:
        modality = _sign_modality(sign_index)
        start = {"Movable": 1, "Fixed": 5, "Dual": 9}[modality]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 20:
        modality = _sign_modality(sign_index)
        start = {"Movable": 1, "Fixed": 9, "Dual": 5}[modality]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 24:
        start = 5 if sign_number % 2 == 1 else 4
        return (start - 1 + part_index) % 12 + 1

    if divisions == 27:
        element = _sign_element(sign_index)
        start = {"Fire": 1, "Earth": 4, "Air": 7, "Water": 10}[element]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 30:
        if sign_number % 2 == 1:
            if degree < 5:
                return 1
            if degree < 10:
                return 11
            if degree < 18:
                return 9
            if degree < 25:
                return 3
            return 7
        if degree < 5:
            return 2
        if degree < 12:
            return 6
        if degree < 20:
            return 12
        if degree < 25:
            return 10
        return 8

    if divisions == 40:
        start = 1 if sign_number % 2 == 1 else 7
        return (start - 1 + part_index) % 12 + 1

    if divisions == 45:
        modality = _sign_modality(sign_index)
        start = {"Movable": 1, "Fixed": 5, "Dual": 9}[modality]
        return (start - 1 + part_index) % 12 + 1

    if divisions == 60:
        offset = 0 if sign_number % 2 == 1 else 6
        return (sign_index + offset + part_index) % 12 + 1

    raise ValueError(f"Unsupported divisional chart: D{divisions}")


def _divisional_longitude(longitude: float, divisions: int) -> float:
    """Return a longitude transformed to one of the Varga charts."""
    sign_index = int(longitude // 30.0)
    degree = longitude % 30.0

    result_sign = _varga_sign_number(sign_index, degree, divisions) - 1
    if divisions == 30:
        return result_sign * 30.0 + degree

    part_size = 30.0 / divisions
    part_index = int(degree // part_size)
    remainder = degree - part_index * part_size
    return result_sign * 30.0 + remainder * divisions


def calculate_divisional_chart(
    name: str,
    divisions: int,
    positions: Tuple[PlanetPosition, ...],
    ascendant: Ascendant,
) -> DivisionalChart:
    """Calculate one divisional chart from exact sidereal positions."""
    divisional_positions = []
    for position in positions:
        longitude = _divisional_longitude(position.longitude, divisions)
        sign, degree = _zodiac_position(longitude)
        divisional_positions.append(
            PlanetPosition(
                name=position.name,
                longitude=longitude,
                latitude=position.latitude,
                distance=position.distance,
                speed=position.speed,
                sign=sign,
                degree_in_sign=degree,
            )
        )

    ascendant_longitude = _divisional_longitude(
        ascendant.longitude, divisions
    )
    ascendant_sign, ascendant_degree = _zodiac_position(
        ascendant_longitude
    )
    return DivisionalChart(
        name=name,
        positions=tuple(divisional_positions),
        ascendant=Ascendant(
            longitude=ascendant_longitude,
            sign=ascendant_sign,
            degree_in_sign=ascendant_degree,
        ),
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
    ascendant_sign, ascendant_degree = _zodiac_position(cusps[0])
    ascendant = Ascendant(
        longitude=cusps[0],
        sign=ascendant_sign,
        degree_in_sign=ascendant_degree,
    )
    aspects = calculate_aspects(positions)
    sun = next(position for position in positions if position.name == "Sun")
    moon = next(position for position in positions if position.name == "Moon")
    moon_phase = calculate_moon_phase(sun.longitude, moon.longitude)
    divisional_charts = {
        chart_id: calculate_divisional_chart(
            chart_name,
            int(chart_id[1:]),
            positions,
            ascendant,
        )
        for chart_id, chart_name in DIVISIONAL_CHARTS.items()
    }

    return ChartData(
        birth_utc=birth_utc,
        julian_day=julian_day,
        zodiac=zodiac,
        ayanamsa=ayanamsa_name if zodiac == "sidereal" else "none",
        positions=positions,
        houses=tuple(cusps),
        ascendant=ascendant,
        divisional_charts=divisional_charts,
        aspects=aspects,
        moon_phase=moon_phase,
    )

