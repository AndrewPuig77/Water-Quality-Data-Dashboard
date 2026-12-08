# Water Quality Data Dashboard

A full-stack environmental monitoring platform for processing, analyzing, and visualizing water quality data collected by autonomous surface vehicles (ASVs) in FIU's Biscayne Bay marine robotics expeditions.

https://github.com/gregorymurad/marineRobotics


## Contributors

- [@AndrewPuig77](https://github.com/AndrewPuig77) — Andrew Puig — Collaborator
- [@devsingh1625](https://github.com/devsingh1625) — Devpreet Singh — Collaborator
- [@MCobos3](https://github.com/MCobos3) — Matt Cobos — Collaborator
- [@Sword105](https://github.com/Sword105) — Ethan Drouillard — Collaborator

---

## Table of Contents

- [Overview](#overview)
- [Demo](#demo)
- [Features & Dashboard](#features--dashboard)
- [Technology Stack](#technology-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start-windows-powershell)
- [Running Tests](#running-tests)
- [API Documentation](#api-documentation)
- [Dataset Information](#dataset-information)

---

## Overview

This project provides a solution for environmental researchers and scientists to:
- Clean and process raw water quality sensor data
- Query data through a REST API with date, range and pagination filters
- Visualize environmental trends and patterns interactively
- Detect outliers on demand with z-score or IQR methods

The dashboard focuses on temperature (°C), salinity (ppt) and dissolved oxygen (mg/L), with pH, turbidity, chlorophyll and GPS position also available for summary statistics. All data comes from four ASV surveys in Biscayne Bay, Florida (see [Dataset Information](#dataset-information)).

---

## Demo

![Dashboard demo](docs/demo.gif)

A 50-second walkthrough of the dashboard ([MP4 version](docs/demo.mp4)):

1. Paging through all 3,204 cleaned readings with Previous/Next
2. Filtering by a date range plus a minimum temperature of 29°C (1,089 matching records), then clearing the temperature filter
3. Selecting the 10/7/22 survey and raising the page size to 1,000 rows
4. Switching between the four charts: temperature over time, salinity distribution, temperature vs salinity, and the map of the vehicle's route
5. Viewing summary statistics, then running IQR outlier detection on salinity (769 outliers)

---

## Features & Dashboard

The chart screenshots below show the 10/7/22 survey with the page size set to 1,000 rows.

### Interactive Data Table with Filters

Environmental researchers need to quickly access specific time periods to study seasonal patterns, identify trends, or investigate particular events like algae blooms or temperature anomalies.

![Data table with the date range filter](docs/images/dashboard-table.png)

Left Sidebar - Filter Controls

**Date Filtering**

- **All Dates**: No date filter (default)
- **Single Date Mode**: Pick one of the survey dates to view data from that day only
- **Date Range Mode**: Choose start and end dates; defaults to the first and last survey dates

**Temperature Range (°C)**

- **Min Temp**: Set lower temperature threshold (e.g., 26°C)
- **Max Temp**: Set upper temperature threshold (e.g., 30°C)

**Salinity Range (ppt - parts per thousand)**

- **Min Salinity**: Filter for low salinity zones (freshwater influence)
- **Max Salinity**: Filter for high salinity zones (ocean water)

**Dissolved Oxygen - ODO Range (mg/L)**

- **Min ODO**: Set minimum oxygen threshold (e.g., 4.0 mg/L)
- **Max ODO**: Set maximum oxygen threshold (e.g., 6.0 mg/L)

Filters apply as soon as they change, and changing a filter returns you to the first page.

**Pagination Controls**

- **Limit**: Records per page (100-1000)
- **Skip**: Offset into the results; the Previous/Next buttons move it one page at a time

The main dashboard displays water quality observations in an interactive table with:
- **Metrics**: Total matching records, returned records and current page. With no filters and the default limit of 100 this shows 3,204 records, 100 returned, page 1 / 33
- **Pagination Controls**: Navigate through results with Previous/Next buttons
- **Multi-Column Display**: View date, time, latitude, longitude, temperature, salinity, and ODO together
- **CSV Download**: Download the current page of results


---

### Summary Statistics Panel

![Summary statistics panel](docs/images/summary-stats.png)

Statistical overview of the full cleaned dataset (3,204 measurements per field):

| Field | Min | Max | Mean | Std Dev | P25 | P50 | P75 |
|-------|-----|-----|------|---------|-----|-----|-----|
| Temperature (°C) | 26.60 | 32.40 | 28.70 | 1.14 | 28.50 | 28.70 | 29.30 |
| Salinity (ppt) | 2.76 | 50.12 | 32.74 | 17.05 | 32.72 | 38.25 | 46.37 |
| ODO (mg/L) | 2.42 | 7.85 | 5.00 | 1.75 | 3.09 | 5.38 | 6.09 |
| pH | 7.86 | 8.31 | 8.16 | 0.11 | 8.11 | 8.19 | 8.20 |

**Additional Fields**: Latitude, longitude, turbidity (NTU), chlorophyll (ug/L), ODO saturation (%), specific conductance (mS/cm) and depth (feet) can also be selected.

**Why this matters**: Quick statistical summaries help researchers understand the overall data distribution, identify normal ranges, and spot potential data quality issues before deep analysis.

---

### Visualizations

The charts are drawn from the current page of results, so they change with the filters and pagination.

#### Temperature Over Time

![Temperature over time chart](docs/images/chart-temperature.png)

Temperature plotted against each reading's timestamp, with one line per survey date.

#### Salinity Distribution

![Salinity distribution histogram](docs/images/chart-salinity.png)

A 30-bin histogram of salinity measurements. Salinity varies widely between surveys: the 12/16/21 survey stays between 46.32 and 50.12 ppt, while the 10/7/22 survey ranges from 3.55 to 40.60 ppt (mean 22.95).

**Why this matters**: Salinity distribution helps identify:
- Freshwater intrusion from land runoff
- Areas with different water masses
- Mixing zones between ocean and estuary
- Potential habitat boundaries for marine species

---

#### Temperature vs Salinity Correlation

![Temperature vs salinity scatter plot colored by ODO](docs/images/chart-temp-salinity.png)

This scatter plot shows temperature (x-axis) against salinity (y-axis), with each point colored by dissolved oxygen (ODO) on a Viridis scale (purple = low, yellow = high).

**Why this matters**:
- Temperature-salinity relationships indicate water mass characteristics
- ODO patterns help identify oxygen-rich vs oxygen-poor zones
- Useful for understanding marine habitat suitability

---

#### Geographic Distribution Map

![Map of the vehicle's route on 10/7/22](docs/images/chart-map.png)

An OpenStreetMap view of each observation's position, colored by temperature. The map centers on the points shown and zooms to fit them:
- **Location**: Near FIU Biscayne Bay Campus (latitude 25.881–25.913, longitude -80.147 to -80.137). Each survey covers an area of roughly 100–150 m
- **Hover**: Shows temperature, salinity, ODO, date and time for each point

**Why this matters**:
- Spatial context for understanding data variations
- Identify sampling coverage gaps
- Correlate measurements with physical geography
- Plan future sampling routes

---

### Outlier Detection

Outlier detection across the full dataset for temperature, salinity, ODO or pH, with two methods:

![Z-score outlier detection on temperature](docs/images/outliers.png)

**Z-Score Example**:
- **Field**: Temperature
- **K value**: 3.00 (flag readings more than 3 standard deviations from the mean)
- **Results**: 4 outliers found
- **Detection Statistics**: Mean: 28.70, Std Dev: 1.14

**Example Outlier Detected**:
| Temperature | Latitude | Longitude | Date | Z-Score |
|-------------|----------|-----------|------|---------|
| 32.4°C | 25.881 | -80.1469 | 10/21/21 | 3.25 |

**IQR Example**: Salinity with k = 1.5 gives Q1 = 32.72, Q3 = 46.37 and bounds [12.245, 66.845]. That flags 769 readings: 754 of them are low-salinity water from the 10/7/22 survey and 15 are from 10/21/21.

**Why Outlier Detection is Useful**:

1. **Data Quality Assurance**
   - Identifies sensor malfunctions or calibration errors
   - Flags physically implausible values

2. **Environmental Anomaly Detection**
   - Spots unusual events like thermal discharge or freshwater inflow
   - Can point to pollution incidents or algae bloom conditions

3. **Scientific Integrity**
   - Ensures statistical analyses aren't skewed by bad data

**Two Detection Methods**:
- **Z-Score**: Flags values where |value - mean| / std dev > k. Best for normally distributed data. Default k = 3.0
- **IQR (Interquartile Range)**: Flags values outside [Q1 - k·IQR, Q3 + k·IQR]. More robust to non-normal distributions. Default k = 1.5

**Download Functionality**: Export outliers as CSV for detailed investigation and reporting

---

## Technology Stack

**Backend**
- **Flask**: REST API framework
- **MongoDB**: NoSQL database for document storage
- **Pandas & NumPy**: Data processing and statistical analysis

**Frontend**
- **Streamlit**: Interactive dashboard framework
- **Plotly**: Interactive visualizations

**Data Processing**
- **Z-score Analysis**: Outlier removal during cleaning
- **CSV Processing**: Automated data ingestion pipeline

**Testing**
- **pytest** with **mongomock**: API and pipeline tests without a running MongoDB

---

## Architecture

```
┌─────────────────┐
│   Raw CSV Data  │
│  (ASV Sensors)  │
└────────┬────────┘
         │
         ▼
┌─────────────────────────┐
│  Data Cleaning Pipeline │
│  (main.py)              │
│  - CSV consolidation    │
│  - Per-survey z-score   │
│    outlier removal      │
│    (k=3.0)              │
│  - ISO date/timestamp   │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│   MongoDB Database      │
│   (water_quality_data)  │
│   - Collection: asv_1   │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│    Flask REST API       │
│    (app.py)             │
│  - /api/health          │
│  - /api/fields          │
│  - /api/dates           │
│  - /api/observations    │
│  - /api/stats           │
│  - /api/outliers        │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│  Streamlit Dashboard    │
│  (streamlit.py)         │
│  - Interactive filters  │
│  - Plotly charts        │
│  - Outlier detection    │
└─────────────────────────┘
```

---

## Project Structure

```
.
├── api/
│   └── app.py                # Flask REST API server
├── main/
│   └── main.py               # Data cleaning & MongoDB ingestion
├── client/
│   └── streamlit.py          # Interactive dashboard
├── data/
│   ├── source_data/          # Raw CSV files from the ASV (4 surveys)
│   └── cleaned.csv           # Processed dataset (generated by main.py)
├── docs/                     # Demo video/GIF and README screenshots
├── tests/                    # pytest suite (uses mongomock)
├── requirements.txt          # Python dependencies
├── .env                      # MongoDB credentials (not in repo)
└── README.md                 # This file
```

---

## Quick Start (Windows, PowerShell)

### 1. Create Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a `.env` file in the repository root:

```env
MONGODB_URI=cluster0.xxxxx.mongodb.net
MONGO_USER=your_mongo_user
MONGO_PASS=your_mongo_password
```

**Note**: `MONGODB_URI` should be the host portion only (without `mongodb+srv://`)

### 4. Process and Clean Data

```powershell
python main/main.py
```

This will:
- Load the CSV files from `data/source_data/` (3,287 rows)
- Remove rows with a z-score above 3.0 on temperature, salinity or ODO, computed within each survey day (83 rows)
- Export the 3,204 remaining rows to `data/cleaned.csv`
- Replace the contents of the MongoDB `asv_1` collection with those records

Run `python main/main.py --skip-db` to only produce `data/cleaned.csv` without connecting to MongoDB.

### 5. Start Flask API Server

```powershell
python api/app.py
```

API runs on `http://127.0.0.1:5000`. Set `$env:FLASK_DEBUG = "1"` first to enable Flask debug mode for local development.

### 6. Launch Streamlit Dashboard

Open a **new terminal**, activate the virtual environment, then run:

```powershell
streamlit run client/streamlit.py
```

Dashboard opens at `http://localhost:8501`

---

## Running Tests

```powershell
python -m pytest tests
```

The tests run the cleaning pipeline on `data/source_data/` and load the result into an in-memory mongomock database, so no MongoDB connection or `.env` is needed.

---

## API Documentation

### Base URL
```
http://127.0.0.1:5000/api
```

All responses are JSON format.

---

### GET `/api/health`

Health check endpoint for monitoring.

**Response**:
```json
{ "status": "ok" }
```

---

### GET `/api/fields`

Lists the fields that `/api/stats` and `/api/outliers` accept.

**Response**:
```json
{
  "numeric": ["temperature", "salinity", "odo", "pH", "latitude", "longitude",
              "Turbid+ NTU", "Chl ug/L", "ODOsat %", "SpCond mS/cm", "Depth feet"],
  "outlier": ["temperature", "salinity", "odo", "pH"]
}
```

---

### GET `/api/dates`

Returns the distinct survey dates in the database as sorted ISO (`YYYY-MM-DD`) strings.

**Response**:
```json
{
  "dates": ["2021-10-21", "2021-12-16", "2022-10-07", "2022-11-16"]
}
```

**Use Case**: Populate date pickers in the UI

---

### GET `/api/observations`

Query water quality observations with filtering and pagination. Results are sorted by timestamp.

**Query Parameters**:

Dates accept `YYYY-MM-DD` or `MM/DD/YY` (leading zeros optional). If `date` is given, `date_start` and `date_end` are ignored.

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `limit` | int | Records per page (default 100, max 1000) | `100` |
| `skip` | int | Pagination offset (default 0) | `0` |
| `date` | string | Exact survey date | `2021-12-16` |
| `date_start` | string | Range start date (inclusive) | `2022-10-01` |
| `date_end` | string | Range end date (inclusive) | `2022-11-30` |
| `min_temp` | float | Minimum temperature (°C) | `26.0` |
| `max_temp` | float | Maximum temperature (°C) | `30.0` |
| `min_sal` | float | Minimum salinity (ppt) | `30.0` |
| `max_sal` | float | Maximum salinity (ppt) | `35.0` |
| `min_odo` | float | Minimum dissolved oxygen (mg/L) | `4.0` |
| `max_odo` | float | Maximum dissolved oxygen (mg/L) | `6.0` |

**Example Request**:
```
GET /api/observations?limit=100&skip=0&date_start=2022-10-01&date_end=2022-11-30&min_temp=26.0&max_temp=30.0
```

**Response** (each item also carries every other sensor column from the source CSV, abbreviated here):
```json
{
  "count": 2014,
  "returned": 100,
  "items": [
    {
      "date": "10/7/22",
      "date_iso": "2022-10-07",
      "timestamp": "2022-10-07T11:02:04",
      "Time hh:mm:ss": "11:02:04",
      "latitude": 25.91273133,
      "longitude": -80.13782033,
      "temperature": 29.39999962,
      "salinity": 40.6,
      "odo": 3.03,
      "pH": 8.2
    },
    ...
  ]
}
```

**Date Note**: The raw data stores dates as `M/D/YY` strings, which don't sort chronologically. The cleaning pipeline adds `date_iso` (`YYYY-MM-DD`) and `timestamp` fields, and date filters compare against `date_iso`.

---

### GET `/api/stats`

Calculate summary statistics for numeric fields over the whole dataset.

**Query Parameters**:
- `fields` (comma-separated) - Which fields to analyze (default: `temperature,salinity,odo`). Must be from `/api/fields` `numeric`; anything else returns 400.

**Example Request**:
```
GET /api/stats?fields=temperature,salinity,odo
```

**Response** (values rounded here):
```json
{
  "temperature": {
    "count": 3204,
    "mean": 28.70,
    "stddev": 1.14,
    "min": 26.60,
    "max": 32.40,
    "percentiles": { "25": 28.50, "50": 28.70, "75": 29.30 }
  },
  "salinity": {
    "count": 3204,
    "mean": 32.74,
    "stddev": 17.05,
    "min": 2.76,
    "max": 50.12,
    "percentiles": { "25": 32.72, "50": 38.25, "75": 46.37 }
  },
  "odo": {
    "count": 3204,
    "mean": 5.00,
    "stddev": 1.75,
    "min": 2.42,
    "max": 7.85,
    "percentiles": { "25": 3.09, "50": 5.385, "75": 6.09 }
  }
}
```

`stddev` is the population standard deviation.

---

### GET `/api/outliers`

Detect statistical outliers using Z-score or IQR methods.

**Query Parameters**:

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `field` | string | Yes | Field to analyze (`temperature`, `salinity`, `odo`, `pH`) |
| `method` | string | No | Detection method: `zscore` or `iqr` (default: `zscore`) |
| `k` | float | No | Threshold value (default: 3.0 for zscore, 1.5 for iqr) |

**Example Request (Z-Score)**:
```
GET /api/outliers?field=temperature&method=zscore&k=3.0
```

**Response** (values rounded here):
```json
{
  "count": 4,
  "outliers": [
    {
      "temperature": 32.4,
      "latitude": 25.88098848,
      "longitude": -80.14693682,
      "date": "10/21/21",
      "timestamp": "2021-10-21T10:32:42",
      "z_score": 3.2534
    },
    ...
  ],
  "method": "zscore",
  "field": "temperature",
  "k": 3.0,
  "statistics": {
    "mean": 28.70,
    "stddev": 1.14
  }
}
```

**Example Request (IQR)**:
```
GET /api/outliers?field=salinity&method=iqr&k=1.5
```

**Response**:
```json
{
  "count": 769,
  "outliers": [...],
  "method": "iqr",
  "field": "salinity",
  "k": 1.5,
  "statistics": {
    "q1": 32.72,
    "q3": 46.37,
    "iqr": 13.65,
    "lower_bound": 12.245,
    "upper_bound": 66.845
  }
}
```

---

## Dataset Information

**Source**: FIU Marine Robotics - Biscayne Bay Expeditions
**Collection Method**: Autonomous Surface Vehicle (ASV) sensors
**Surveys**:

| Date | Source file | Raw rows | After cleaning |
|------|-------------|----------|----------------|
| 10/21/21 | `2021-oct21.csv` | 351 | 330 |
| 12/16/21 | `2021-dec16.csv` | 622 | 597 |
| 10/7/22 | `2022-oct7.csv` | 1,771 | 1,771 |
| 11/16/22 | `2022-nov16.csv` | 543 | 506 |
| **Total** | | **3,287** | **3,204** |

**Parameters measured include**:
- Temperature (°C)
- Salinity (ppt - parts per thousand)
- Dissolved Oxygen (mg/L and % saturation)
- pH
- Turbidity (NTU), chlorophyll (ug/L), specific conductance (mS/cm)
- GPS coordinates (latitude/longitude)
- Date and time
- Vehicle telemetry (heading, speed, battery, depth and more)
