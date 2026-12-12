from pathlib import Path

import psycopg
import pytest

from lucent.store import URL, Store


@pytest.fixture
def store():
    """The real store, in a schema of its own in the demo's Postgres. Skipped if it is not running."""
    with_schema = f"{URL}?options=-csearch_path%3Dlucent_test"
    if not Store().ready():
        pytest.skip("needs docker compose up -d")
    with psycopg.connect(URL, autocommit=True) as db:
        db.execute("drop schema if exists lucent_test cascade")
        db.execute("create schema lucent_test")
        with psycopg.connect(with_schema) as inside:
            inside.execute((Path(__file__).parent.parent / "db/schema.sql").read_text())
        yield Store(with_schema)
        db.execute("drop schema lucent_test cascade")
