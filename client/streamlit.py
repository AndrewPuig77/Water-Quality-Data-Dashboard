import math
from datetime import date

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

st.set_page_config(page_title="Water Quality Dashboard", layout="wide")

API_BASE = "http://127.0.0.1:5000/api"
TIMEOUT = 50


def api_get(path, params=None):
    return requests.get(f"{API_BASE}/{path}", params=params, timeout=TIMEOUT)


@st.cache_data(ttl=300)
def load_metadata():
    """Available survey dates and analyzable fields from the API."""
    dates = api_get("dates").json().get("dates", [])
    fields = api_get("fields").json()
    return dates, fields


st.title("Water Quality Data Dashboard")

try:
    available_dates, field_info = load_metadata()
except (requests.exceptions.RequestException, ValueError) as e:
    st.error(f"Failed to connect to API: {e}")
    st.info("Make sure your Flask API is running at http://127.0.0.1:5000")
    st.stop()

numeric_fields = field_info.get("numeric", ["temperature", "salinity", "odo"])
outlier_fields = field_info.get("outlier", ["temperature", "salinity", "odo"])

# ---------------- Sidebar ----------------
st.sidebar.title("Control Panel")

st.sidebar.subheader("Date Filter")
date_mode = st.sidebar.radio("Mode", ["All Dates", "Single Date", "Date Range"], key="date_mode")

params = {}
active_filters = []

if date_mode == "Single Date":
    if available_dates:
        chosen = st.sidebar.selectbox("Survey date", available_dates, key="single_date")
        params["date"] = chosen
        active_filters.append(f"Date: {chosen}")
    else:
        st.sidebar.warning("No dates available")
elif date_mode == "Date Range":
    if available_dates:
        first, last = date.fromisoformat(available_dates[0]), date.fromisoformat(available_dates[-1])
    else:
        first = last = date.today()
    date_range = st.sidebar.date_input("Start and end dates", value=(first, last), key="date_range")
    if len(date_range) == 2:
        start_date, end_date = date_range
        params["date_start"] = start_date.isoformat()
        params["date_end"] = end_date.isoformat()
        active_filters.append(f"Range: {start_date.isoformat()} to {end_date.isoformat()}")

RANGE_FILTERS = [
    ("Temperature (°C)", "Temp", "temp", "°C"),
    ("Salinity (ppt)", "Salinity", "sal", "ppt"),
    ("ODO (mg/L)", "ODO", "odo", "mg/L"),
]
for heading, label, key, unit in RANGE_FILTERS:
    st.sidebar.subheader(heading)
    lo = st.sidebar.number_input(f"Min {label}", value=None, format="%.2f", key=f"{key}_min")
    hi = st.sidebar.number_input(f"Max {label}", value=None, format="%.2f", key=f"{key}_max")
    if lo is not None:
        params[f"min_{key}"] = lo
    if hi is not None:
        params[f"max_{key}"] = hi
    if lo is not None or hi is not None:
        lo_text = lo if lo is not None else "Min"
        hi_text = hi if hi is not None else "Max"
        active_filters.append(f"{label}: {lo_text} - {hi_text} {unit}")

st.sidebar.subheader("Pagination")
limit = st.sidebar.slider("Limit", min_value=100, max_value=1000, value=100, step=10)

# Go back to the first page whenever the filters or page size change.
filter_signature = (tuple(sorted(params.items())), limit)
if st.session_state.get("filter_signature") != filter_signature:
    st.session_state["filter_signature"] = filter_signature
    st.session_state["skip_input"] = 0

skip = st.sidebar.number_input("Skip (offset)", min_value=0, step=limit, key="skip_input")
params.update({"limit": limit, "skip": skip})

with st.sidebar.expander("Debug (request params)", expanded=False):
    st.write("params:", params)

if active_filters:
    st.info("**Active Filters:** " + " | ".join(active_filters))
else:
    st.info("**No filters applied** - Showing all data")

# ---------------- Observations ----------------
try:
    response = api_get("observations", params)
