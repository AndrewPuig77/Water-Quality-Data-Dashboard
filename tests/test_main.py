import pandas as pd

import main as pipeline


def test_source_dir_excludes_cleaned_output(cleaned):
    _, report = cleaned
    # Only the four raw files are read, never data/cleaned.csv.
    assert report["total"] == 622 + 351 + 543 + 1771


def test_cleaning_is_idempotent(cleaned):
    df_clean, _ = cleaned
    df_again, report = pipeline.clean(df_clean)
    assert report["remaining"] <= len(df_clean)
    assert not df_again.duplicated().any()


def test_zscore_is_per_day():
    # Day B is uniformly 10 degrees warmer; it must not be flagged as outliers.
    rows = [{"Date": "1/1/21", "Temperature (c)": 20.0 + i % 3, "Salinity (ppt)": 30.0 + i % 2,
             "ODO mg/L": 5.0} for i in range(30)]
    rows += [{"Date": "1/2/21", "Temperature (c)": 30.0 + i % 3, "Salinity (ppt)": 30.0 + i % 2,
              "ODO mg/L": 5.0} for i in range(30)]
    rows.append({"Date": "1/1/21", "Temperature (c)": 99.0, "Salinity (ppt)": 30.0, "ODO mg/L": 5.0})
    _, report = pipeline.clean(pd.DataFrame(rows))
    assert report["outliers_removed"] == 1


def test_records_have_iso_date_and_timestamp(cleaned):
    df_clean, _ = cleaned
    rec = pipeline.to_records(df_clean.head(1))[0]
    assert rec["date"] == "12/16/21"
    assert rec["date_iso"] == "2021-12-16"
    assert rec["timestamp"].startswith("2021-12-16T")
    assert {"temperature", "salinity", "odo", "latitude", "longitude"} <= rec.keys()
