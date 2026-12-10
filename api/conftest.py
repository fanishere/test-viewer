# Makes the app package importable under bare `pytest` from api/
# (python -m pytest already puts the CWD on sys.path).

import pytest
from fastapi.testclient import TestClient

import app.main as main


@pytest.fixture()
def client():
    """App client whose lifespan opens the engine from POSTGRES_URL
    (dockerized Postgres on :5500, per README)."""
    with TestClient(main.app) as c:
        yield c