except requests.exceptions.RequestException as e:
    st.error(f"Failed to connect to API: {e}")
    st.stop()

if response.status_code != 200:
    st.error(f"API request failed with status code {response.status_code}")
    st.write("Response:", response.text)
    st.stop()

data = response.json()
items = data.get("items", [])
total_count = data.get("count", 0)

total_pages = max(1, math.ceil(total_count / limit))
current_page = skip // limit + 1

col1, col2, col3 = st.columns(3)
col1.metric("Total Matching Records", f"{total_count:,}")
col2.metric("Returned Records", len(items))
col3.metric("Page", f"{current_page} / {total_pages}")


def go_prev():
    st.session_state["skip_input"] = max(0, st.session_state["skip_input"] - limit)


def go_next():
    last_page_skip = (total_pages - 1) * limit
    st.session_state["skip_input"] = min(last_page_skip, st.session_state["skip_input"] + limit)


nav_col1, nav_col2 = st.columns(2)
nav_col1.button("Previous", on_click=go_prev, disabled=current_page <= 1)
nav_col2.button("Next", on_click=go_next, disabled=current_page >= total_pages)

if not items:
    st.warning("No observations found with the current filters.")
else:
    df = pd.DataFrame(items)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    if "Time hh:mm:ss" in df.columns:
        df = df.rename(columns={"Time hh:mm:ss": "time"})

    st.subheader("Observations Data")
    display_cols = ["date", "time", "latitude", "longitude", "temperature", "salinity", "odo"]
    st.dataframe(df[[c for c in display_cols if c in df.columns]], width="stretch", height=300)

    st.download_button(
        label="Download Data as CSV",
        data=df.to_csv(index=False),
        file_name="water_quality_data.csv",
        mime="text/csv",
    )

    st.subheader("Visualizations")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Temperature Over Time", "Salinity Distribution", "Temp vs Salinity", "Map View"]
    )

    with tab1:
        if {"temperature", "timestamp"} <= set(df.columns) and df["timestamp"].notna().any():
            df_sorted = df.dropna(subset=["timestamp"]).sort_values("timestamp")
            fig1 = px.line(df_sorted, x="timestamp", y="temperature", color="date",
                           title="Temperature Over Time",
                           labels={"temperature": "Temperature (°C)", "timestamp": "Time",
                                   "date": "Survey date"})
            st.plotly_chart(fig1)
        else:
            st.warning("Temperature data not available")

    with tab2:
        if "salinity" in df.columns:
            fig2 = px.histogram(df, x="salinity", nbins=30, title="Salinity Distribution",
                                labels={"salinity": "Salinity (ppt)"})
            fig2.update_traces(marker_color="#4ECDC4")
            fig2.update_layout(yaxis_title="Frequency")
            st.plotly_chart(fig2)
        else:
            st.warning("Salinity data not available")

    with tab3:
        if {"temperature", "salinity", "odo"} <= set(df.columns):
            fig3 = px.scatter(df, x="temperature", y="salinity", color="odo",
                              title="Temperature vs Salinity (colored by ODO)",
                              labels={"temperature": "Temperature (°C)",
                                      "salinity": "Salinity (ppt)", "odo": "ODO (mg/L)"},
                              color_continuous_scale="Viridis")
            st.plotly_chart(fig3)
        else:
            st.warning("Required data not available for scatter plot")

    with tab4:
        if {"latitude", "longitude"} <= set(df.columns):
            hover = [c for c in ["temperature", "salinity", "odo", "date", "time"] if c in df.columns]
            # Center on the points and zoom so their extent fills the map.
            lat_min, lat_max = df["latitude"].min(), df["latitude"].max()
            lon_min, lon_max = df["longitude"].min(), df["longitude"].max()
            span = max(lat_max - lat_min, lon_max - lon_min, 1e-4)
            zoom = min(18, max(3, math.log2(360 / span) - 1.5))
            fig4 = px.scatter_map(df, lat="latitude", lon="longitude", hover_data=hover,
                                  color="temperature" if "temperature" in df.columns else None,
                                  center={"lat": (lat_min + lat_max) / 2, "lon": (lon_min + lon_max) / 2},
                                  zoom=zoom, title="Observation Locations",
                                  map_style="open-street-map")
            fig4.update_traces(marker={"size": 9})
            st.plotly_chart(fig4)
        else:
            st.warning("Location data not available")

