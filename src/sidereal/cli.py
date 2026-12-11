from __future__ import annotations

import argparse
import json
from datetime import datetime

from .core import BirthData, calculate_chart
from .geocoding import geocode_place


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Calculate planetary positions for a birth event"
    )
    parser.add_argument("--date", required=True, help="Birth date, YYYY-MM-DD")
    parser.add_argument("--time", required=True, help="Local time, HH:MM")
    parser.add_argument("--place", required=True, help="Birth place")
    parser.add_argument(
        "--zodiac",
        choices=("sidereal", "tropical"),
        default="sidereal",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    local_datetime = datetime.fromisoformat(f"{args.date}T{args.time}")
    location = geocode_place(args.place)
    chart = calculate_chart(
        BirthData(local_datetime=local_datetime, location=location),
        zodiac=args.zodiac,
    )

    output = {
        "birth_utc": chart.birth_utc.isoformat(),
        "location": location.name,
        "timezone": location.timezone_name,
        "zodiac": chart.zodiac,
        "positions": [
            {
                "planet": position.name,
                "longitude": position.longitude,
                "sign": position.sign,
                "degree": position.degree_in_sign,
            }
            for position in chart.positions
        ],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

