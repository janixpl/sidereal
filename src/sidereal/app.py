from __future__ import annotations

import csv
from io import StringIO
from datetime import date, datetime, time
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sidereal.core import (
    ZODIAC_SIGNS,
    BirthData,
    _divisional_longitude,
    calculate_chart,
    nakshatra_for_longitude,
    sign_lord_for_longitude,
)
from sidereal.geocoding import geocode_place


EXPORT_COLUMNS = (
    "record_type",
    "planet",
    "planet_longitude",
    "planet_sign",
    "planet_degree",
    "planet_latitude",
    "planet_speed",
    "planet_distance",
    "planet_a",
    "planet_b",
    "aspect_name",
    "aspect_angle",
    "aspect_orb",
    "ascendant_longitude",
    "ascendant_sign",
    "ascendant_degree",
    "chart_id",
    "chart_name",
    "house",
    "house_sign",
    "planets",
    "moon_phase_name",
    "moon_phase_description",
    "moon_phase_elongation",
    "moon_phase_illumination",
)

ASTROLOGY_EXPORT_COLUMNS = (
    "wykres",
    "obiekt",
    "pozycja",
    "nakszatra",
    "wladca_nakszatry",
    "pada",
    "znak_pady",
    "wladca_pady",
    "znak",
    "znak_czysty",
    "wladca_znaku",
    "dom",
    "nakszatra_domu",
    "pada_domu",
    "wladca_pady_domu",
    "znak_pady_domu",
    "relacja",
    "dodatkowe_informacje",
    "domy_rzadzone",
    "status_funkcjonalny",
    "koniunkcje",
    "aspektowany_przez",
    "parivartana",
    "planety_w_domu",
)


def build_combined_export_dataframe(chart) -> pd.DataFrame:
    """Create one AI-friendly CSV table for positions and aspects."""
    rows = []
    for position in chart.positions:
        rows.append(
            {
                "record_type": "POSITION",
                "planet": position.name,
                "planet_longitude": position.longitude,
                "planet_sign": position.sign,
                "planet_degree": position.degree_in_sign,
                "planet_latitude": position.latitude,
                "planet_speed": position.speed,
                "planet_distance": position.distance,
            }
        )

    rows.append(
        {
            "record_type": "ASCENDANT",
            "ascendant_longitude": chart.ascendant.longitude,
            "ascendant_sign": chart.ascendant.sign,
            "ascendant_degree": chart.ascendant.degree_in_sign,
        }
    )

    for aspect in chart.aspects:
        rows.append(
            {
                "record_type": "ASPECT",
                "planet_a": aspect.planet_a,
                "planet_b": aspect.planet_b,
                "aspect_name": aspect.name,
                "aspect_angle": aspect.angle,
                "aspect_orb": aspect.orb,
            }
        )

    divisional_items = [
        ("D1", "Rashi", chart.positions, chart.ascendant.longitude),
        *[
            (
                chart_id,
                divisional_chart.name,
                divisional_chart.positions,
                divisional_chart.ascendant.longitude,
            )
            for chart_id, divisional_chart in chart.divisional_charts.items()
        ],
    ]
    for chart_id, chart_name, positions, ascendant in divisional_items:
        planets_by_house = {house: [] for house in range(1, 13)}
        for position in positions:
            house = _jyotish_house_number(position.longitude, ascendant)
            planets_by_house[house].append(position)

        for house in range(1, 13):
            planet_text = "; ".join(
                f"{position.name} {format_dms(position.degree_in_sign)}"
                for position in planets_by_house[house]
            )
            rows.append(
                {
                    "record_type": "DIVISIONAL_HOUSE",
                    "chart_id": chart_id,
                    "chart_name": chart_name,
                    "house": house,
                    "house_sign": _jyotish_sign_name(house, ascendant),
                    "planets": planet_text,
                }
            )

    rows.append(
        {
            "record_type": "MOON_PHASE",
            "moon_phase_name": chart.moon_phase.name,
            "moon_phase_description": chart.moon_phase.description,
            "moon_phase_elongation": chart.moon_phase.elongation,
            "moon_phase_illumination": chart.moon_phase.illumination,
        }
    )

    return pd.DataFrame(rows, columns=EXPORT_COLUMNS)


