-- Hourly average availability per station — the core table the dashboard
-- reads for per-station drill-down.

select
    station_number,
    station_name,
    date_trunc('hour', fetched_at) as hour,
    avg(available_bikes) as avg_available_bikes,
    avg(available_bike_stands) as avg_available_stands,
    avg(bike_stands) as avg_total_stands,
    avg(available_bikes) / nullif(avg(bike_stands), 0) as avg_utilization_pct,
    count(*) as n_observations
from {{ ref('stg_station_status') }}
group by 1, 2, 3
