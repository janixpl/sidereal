from datetime import datetime

from sidereal.app import (
    build_chart_filename,
    build_combined_export_dataframe,
)
from sidereal.core import BirthData, Location, calculate_chart


def test_combined_export_contains_positions_and_aspects() -> None:
    location = Location(
        name="Warsaw",
        latitude=52.2297,
        longitude=21.0122,
        timezone_name="Europe/Warsaw",
    )
    local_datetime = datetime(1990, 1, 1, 12, 30)
    chart = calculate_chart(
        BirthData(local_datetime=local_datetime, location=location)
    )

    export_df = build_combined_export_dataframe(chart)

    assert export_df["record_type"].tolist().count("POSITION") == 12
    assert export_df["record_type"].tolist().count("ASPECT") == len(
        chart.aspects
    )
    assert export_df.iloc[-1]["record_type"] == "MOON_PHASE"
    assert export_df.iloc[-1]["moon_phase_name"] == chart.moon_phase.name
    assert (
        export_df.iloc[-1]["moon_phase_elongation"]
        == chart.moon_phase.elongation
    )
    assert (
        export_df.iloc[-1]["moon_phase_illumination"]
        == chart.moon_phase.illumination
    )
    assert "birth_local" not in export_df.columns
    assert "timezone" not in export_df.columns


def test_chart_filename_uses_local_datetime_and_place() -> None:
    local_datetime = datetime(1990, 1, 1, 12, 30)

    assert (
        build_chart_filename(local_datetime, "Warsaw")
        == "1990-01-01_1230_Warsaw.csv"
    )
    assert (
        build_chart_filename(local_datetime, "New York / USA")
        == "1990-01-01_1230_New_York_USA.csv"
    )
