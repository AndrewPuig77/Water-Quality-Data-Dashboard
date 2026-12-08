"""Flask REST API over the cleaned ASV water quality data in MongoDB."""
import math
import os
from datetime import datetime

import numpy as np
from flask import Flask, jsonify, request

# Numeric fields that /api/stats and /api/outliers may analyze.
NUMERIC_FIELDS = [
    "temperature",
    "salinity",
    "odo",
    "pH",
    "latitude",
    "longitude",
    "Turbid+ NTU",
    "Chl ug/L",
    "ODOsat %",
    "SpCond mS/cm",
    "Depth feet",
]
DEFAULT_STATS_FIELDS = ["temperature", "salinity", "odo"]
OUTLIER_FIELDS = ["temperature", "salinity", "odo", "pH"]
# Context fields returned alongside each outlier.
OUTLIER_CONTEXT = ["date", "timestamp", "latitude", "longitude"]
MAX_LIMIT = 1000


def connect_collection():
    """Connect to the MongoDB collection using credentials from .env."""
    from dotenv import load_dotenv
    from pymongo import MongoClient

    load_dotenv()
    host = os.getenv("MONGODB_URI")
    user = os.getenv("MONGO_USER")
    password = os.getenv("MONGO_PASS")
    if not all([host, user, password]):
        raise SystemExit("ERROR: Missing MongoDB credentials (MONGODB_URI, MONGO_USER, MONGO_PASS).")

    url = f"mongodb+srv://{user}:{password}@{host}/?retryWrites=true&w=majority"
    client = MongoClient(url, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        print("MongoDB connection successful!")
    except Exception as e:
        raise SystemExit(f"MongoDB connection failed: {e}")
    return client["water_quality_data"]["asv_1"]


def parse_date(value):
    """Parse YYYY-MM-DD or M/D/YY (leading zeros optional) to an ISO date string."""
    for fmt in ("%Y-%m-%d", "%m/%d/%y"):
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"invalid date '{value}': use YYYY-MM-DD or MM/DD/YY")