def _object_name(name: str) -> str:
    return {"North Node": "Rahu", "South Node": "Ketu"}.get(name, name)


def _pada_sign(longitude: float) -> str:
    d9_longitude = _divisional_longitude(longitude, 9)
    return ZODIAC_SIGNS[int(d9_longitude // 30.0)]


def _house_planet_names(
    positions,
    ascendant: float,
    house: int,
) -> str:
    names = [
        _object_name(position.name)
        for position in positions
        if _jyotish_house_number(position.longitude, ascendant) == house
    ]
    return ", ".join(names)


def _astrology_export_row(
    chart_id: str,
    object_name: str,
    longitude: float,
    sign: str,
    positions,
    ascendant: float,
) -> dict:
    nakshatra, nakshatra_lord, pada = nakshatra_for_longitude(longitude)
    pada_sign = _pada_sign(longitude)
    house = _jyotish_house_number(longitude, ascendant)
    house_cusp = (ascendant + (house - 1) * 30.0) % 360.0
    house_nakshatra, _, house_pada = nakshatra_for_longitude(house_cusp)
    house_pada_sign = _pada_sign(house_cusp)

    return {
        "wykres": chart_id,
        "obiekt": object_name,
        "pozycja": format_dms(longitude),
        "nakszatra": nakshatra,
        "wladca_nakszatry": nakshatra_lord,
        "pada": pada,
        "znak_pady": pada_sign,
        "wladca_pady": sign_lord_for_longitude(
            ZODIAC_SIGNS.index(pada_sign) * 30.0
        ),
        "znak": sign,
        "znak_czysty": sign,
        "wladca_znaku": sign_lord_for_longitude(longitude),
        "dom": house,
        "nakszatra_domu": house_nakshatra,
        "pada_domu": house_pada,
        "wladca_pady_domu": sign_lord_for_longitude(
            ZODIAC_SIGNS.index(house_pada_sign) * 30.0
        ),
        "znak_pady_domu": house_pada_sign,
        "relacja": "",
        "dodatkowe_informacje": "",
        "domy_rzadzone": "",
        "status_funkcjonalny": "",
        "koniunkcje": "",
        "aspektowany_przez": "",
        "parivartana": "",
        "planety_w_domu": _house_planet_names(
            positions, ascendant, house
        ),
    }


def build_astrology_export_csv(
    chart,
    location,
    local_datetime: datetime,
) -> str:
    """Create a semicolon-separated CSV modeled on the Vedic chart export."""
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\n")
    writer.writerow(["Imię", ""])
    writer.writerow(["Data urodzenia", local_datetime.strftime("%b %d, %Y")])
    writer.writerow(["Godzina urodzenia", local_datetime.strftime("%H:%M:%S")])
    writer.writerow(["Miejscowość", location.name])
    writer.writerow([])
    writer.writerow(ASTROLOGY_EXPORT_COLUMNS)

    chart_items = [
        ("D1", "Rashi", chart.positions, chart.ascendant),
        *[
            (
                chart_id,
                divisional_chart.name,
                divisional_chart.positions,
                divisional_chart.ascendant,
            )
            for chart_id, divisional_chart in chart.divisional_charts.items()
        ],
    ]
    for chart_id, _, positions, ascendant in chart_items:
        object_positions = [
            ("Ascendent", ascendant.longitude, ascendant.sign),
            *[
                (position.name, position.longitude, position.sign)
                for position in positions
            ],
        ]
        for object_name, longitude, sign in object_positions:
            writer.writerow(
                [
                    _astrology_export_row(
                        chart_id,
                        _object_name(object_name),
                        longitude,
                        sign,
                        positions,
                        ascendant.longitude,
                    )[column]
                    for column in ASTROLOGY_EXPORT_COLUMNS
                ]
            )

    return output.getvalue()


def build_chart_filename(local_datetime: datetime, place: str) -> str:
    """Build a chart ID filename from local birth date, time and place."""
    safe_place = re.sub(r"[^\w.-]+", "_", place.strip(), flags=re.UNICODE)
    safe_place = safe_place.strip("_")
    if not safe_place:
        safe_place = "location"

    return (
        f"{local_datetime:%Y-%m-%d_%H%M}_{safe_place}.csv"
    )


def format_dms(decimal_degrees: float) -> str:
    """Format decimal degrees as degrees, minutes and seconds."""
    sign = "-" if decimal_degrees < 0 else ""
    total_seconds = round(abs(decimal_degrees) * 3600.0)
    degrees, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{sign}{degrees}° {minutes:02d}' {seconds:02d}\""


HOUSE_LABEL_POSITIONS = {
    1: (448 / 112.5, 8 - 200 / 112.5),
    2: (224 / 112.5, 8 - 93 / 112.5),
    3: (75 / 112.5, 8 - 242 / 112.5),
    4: (224 / 112.5, 8 - 466 / 112.5),
    5: (75 / 112.5, 8 - 690 / 112.5),
    6: (224 / 112.5, 8 - 839 / 112.5),
    7: (448 / 112.5, 8 - 690 / 112.5),
    8: (672 / 112.5, 8 - 839 / 112.5),
    9: (821 / 112.5, 8 - 690 / 112.5),
    10: (672 / 112.5, 8 - 466 / 112.5),
    11: (821 / 112.5, 8 - 242 / 112.5),
    12: (672 / 112.5, 8 - 93 / 112.5),
}


def _jyotish_house_number(longitude: float, ascendant: float) -> int:
    """Return a whole-sign Jyotish house number."""
    planet_sign = int(longitude % 360.0 // 30.0)
    ascendant_sign = int(ascendant % 360.0 // 30.0)
    return (planet_sign - ascendant_sign) % 12 + 1


def _jyotish_sign_number(house: int, ascendant: float) -> int:
    """Return the sign number occupying a whole-sign Jyotish house."""
    ascendant_sign = int(ascendant % 360.0 // 30.0)
    return (ascendant_sign + house - 1) % 12 + 1


def _jyotish_sign_name(house: int, ascendant: float) -> str:
    """Return the zodiac sign name occupying a Jyotish house."""
    return ZODIAC_SIGNS[_jyotish_sign_number(house, ascendant) - 1]


def _jyotish_chart(
    chart,
    positions=None,
    ascendant=None,
) -> go.Figure:
    """Create a North Indian diamond chart with planets in houses."""
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=[
                0, 8, 8, 0, 0, None,
                4, 8, 4, 0, 4, None,
                0, 8, None,
                0, 8,
            ],
            y=[
                0, 0, 8, 8, 0, None,
                0, 4, 8, 4, 0, None,
                0, 8, None,
                8, 0,
            ],
            mode="lines",
            line={"color": "#f5f7fa", "width": 2},
            hoverinfo="none",
        )
    )

    planets_by_house = {house: [] for house in range(1, 13)}
    chart_positions = chart.positions if positions is None else positions
    ascendant_longitude = (
        chart.ascendant.longitude if ascendant is None else ascendant
    )
    for position in chart_positions:
        house = _jyotish_house_number(
            position.longitude, ascendant_longitude
        )
        planets_by_house[house].append(position)

    house_text = []
    house_x = []
    house_y = []
    for house in range(1, 13):
        sign_name = _jyotish_sign_name(house, ascendant_longitude)
        planet_text = "<br>".join(
            f"{position.name} {format_dms(position.degree_in_sign)}"
            for position in planets_by_house[house]
        )
        house_text.append(
            f"H{house} · {sign_name}"
            + (f"<br>{planet_text}" if planet_text else "")
        )
        house_x.append(HOUSE_LABEL_POSITIONS[house][0])
        house_y.append(HOUSE_LABEL_POSITIONS[house][1])

    figure.add_trace(
        go.Scatter(
            x=house_x,
            y=house_y,
            text=house_text,
            mode="text",
            textfont={"color": "#f5f7fa", "size": 11},
            hoverinfo="none",
        )
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        font={"color": "#f5f7fa"},
        xaxis={
            "visible": False,
            "range": [-0.5, 8.5],
            "scaleanchor": "y",
            "scaleratio": 1,
        },
        yaxis={"visible": False, "range": [-0.5, 8.5]},
        showlegend=False,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
        height=650,
    )
    return figure


def main() -> None:
    st.set_page_config(page_title="Sidereal", layout="wide")
    st.title("Położenie planet w momencie urodzenia")
    st.caption(
        "Obliczenia astronomiczne są wykonywane przez Swiss Ephemeris. "
        "Domyślnie używany jest zodiak siderealny Lahiri."
    )

    with st.sidebar:
        st.header("Dane urodzenia")
        birth_date = st.date_input("Data", value=date(1990, 1, 1))
        birth_time = st.time_input("Godzina", value=time(12, 0))
        place = st.text_input("Miejscowość", value="Warszawa")
        calculate = st.button("Oblicz", type="primary")

    if not calculate:
        st.info("Wpisz dane urodzenia i kliknij „Oblicz”.")
        return

    try:
        location = geocode_place(place)
        local_datetime = datetime.combine(birth_date, birth_time)
        chart = calculate_chart(
            BirthData(local_datetime=local_datetime, location=location),
            zodiac="sidereal",
        )
    except (ValueError, RuntimeError) as error:
        st.error(str(error))
        return

    st.success(
        f"{location.name} · {location.timezone_name} · "
        f"UTC: {chart.birth_utc.isoformat()}"
    )
    st.info(
        f"**Ascendent: {format_dms(chart.ascendant.longitude)} "
        f"{chart.ascendant.sign}**"
    )
    st.info(
        f"**Faza Księżyca: {chart.moon_phase.name}** — "
        f"{chart.moon_phase.description} "
        f"Oświetlenie: {chart.moon_phase.illumination:.1%}."
    )

    position_rows = [
        {
            "Planeta": position.name,
            "Długość": format_dms(position.longitude),
            "Znaki": position.sign,
            "Stopień": format_dms(position.degree_in_sign),
            "Szerokość": format_dms(position.latitude),
            "Prędkość": position.speed,
        }
        for position in chart.positions
    ]
    positions_df = pd.DataFrame(position_rows)

    left, right = st.columns([1, 1])
    with left:
        st.subheader("Mapa diamentowa (Jyotish)")
        st.plotly_chart(_jyotish_chart(chart), use_container_width=True)
    with right:
        st.subheader("Pozycje planet")
        st.dataframe(positions_df, use_container_width=True, hide_index=True)

    st.subheader("Aspekty")
    aspects_df = pd.DataFrame(
        [
            {
                "Planeta A": aspect.planet_a,
                "Planeta B": aspect.planet_b,
                "Aspekt": aspect.name,
                "Kąt": format_dms(aspect.angle),
                "Orb": format_dms(aspect.orb),
            }
            for aspect in chart.aspects
        ]
    )
    st.dataframe(aspects_df, use_container_width=True, hide_index=True)

    st.subheader("Wykresy D")
    divisional_items = [
        ("D1", "Rashi", chart.positions, chart.ascendant.longitude),
        *[
            (
                chart_id,
                divisional_chart.name,
                divisional_chart.positions,
                divisional_chart.ascendant.longitude,
            )
            for chart_id, divisional_chart in chart.divisional_charts.items()
        ],
    ]
    for row_start in range(0, len(divisional_items), 2):
        columns = st.columns(2)
        for column, (chart_id, chart_name, positions, ascendant) in zip(
            columns, divisional_items[row_start : row_start + 2]
        ):
            with column:
                st.markdown(f"**{chart_id} - {chart_name}**")
                st.plotly_chart(
                    _jyotish_chart(chart, positions, ascendant),
                    use_container_width=True,
                    key=f"divisional-chart-{chart_id}",
                )

    astrology_csv = build_astrology_export_csv(
        chart, location, local_datetime
    )
    st.download_button(
        "Pobierz dane CSV",
        astrology_csv.encode("utf-8-sig"),
        file_name=build_chart_filename(local_datetime, place),
        mime="text/csv",
    )


if __name__ == "__main__":
    main()

