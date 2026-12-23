import importlib

import pytest

import memory


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "DB_PATH", tmp_path / "test.db")
    memory.init_db()
    return memory


@pytest.fixture
def client(db):
    from fastapi.testclient import TestClient

    main = importlib.import_module("main")
    with TestClient(main.app) as test_client:
        yield test_client