# ---------------- Summary statistics ----------------
st.divider()
st.subheader("Summary Statistics")

stats_fields = st.multiselect(
    "Fields for summary statistics", options=numeric_fields,
    default=[f for f in ["temperature", "salinity", "odo"] if f in numeric_fields],
)
if stats_fields:
    try:
        stats_response = api_get("stats", {"fields": ",".join(stats_fields)})
        if stats_response.status_code == 200:
            stats = stats_response.json()
            cols = st.columns(len(stats_fields))
            for col, field in zip(cols, stats_fields):
                with col:
                    st.markdown(f"**{field}**")
                    fstats = stats.get(field, {})
                    if fstats.get("count"):
                        st.write(f"Min: {fstats['min']:.2f}")
                        st.write(f"Max: {fstats['max']:.2f}")
                        st.write(f"Mean: {fstats['mean']:.2f}")
                        st.write(f"Std Dev: {fstats['stddev']:.2f}")
                        st.write(f"Count: {fstats['count']:,}")
                        st.write(f"P25: {fstats['percentiles']['25']:.2f}")
                        st.write(f"P50: {fstats['percentiles']['50']:.2f}")
                        st.write(f"P75: {fstats['percentiles']['75']:.2f}")
                    else:
                        st.write("No data available")
        else:
            st.error(f"Failed to fetch statistics: {stats_response.text}")
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching stats: {e}")

# ---------------- Outliers ----------------
st.divider()
st.subheader("Outlier Detection")

col1, col2, col3 = st.columns(3)
with col1:
    outlier_field = st.selectbox("Field", options=outlier_fields, key="outlier_field")
with col2:
    outlier_method = st.selectbox("Method", ["zscore", "iqr"], key="outlier_method")
with col3:
    # Keyed per method so switching methods resets k to that method's default.
    outlier_k = st.number_input("K value", value=3.0 if outlier_method == "zscore" else 1.5,
                                step=0.1, format="%.2f", key=f"outlier_k_{outlier_method}")

if st.button("Detect Outliers", key="detect_outliers_btn"):
    try:
        outlier_response = api_get(
            "outliers", {"field": outlier_field, "method": outlier_method, "k": outlier_k}
        )
        outlier_data = outlier_response.json()
        if outlier_response.status_code != 200:
            st.error(f"Failed to fetch outliers: {outlier_data.get('error', outlier_response.text)}")
        else:
            outliers = outlier_data.get("outliers", [])
            st.metric("Outliers Found", outlier_data.get("count", 0))

            s = outlier_data.get("statistics", {})
            if outlier_method == "zscore" and s:
                st.info(f"**Detection Statistics:** Mean: {s['mean']:.2f}, Std Dev: {s['stddev']:.2f}")
            elif s:
                st.info(f"**Detection Statistics:** Q1: {s['q1']:.2f}, Q3: {s['q3']:.2f}, IQR: {s['iqr']:.2f}")
                st.write(f"Bounds: [{s['lower_bound']:.2f}, {s['upper_bound']:.2f}]")

            if outliers:
                outlier_df = pd.DataFrame(outliers)
                display_cols = [outlier_field, "latitude", "longitude", "date", "timestamp", "z_score"]
                st.dataframe(outlier_df[[c for c in display_cols if c in outlier_df.columns]],
                             width="stretch")
                st.download_button(
                    label="Download Outliers as CSV",
                    data=outlier_df.to_csv(index=False),
                    file_name=f"outliers_{outlier_field}_{outlier_method}.csv",
                    mime="text/csv",
                    key="download_outliers",
                )
            else:
                st.success("No outliers detected with current parameters.")
    except (requests.exceptions.RequestException, ValueError) as e:
        st.error(f"Error detecting outliers: {type(e).__name__}: {e}")
