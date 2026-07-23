"""
Build the Dublin Bikes dashboard from the dbt-duckdb marts.

Note: this pipeline just started ingesting, so early runs of this script
will only have a handful of snapshots to work with (no rich hourly pattern
yet). The `avg_availability_by_hour` chart will get more meaningful as the
GitHub Actions cron job accumulates more days of data — it's designed to
improve on its own without any code changes.
"""

import pathlib

import duckdb
import plotly.express as px
import plotly.graph_objects as go

DB_PATH = "../data/dublin_bikes.duckdb"
DASHBOARD_HTML = "dublin_bikes_dashboard.html"


def load_tables():
    con = duckdb.connect(DB_PATH, read_only=True)
    latest_snapshot = con.execute(
        """
        select station_name, lat, lng, available_bikes, available_bike_stands,
               bike_stands, status
        from stg_station_status
        where fetched_at = (select max(fetched_at) from stg_station_status)
        """
    ).df()
    hourly = con.execute("select * from avg_availability_by_hour order by hour_of_day").df()
    con.close()
    return latest_snapshot, hourly


def make_station_map(latest: "pd.DataFrame") -> go.Figure:
    fig = px.scatter_map(
        latest,
        lat="lat",
        lon="lng",
        size="bike_stands",
        color="available_bikes",
        color_continuous_scale="RdYlGn",
        hover_name="station_name",
        hover_data={"available_bikes": True, "available_bike_stands": True, "lat": False, "lng": False},
        zoom=11.5,
        title="Current Bike Availability by Station",
    )
    fig.update_layout(map_style="open-street-map", margin={"r": 0, "t": 40, "l": 0, "b": 0})
    return fig


def make_hourly_chart(hourly: "pd.DataFrame") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(x=hourly["hour_of_day"], y=hourly["avg_available_bikes"], name="Avg available bikes")
    )
    fig.update_layout(
        title="Average City-Wide Bike Availability by Hour of Day (accumulates over time)",
        xaxis_title="Hour of day",
        yaxis_title="Avg. available bikes per station",
    )
    fig.update_xaxes(range=[-0.5, 23.5], dtick=1)
    return fig


if __name__ == "__main__":
    latest, hourly = load_tables()

    station_map = make_station_map(latest)
    hourly_chart = make_hourly_chart(hourly)

    pathlib.Path(".").mkdir(exist_ok=True)
    with open(DASHBOARD_HTML, "w") as f:
        f.write("<html><head><title>Dublin Bikes Dashboard</title></head><body>\n")
        f.write("<h1>Dublin Bikes Live Availability Dashboard</h1>\n")
        f.write(station_map.to_html(full_html=False, include_plotlyjs="cdn"))
        f.write(hourly_chart.to_html(full_html=False, include_plotlyjs=False))
        f.write("</body></html>\n")
    print(f"Wrote {DASHBOARD_HTML}")

    station_map.write_image("station_map.png", width=1000, height=800, scale=2)
    hourly_chart.write_image("hourly_availability.png", width=1100, height=500, scale=2)
    print("Wrote station_map.png and hourly_availability.png")