def clean_nan(obj):
    """Replace NaN/inf with None so the result serializes as valid JSON."""
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    if isinstance(obj, dict):
        return {k: clean_nan(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean_nan(item) for item in obj]
    return obj


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def create_app(collection=None):
    app = Flask(__name__)
    if collection is None:
        collection = connect_collection()

    def numeric_docs(field, extra_fields=()):
        """Documents whose field holds a finite number, projected to field + extra_fields."""
        projection = {"_id": 0, field: 1, **{f: 1 for f in extra_fields}}
        cursor = collection.find({field: {"$type": "number"}}, projection)
        return [d for d in cursor if _is_number(d.get(field))]

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"})

    @app.route("/api/fields", methods=["GET"])
    def get_fields():
        return jsonify({"numeric": NUMERIC_FIELDS, "outlier": OUTLIER_FIELDS})

    @app.route("/api/dates", methods=["GET"])
    def get_dates():
        dates = sorted(d for d in collection.distinct("date_iso") if d)
        return jsonify({"dates": dates})

    @app.route("/api/observations", methods=["GET"])
    def get_observations():
        q = {}

        try:
            date = request.args.get("date")
            date_start = request.args.get("date_start")
            date_end = request.args.get("date_end")
            if date:
                q["date_iso"] = parse_date(date)
            elif date_start or date_end:
                q["date_iso"] = {}
                if date_start:
                    q["date_iso"]["$gte"] = parse_date(date_start)
                if date_end:
                    q["date_iso"]["$lte"] = parse_date(date_end)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400

        ranges = [
            ("temperature", "min_temp", "max_temp"),
            ("salinity", "min_sal", "max_sal"),
            ("odo", "min_odo", "max_odo"),
        ]
        try:
            for field, min_arg, max_arg in ranges:
                if request.args.get(min_arg) is not None:
                    q.setdefault(field, {})["$gte"] = float(request.args[min_arg])
                if request.args.get(max_arg) is not None:
                    q.setdefault(field, {})["$lte"] = float(request.args[max_arg])
        except ValueError:
            return jsonify({"error": "min/max numeric parameters must be valid numbers"}), 400

        try:
            limit = int(request.args.get("limit", 100))
            skip = int(request.args.get("skip", 0))
        except ValueError:
            return jsonify({"error": "limit and skip must be integers"}), 400
        if limit <= 0:
            return jsonify({"error": "limit must be > 0"}), 400
        if skip < 0:
            return jsonify({"error": "skip must be >= 0"}), 400
        limit = min(limit, MAX_LIMIT)

        total = collection.count_documents(q)
        cursor = collection.find(q, {"_id": 0}).sort("timestamp", 1).skip(skip).limit(limit)
        items = clean_nan(list(cursor))
        return jsonify({"count": total, "returned": len(items), "items": items})

    @app.route("/api/stats", methods=["GET"])
    def get_stats():
        fields_param = request.args.get("fields", ",".join(DEFAULT_STATS_FIELDS))
        fields = [f.strip() for f in fields_param.split(",") if f.strip()]
        unknown = [f for f in fields if f not in NUMERIC_FIELDS]
        if unknown:
            return jsonify({"error": f"unknown field(s): {', '.join(unknown)}",
                            "allowed": NUMERIC_FIELDS}), 400

        stats = {}
        for field in fields:
            values = np.array([d[field] for d in numeric_docs(field)], dtype=float)
            if values.size == 0:
                stats[field] = {"count": 0, "mean": None, "stddev": None, "min": None,
                                "max": None, "percentiles": {"25": None, "50": None, "75": None}}
                continue
            p25, p50, p75 = np.percentile(values, [25, 50, 75])
            stats[field] = {
                "count": int(values.size),
                "mean": float(values.mean()),
                "stddev": float(values.std(ddof=0)),
                "min": float(values.min()),
                "max": float(values.max()),
                "percentiles": {"25": float(p25), "50": float(p50), "75": float(p75)},
            }
        return jsonify(stats)

    @app.route("/api/outliers", methods=["GET"])
    def get_outliers():
        """Detect outliers with z-score (|z| > k) or IQR (outside Q1 - k*IQR, Q3 + k*IQR)."""
        field = request.args.get("field")
        method = request.args.get("method", "zscore").lower()

        if not field:
            return jsonify({"error": "field parameter is required"}), 400
        if field not in OUTLIER_FIELDS:
            return jsonify({"error": f"field must be one of: {', '.join(OUTLIER_FIELDS)}"}), 400
        if method not in ("zscore", "iqr"):
            return jsonify({"error": "method must be 'zscore' or 'iqr'"}), 400
        try:
            k = float(request.args.get("k", 3.0 if method == "zscore" else 1.5))
        except ValueError:
            return jsonify({"error": "k must be a valid number"}), 400

        context = [f for f in OUTLIER_CONTEXT if f != field]
        docs = numeric_docs(field, context)
        result = {"count": 0, "outliers": [], "method": method, "field": field, "k": k}
        if not docs:
            return jsonify(result)

        values = np.array([d[field] for d in docs], dtype=float)

        if method == "zscore":
            mean, std = float(values.mean()), float(values.std(ddof=0))
            result["statistics"] = {"mean": mean, "stddev": std}
            if std == 0:
                result["message"] = "Standard deviation is zero, no outliers detected"
                return jsonify(result)
            z = (values - mean) / std
            outliers = [{**d, "z_score": float(zi)} for d, zi in zip(docs, z) if abs(zi) > k]
        else:
            q1, q3 = (float(v) for v in np.percentile(values, [25, 75]))
            iqr = q3 - q1
            lower, upper = q1 - k * iqr, q3 + k * iqr
            result["statistics"] = {"q1": q1, "q3": q3, "iqr": iqr,
                                    "lower_bound": lower, "upper_bound": upper}
            outliers = [d for d, v in zip(docs, values) if v < lower or v > upper]

        result["count"] = len(outliers)
        result["outliers"] = clean_nan(outliers)
        return jsonify(result)

    return app


if __name__ == "__main__":
    # Debug mode exposes an interactive debugger; enable only locally via FLASK_DEBUG=1.
    create_app().run(debug=os.getenv("FLASK_DEBUG") == "1")
