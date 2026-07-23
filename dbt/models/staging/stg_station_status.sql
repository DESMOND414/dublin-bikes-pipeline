-- Reads the raw ingestion CSV directly (no load step needed — duckdb reads
-- CSV files in place). Path is relative to where `dbt` is invoked from
-- (the dbt/ directory); see README for the exact command.

select
    cast(fetched_at as timestamp) as fetched_at,
    number as station_number,
    name as station_name,
    address,
    lat,
    lng,
    bike_stands,
    available_bike_stands,
    available_bikes,
    status,
    last_update
from read_csv_auto('../data/raw/station_status.csv', header = true)
where number is not null
