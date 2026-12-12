from datetime import datetime

from sidereal.app import (
    HOUSE_LABEL_POSITIONS,
    _jyotish_house_number,
    _jyotish_sign_name,
    _jyotish_sign_number,
    _jyotish_chart,
    build_chart_filename,
    build_astrology_export_csv,
    build_combined_export_dataframe,
    format_dms,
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

    assert export_df["record_type"].tolist().count("POSITION") == 9
    assert export_df["record_type"].tolist().count("ASCENDANT") == 1
    assert export_df["record_type"].tolist().count(
        "DIVISIONAL_HOUSE"
    ) == 12 * 20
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
    d1_house_rows = export_df[
        (export_df["record_type"] == "DIVISIONAL_HOUSE")
        & (export_df["chart_id"] == "D1")
    ]
    assert len(d1_house_rows) == 12
    assert d1_house_rows["house"].tolist() == list(range(1, 13))
    ascendant_row = export_df[
        export_df["record_type"] == "ASCENDANT"
    ].iloc[0]
    assert ascendant_row["ascendant_longitude"] == chart.ascendant.longitude
    assert ascendant_row["ascendant_sign"] == chart.ascendant.sign
    assert (
        ascendant_row["ascendant_degree"]
        == chart.ascendant.degree_in_sign
    )


def test_chart_filename_uses_local_datetime_and_place() -> None:
    local_datetime = datetime(1990, 1, 1, 12, 30)

    assert (
        build_chart_filename(local_datetime, "Warsaw")
        == "1990-01-01_1230_Warsaw.csv"
    )


def test_astrology_export_csv_matches_vedic_table_structure() -> None:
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

    csv_text = build_astrology_export_csv(
        chart, location, local_datetime
    )

    assert "Data urodzenia;Jan 01, 1990" in csv_text
    assert "Miejscowość;Warsaw" in csv_text
    assert "wykres;obiekt;pozycja;nakszatra;" in csv_text
    assert "D1;Ascendent;" in csv_text
    assert "D9;Rahu;" in csv_text
    assert "planety_w_domu" in csv_text
    assert "retrogradacja" not in csv_text.lower()
    assert (
        build_chart_filename(local_datetime, "New York / USA")
        == "1990-01-01_1230_New_York_USA.csv"
    )


def test_format_dms_converts_decimal_degrees() -> None:
    assert format_dms(17.0723) == "17° 04' 20\""
    assert format_dms(0.0) == "0° 00' 00\""
    assert format_dms(-1.5) == "-1° 30' 00\""


def test_jyotish_chart_contains_twelve_house_labels() -> None:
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

    figure = _jyotish_chart(chart)

    assert figure.layout.polar.to_plotly_json() == {}
    assert len(figure.data[1].text) == 12
    assert figure.data[1].text[0].startswith("H1 · Aries")
    assert figure.data[1].text[6].startswith("H7 · Libra")


def test_jyotish_house_and_sign_numbers_follow_whole_sign_sequence() -> None:
    ascendant = 210.0

    assert _jyotish_sign_number(1, ascendant) == 8
    assert _jyotish_sign_number(7, ascendant) == 2
    assert _jyotish_house_number(300.0, ascendant) == 4
    assert _jyotish_sign_name(1, ascendant) == "Scorpio"
    assert _jyotish_sign_name(7, ascendant) == "Taurus"


def test_jyotish_house_positions_match_reference_centers() -> None:
    assert HOUSE_LABEL_POSITIONS[1] == (448 / 112.5, 8 - 200 / 112.5)
    assert HOUSE_LABEL_POSITIONS[7] == (448 / 112.5, 8 - 690 / 112.5)
    assert HOUSE_LABEL_POSITIONS[12] == (672 / 112.5, 8 - 93 / 112.5)


def test_divisional_chart_keys_are_unique() -> None:
    chart_ids = (
        "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9",
        "D10", "D11", "D12", "D16", "D20", "D24", "D27", "D30",
        "D40", "D45", "D60",
    )
    keys = [f"divisional-chart-{chart_id}" for chart_id in chart_ids]

    assert len(keys) == len(set(keys))
