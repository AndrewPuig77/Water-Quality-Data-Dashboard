"""Clean the raw ASV CSV files and load them into MongoDB.

Usage:
    python main/main.py            # clean, write data/cleaned.csv, load MongoDB
    python main/main.py --skip-db  # clean and write data/cleaned.csv only
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

SOURCE_DIR = os.path.join("data", "source_data")
OUTPUT_PATH = os.path.join("data", "cleaned.csv")

# Columns checked for outliers.
NUMERIC_COLS = ["Temperature (c)", "Salinity (ppt)", "ODO mg/L"]
Z_THRESHOLD = 3.0

# Source column -> field name stored in MongoDB.
RENAME = {
    "Temperature (c)": "temperature",
    "Salinity (ppt)": "salinity",
    "ODO mg/L": "odo",
    "Date": "date",
    "Latitude": "latitude",
    "Longitude": "longitude",
}


def load_source_csvs(source_dir=SOURCE_DIR):
    """Read and concatenate every CSV in source_dir."""
    csv_files = sorted(glob.glob(os.path.join(source_dir, "*.csv")))
    if not csv_files:
        raise SystemExit(
            f"No source CSV files found in {source_dir}/. "
            "Place the raw ASV CSV files there and re-run."
        )
    df = pd.concat([pd.read_csv(f) for f in csv_files], ignore_index=True)
    print("Loaded files:", [os.path.basename(f) for f in csv_files])
    return df


def clean(df, threshold=Z_THRESHOLD):
    """Drop rows whose z-score on any NUMERIC_COLS exceeds threshold.

    Z-scores are computed within each survey day (the Date column), so a day
    that was simply warmer or saltier than another is not flagged as an outlier.
    Rows missing any NUMERIC_COLS value are also dropped.
    """
    df = df.copy()
    df[NUMERIC_COLS] = df[NUMERIC_COLS].apply(pd.to_numeric, errors="coerce")

    grouped = df.groupby("Date")[NUMERIC_COLS]
    means = grouped.transform("mean")
    stds = grouped.transform(lambda s: s.std(ddof=0)).replace(0, np.nan)
    z = (df[NUMERIC_COLS] - means) / stds

    is_outlier = (z.abs() > threshold).any(axis=1)
    cleaned = df.loc[~is_outlier].dropna(subset=NUMERIC_COLS)

    report = {
        "total": len(df),
        "outliers_removed": int(is_outlier.sum()),
        "missing_removed": int((~is_outlier).sum()) - len(cleaned),
        "remaining": len(cleaned),
    }
    return cleaned, report


def to_records(df_clean):
    """Rename fields for MongoDB and add sortable date and timestamp fields."""
    out = df_clean.rename(columns=RENAME)
    parsed_date = pd.to_datetime(out["date"], format="%m/%d/%y")
    # ISO date (YYYY-MM-DD) sorts chronologically, unlike the raw M/D/YY string.
    out["date_iso"] = parsed_date.dt.strftime("%Y-%m-%d")
    out["timestamp"] = out["date_iso"] + "T" + out["Time hh:mm:ss"].astype(str)
    out = out.astype(object).where(out.notna(), None)
    return out.to_dict("records")


def connect_collection():
    """Connect to the MongoDB collection using credentials from .env."""
    import pymongo
    from dotenv import load_dotenv

    load_dotenv()
    host = os.getenv("MONGODB_URI")
    user = os.getenv("MONGO_USER")
    password = os.getenv("MONGO_PASS")
    if not all([host, user, password]):
        raise SystemExit(
            "MongoDB credentials are missing. Set MONGODB_URI, MONGO_USER and "
            "MONGO_PASS in your .env file, or run with --skip-db."
        )

    url = f"mongodb+srv://{user}:{password}@{host}/?retryWrites=true&w=majority"
    print(f"Connecting to MongoDB at {host} as {user}")
    try:
        client = pymongo.MongoClient(url, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
    except Exception as e:
        raise SystemExit(f"MongoDB connection error: {e}")
    return client["water_quality_data"]["asv_1"]


def load_into_collection(collection, records):
    """Replace the collection's contents with records."""
    collection.delete_many({})
    if records:
        collection.insert_many(records)
    return collection.count_documents({})


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skip-db", action="store_true",
                        help="only write data/cleaned.csv; do not touch MongoDB")
    args = parser.parse_args()

    df = load_source_csvs()
    df_clean, report = clean(df)

    print("=== Cleaning Report ===")
    print(f"Total rows originally:          {report['total']}")
    print(f"Rows removed as outliers:       {report['outliers_removed']}")
    print(f"Rows removed for missing data:  {report['missing_removed']}")
    print(f"Rows remaining after cleaning:  {report['remaining']}")

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    df_clean.to_csv(OUTPUT_PATH, index=False)
    print(f"Cleaned data saved to {OUTPUT_PATH}")

    if args.skip_db:
        return

    collection = connect_collection()
    count = load_into_collection(collection, to_records(df_clean))
    print("Total documents in collection:", count)


if __name__ == "__main__":
    main()
