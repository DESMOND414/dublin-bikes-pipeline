# Dublin Bikes Real-Time Pipeline

An automated pipeline that ingests live Dublin Bikes station availability every 10
minutes, stores it as an append-only dataset committed straight to this repo, and
transforms it with dbt into hourly availability and utilization tables.

**Status: live — ingestion, dbt models, and dashboard all validated against real data.
Running on a schedule since 2026-07-23; check the commit history for how long it's
been collecting.**

## Architecture

```
GitHub Actions (cron, every 10 min)
  -> ingestion/fetch_station_status.py  (JCDecaux API)
  -> data/raw/station_status.csv        (committed — "git as the data store")
  -> dbt-duckdb models                  (staging + hourly/utilization marts)
  -> Plotly dashboard
```

**Why commit data instead of writing to a database?** GitHub Actions runs in the
cloud and can't reach a local database, and standing up a hosted Postgres just for
this was unnecessary — DuckDB reads the committed CSV directly, so there's no
server to keep alive, and the commit history itself is visible, public proof the
pipeline runs on schedule.

## Dashboard

![Station map](dashboard/station_map.png)
![Hourly availability](dashboard/hourly_availability.png)

Interactive version: [`dashboard/dublin_bikes_dashboard.html`](dashboard/dublin_bikes_dashboard.html)
— open in any browser.

The station map is a live snapshot (red = few bikes available, green = many). The
hourly-pattern chart is intentionally sparse right now — it's built from however many
days of data have accumulated since the pipeline started, and gets more meaningful
the longer the GitHub Actions cron job runs. No code changes needed for it to improve.

## Data source

[JCDecaux Open Data API](https://developer.jcdecaux.com/) — Dublin Bikes real-time
station status (contract name `dublin`). Free, requires a personal API key
(instant signup, no cost).

## Repo structure

| Path | Contents |
|---|---|
| `ingestion/fetch_station_status.py` | Pulls current station status, appends to the committed CSV |
| `.github/workflows/ingest.yml` | Runs the ingestion script every 10 minutes and commits the result |
| `dbt/` | dbt-duckdb project: staging model + hourly/utilization marts, with tests |
| `data/raw/station_status.csv` | The growing, append-only raw dataset (committed) |
| `dashboard/build_dashboard.py` | Builds the station map + hourly availability charts from the dbt marts |
| `dashboard/` | Dashboard HTML + PNG screenshots |
| `Dockerfile` | Containerizes the ingestion script |

## Data model

- `stg_station_status` — one row per station per ingestion run, cast/cleaned
- `station_utilization` — hourly avg. bikes/stands per station (per-station drill-down)
- `avg_availability_by_hour` — city-wide avg. availability by hour of day, across all
  days observed so far

7 dbt tests (not-null on keys, uniqueness on the hourly grain) — all passing.

## Reproduce locally

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your JCDecaux API key

python ingestion/fetch_station_status.py    # one manual fetch
cd dbt && dbt run && dbt test               # build + test the models
cd ../dashboard && python build_dashboard.py
```

## Known limitations

- The hourly/daily patterns are only as good as how long the pipeline has been
  running — check the first commit date in this repo's history for how much history
  exists when you're reading this.
- `data/raw/station_status.csv` grows forever and is never compacted. At one row per
  station per 10-minute run (~114 stations), that's roughly 16,000 rows/day — fine for
  months, but would need a rollover/partitioning strategy for long-term production use.
- JCDecaux's API occasionally returns `null` for `mainStands` on stations that are
  temporarily offline; those rows are kept with nulls rather than dropped, since a
  missing station is itself a signal (e.g. maintenance).
