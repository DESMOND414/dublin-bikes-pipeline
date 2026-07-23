"""
Pull current Dublin Bikes station status from the JCDecaux API and append
it to a single growing CSV, committed to the repo by the GitHub Actions
workflow that runs this on a schedule (see .github/workflows/ingest.yml).

This is deliberately "git as the data store" for a small, slow-growing
append-only time series — no database server to keep alive, and the
commit history itself is visible proof the pipeline runs on schedule.
"""

import csv
import os
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://api.jcdecaux.com/vls/v3/stations"
CONTRACT = "dublin"
OUTPUT_PATH = Path("data/raw/station_status.csv")

FIELDS = [
    "fetched_at",
    "number",
    "name",
    "address",
    "lat",
    "lng",
    "bike_stands",
    "available_bike_stands",
    "available_bikes",
    "status",
    "last_update",
]


def fetch_stations() -> list[dict]:
    api_key = os.environ["JCDECAUX_API_KEY"]
    response = requests.get(
        API_URL,
        params={"contract": CONTRACT, "apiKey": api_key},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()


def to_rows(stations: list[dict], fetched_at: str) -> list[dict]:
    rows = []
    for s in stations:
        position = s.get("position", {})
        rows.append(
            {
                "fetched_at": fetched_at,
                "number": s.get("number"),
                "name": s.get("name"),
                "address": s.get("address"),
                "lat": position.get("latitude"),
                "lng": position.get("longitude"),
                "bike_stands": s.get("total_stands", {}).get("capacity"),
                "available_bike_stands": s.get("main_stands", {})
                .get("availabilities", {})
                .get("stands"),
                "available_bikes": s.get("main_stands", {})
                .get("availabilities", {})
                .get("bikes"),
                "status": s.get("status"),
                "last_update": s.get("last_update"),
            }
        )
    return rows


def append_rows(rows: list[dict]) -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    file_exists = OUTPUT_PATH.exists()
    with open(OUTPUT_PATH, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    fetched_at = datetime.now(timezone.utc).isoformat()
    stations = fetch_stations()
    rows = to_rows(stations, fetched_at)
    append_rows(rows)
    print(f"Fetched {len(rows)} stations at {fetched_at}, appended to {OUTPUT_PATH}")
