-- City-wide bike availability pattern by hour of day, across all stations
-- and all days observed so far — the "when are bikes hardest to find"
-- view the dashboard's trend chart is built from.

select
    extract(hour from fetched_at) as hour_of_day,
    avg(available_bikes) as avg_available_bikes,
    avg(available_bike_stands) as avg_available_stands,
    count(distinct station_number) as n_stations,
    count(*) as n_observations
from {{ ref('stg_station_status') }}
group by 1
order by 1
