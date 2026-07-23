# Dublin Bikes Real-Time Pipeline

An automated pipeline that ingests live Dublin Bikes station availability every 10
minutes, stores it as an append-only dataset committed straight to this repo, and
transforms it with dbt into hourly availability and utilization tables.

**Status: in progress — scaffolding done, first live ingestion run pending.**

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
| `dashboard/` | Dashboard build script + exported charts |
| `Dockerfile` | Containerizes the ingestion script |

## Reproduce locally

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your JCDecaux API key

python ingestion/fetch_station_status.py    # one manual fetch
cd dbt && dbt run && dbt test               # build + test the models
```

## Next steps

- [ ] First live ingestion run + GitHub Actions secret set up
- [ ] Validate dbt models against real data
- [ ] Dashboard (station map + hourly availability pattern)
- [ ] Let it run for a few days to accumulate a real time series before drawing conclusions
