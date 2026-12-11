from datetime import datetime, timezone

import pytest

from sidereal.core import (
    BirthData,
    Location,
    calculate_chart,
    calculate_moon_phase,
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
    assert len(chart.positions) == 12
    position_names = {position.name for position in chart.positions}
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

