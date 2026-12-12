from datetime import datetime, timezone

import pytest

from sidereal.core import (
    BirthData,
    Location,
    _divisional_longitude,
    ZODIAC_SIGNS,
    calculate_chart,
    calculate_moon_phase,
    nakshatra_for_longitude,
    local_datetime_to_utc,
)


def test_local_datetime_to_utc_handles_dst() -> None:
    local = datetime(2024, 7, 1, 12, 30)
    utc = local_datetime_to_utc(local, "Europe/Warsaw")
    assert utc == datetime(2024, 7, 1, 10, 30, tzinfo=timezone.utc)


def test_calculate_chart_returns_positions_and_aspects() -> None:
    location = Location(
        name="Warsaw",
        latitude=52.2297,
        longitude=21.0122,
        timezone_name="Europe/Warsaw",
    )
    chart = calculate_chart(
        BirthData(
            local_datetime=datetime(1990, 1, 1, 12, 30),
            location=location,
        )
    )

    assert chart.zodiac == "sidereal"
    assert chart.ascendant.sign == ZODIAC_SIGNS[int(chart.houses[0] // 30)]
    assert chart.ascendant.longitude == chart.houses[0]
    assert len(chart.positions) == 9
    position_names = {position.name for position in chart.positions}
    assert {"Uranus", "Neptune", "Pluto"} & position_names == set()
    assert {"North Node", "South Node"} <= position_names
    north_node = next(
        position for position in chart.positions if position.name == "North Node"
    )
    south_node = next(
        position for position in chart.positions if position.name == "South Node"
    )
    assert (
        abs(((south_node.longitude - north_node.longitude) % 360.0) - 180.0)
        < 1e-10
    )
    assert all(0 <= position.longitude < 360 for position in chart.positions)
    assert len(chart.houses) == 12
    assert chart.birth_utc.tzinfo == timezone.utc


def test_invalid_zodiac_is_rejected() -> None:
    location = Location(
        name="Warsaw",
        latitude=52.2297,
        longitude=21.0122,
        timezone_name="Europe/Warsaw",
    )
    with pytest.raises(ValueError, match="zodiac"):
        calculate_chart(
            BirthData(
                local_datetime=datetime(1990, 1, 1, 12, 30),
                location=location,
            ),
            zodiac="wrong",
        )


def test_moon_phase_is_described_from_sun_moon_elongation() -> None:
    phase = calculate_moon_phase(0.0, 180.0)

    assert phase.name == "Pełnia"
    assert phase.elongation == 180.0
    assert phase.illumination == pytest.approx(1.0)


def test_nakshatra_and_pada_are_calculated() -> None:
    nakshatra, lord, pada = nakshatra_for_longitude(257.0723)

    assert nakshatra == "20.Purwa Aszadha"
    assert lord == "Venus"
    assert pada == 2


def test_divisional_chart_longitudes() -> None:
    assert _divisional_longitude(10.0, 2) == pytest.approx(140.0)
    assert _divisional_longitude(20.0, 2) == pytest.approx(100.0)
    assert _divisional_longitude(10.0, 9) == pytest.approx(90.0)
    assert _divisional_longitude(30.0, 9) == pytest.approx(270.0)


def test_chart_contains_all_divisional_charts() -> None:
    location = Location(
        name="Warsaw",
        latitude=52.2297,
        longitude=21.0122,
        timezone_name="Europe/Warsaw",
    )
    chart = calculate_chart(
        BirthData(
            local_datetime=datetime(1990, 1, 1, 12, 30),
            location=location,
        )
    )

    assert set(chart.divisional_charts) == {
        "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9",
        "D10", "D11", "D12", "D16", "D20", "D24", "D27",
        "D30", "D40", "D45", "D60",
    }

