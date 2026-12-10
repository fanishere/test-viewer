import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import app.config as config
import app.main as main


def test_startup_fails_fast_when_db_unreachable(monkeypatch):
    monkeypatch.setenv("POSTGRES_URL", "postgresql://test_viewer:***@localhost:5999/test_viewer")
    monkeypatch.setenv("POOL_OPEN_TIMEOUT", "1")
    config.get_settings.cache_clear()
    try:
        with pytest.raises(OperationalError):
            with TestClient(main.app):
                pass
    finally:
        config.get_settings.cache_clear()
