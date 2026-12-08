import os
import sys

import mongomock
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "api"))
sys.path.insert(0, os.path.join(ROOT, "main"))

import main as pipeline  # noqa: E402
from app import create_app  # noqa: E402


@pytest.fixture(scope="session")
def cleaned():
    df = pipeline.load_source_csvs(os.path.join(ROOT, "data", "source_data"))
    return pipeline.clean(df)


@pytest.fixture(scope="session")
def collection(cleaned):
    df_clean, _ = cleaned
    coll = mongomock.MongoClient()["water_quality_data"]["asv_1"]
    pipeline.load_into_collection(coll, pipeline.to_records(df_clean))
    return coll


@pytest.fixture
def client(collection):
    return create_app(collection).test_client()
