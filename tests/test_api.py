def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_dates_are_iso_and_sorted(client):
    dates = client.get("/api/dates").get_json()["dates"]
    assert dates == ["2021-10-21", "2021-12-16", "2022-10-07", "2022-11-16"]


def test_single_date_accepts_both_formats(client):
    a = client.get("/api/observations?date=10/7/22").get_json()
    b = client.get("/api/observations?date=10/07/22").get_json()
    c = client.get("/api/observations?date=2022-10-07").get_json()
    assert a["count"] == b["count"] == c["count"] > 0
    assert all(item["date"] == "10/7/22" for item in a["items"])


def test_date_range(client, collection):
    total = collection.count_documents({})
    r = client.get("/api/observations?date_start=2022-01-01&date_end=2022-12-31").get_json()
    expected = collection.count_documents({"date_iso": {"$regex": "^2022"}})
    assert 0 < r["count"] == expected < total
    everything = client.get("/api/observations?date_start=2021-01-01&date_end=2022-12-31").get_json()
    assert everything["count"] == total


def test_bad_date_is_400(client):
    assert client.get("/api/observations?date=not-a-date").status_code == 400


def test_numeric_filter_and_pagination(client):
    r = client.get("/api/observations?min_temp=30&limit=5&skip=0").get_json()
    assert r["returned"] == len(r["items"]) <= 5
    assert all(item["temperature"] >= 30 for item in r["items"])
    assert client.get("/api/observations?limit=0").status_code == 400
    assert client.get("/api/observations?min_temp=abc").status_code == 400


def test_stats(client, collection):
    s = client.get("/api/stats").get_json()
    assert set(s) == {"temperature", "salinity", "odo"}
    assert s["temperature"]["count"] == collection.count_documents({})
    assert s["temperature"]["min"] <= s["temperature"]["percentiles"]["50"] <= s["temperature"]["max"]


def test_stats_rejects_unknown_field(client):
    assert client.get("/api/stats?fields=$where").status_code == 400


def test_outliers_zscore_and_iqr(client):
    z = client.get("/api/outliers?field=temperature&method=zscore&k=2").get_json()
    assert all(abs(o["z_score"]) > 2 for o in z["outliers"])
    i = client.get("/api/outliers?field=salinity&method=iqr&k=1.5").get_json()
    s = i["statistics"]
    assert all(o["salinity"] < s["lower_bound"] or o["salinity"] > s["upper_bound"] for o in i["outliers"])


def test_outliers_validation(client):
    assert client.get("/api/outliers").status_code == 400
    assert client.get("/api/outliers?field=Batt Volts").status_code == 400
    assert client.get("/api/outliers?field=temperature&method=foo").status_code == 400
