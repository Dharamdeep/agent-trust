import pytest

from src import database


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    test_database = tmp_path / "test.db"

    monkeypatch.setattr(
        database,
        "DB_PATH",
        test_database
    )