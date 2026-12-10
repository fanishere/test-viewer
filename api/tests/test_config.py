import pytest
from pydantic import SecretStr

from app.config import Settings, get_settings


def test_postgres_url_is_secret_str_and_masked():
    url = "postgresql://alice:hunter2@localhost:5500/test_viewer"
    s = Settings(postgres_url=SecretStr(url))
    assert isinstance(s.postgres_url, SecretStr)
    assert s.postgres_url.get_secret_value() == url
    assert "hunter2" not in repr(s)
    assert "hunter2" not in str(s)
    assert "hunter2" not in s.model_dump_json()


def test_postgres_url_is_required():
    # No default: without POSTGRES_URL in the environment or env file,
    # Settings must refuse to construct.
    with pytest.raises(Exception) as exc_info:
        Settings(_env_file=None)
    assert "postgres_url" in str(exc_info.value)


def test_get_settings_reads_repo_env_file():
    # .env at the repo root holds POSTGRES_URL pointing at the local
    # dockerized postgres on host port 5500.
    assert get_settings().postgres_url.get_secret_value().endswith("@localhost:5500/test_viewer")


def test_cors_origins_default_and_parsing():
    url = "postgresql://u:p@localhost:5500/test_viewer"
    assert Settings(postgres_url=SecretStr(url)).cors_origins_list == ["http://localhost:3000"]
    s = Settings(postgres_url=SecretStr(url), cors_origins="http://a.example, http://b.example ,,")
    assert s.cors_origins_list == ["http://a.example", "http://b.example"]
