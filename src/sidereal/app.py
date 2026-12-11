from __future__ import annotations

from datetime import date, datetime, time
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sidereal.core import BirthData, calculate_chart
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
    "moon_phase_name",
    "moon_phase_description",
    "moon_phase_elongation",
    "moon_phase_illumination",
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


def build_chart_filename(local_datetime: datetime, place: str) -> str:
    """Build a chart ID filename from local birth date, time and place."""
    safe_place = re.sub(r"[^\w.-]+", "_", place.strip(), flags=re.UNICODE)
    safe_place = safe_place.strip("_")
    if not safe_place:
        safe_place = "location"

    return (
        f"{local_datetime:%Y-%m-%d_%H%M}_{safe_place}.csv"
    )


def _planet_chart(chart) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatterpolar(
            r=[1] * len(chart.positions),
            theta=[position.longitude for position in chart.positions],
            text=[
                f"{position.name}<br>{position.degree_in_sign:.2f}° "
                f"{position.sign}"
                for position in chart.positions
            ],
            mode="markers+text",
            textposition="top center",
            textfont={"color": "#f5f7fa", "size": 12},
            marker={"size": 10, "color": "#ffb547"},
            hoverinfo="text",
        )
    )
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        font={"color": "#f5f7fa"},
        polar={
            "angularaxis": {
                "direction": "clockwise",
                "thetaunit": "degrees",
                "tickvals": [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330],
                "tickfont": {"color": "#f5f7fa", "size": 11},
                "gridcolor": "#4a5568",
                "linecolor": "#4a5568",
            },
            "radialaxis": {
                "visible": False,
                "range": [0, 1.2],
                "gridcolor": "#4a5568",
            },
        },
        showlegend=False,
        margin={"l": 30, "r": 30, "t": 30, "b": 30},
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
        zodiac = st.selectbox("Zodiak", ("sidereal", "tropical"))
        calculate = st.button("Oblicz", type="primary")

    if not calculate:
        st.info("Wpisz dane urodzenia i kliknij „Oblicz”.")
        return

    try:
        location = geocode_place(place)
        local_datetime = datetime.combine(birth_date, birth_time)
        chart = calculate_chart(
            BirthData(local_datetime=local_datetime, location=location),
            zodiac=zodiac,
        )
    except (ValueError, RuntimeError) as error:
        st.error(str(error))
        return

    st.success(
        f"{location.name} · {location.timezone_name} · "
        f"UTC: {chart.birth_utc.isoformat()}"
    )
    st.info(
        f"**Faza Księżyca: {chart.moon_phase.name}** — "
        f"{chart.moon_phase.description} "
        f"Oświetlenie: {chart.moon_phase.illumination:.1%}."
    )

    position_rows = [
        {
            "Planeta": position.name,
            "Długość": position.longitude,
            "Znaki": position.sign,
            "Stopień": position.degree_in_sign,
            "Szerokość": position.latitude,
            "Prędkość": position.speed,
        }
        for position in chart.positions
    ]
    positions_df = pd.DataFrame(position_rows)

    left, right = st.columns([1, 1])
    with left:
        st.subheader("Mapa położeń")
        st.plotly_chart(_planet_chart(chart), use_container_width=True)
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
                "Kąt": aspect.angle,
                "Orb": aspect.orb,
            }
            for aspect in chart.aspects
        ]
    )
    st.dataframe(aspects_df, use_container_width=True, hide_index=True)

    combined_df = build_combined_export_dataframe(chart)
    st.download_button(
        "Pobierz dane CSV",
        combined_df.to_csv(index=False).encode("utf-8"),
        file_name=build_chart_filename(local_datetime, place),
        mime="text/csv",
    )


if __name__ == "__main__":
    main()

