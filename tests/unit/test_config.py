import pytest
from core.config import Settings


def test_workers_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WORKERS", raising=False)
    settings = Settings(PROJECT_NAME="test", VERSION="0.0.0", DEBUG=True, PORT=8001, HOSTNAME="localhost")
    assert settings.WORKERS == 1


def test_workers_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WORKERS", "4")
    settings = Settings(PROJECT_NAME="test", VERSION="0.0.0", DEBUG=True, PORT=8001, HOSTNAME="localhost")
    assert settings.WORKERS == 4


def test_graceful_shutdown_timeout_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GRACEFUL_SHUTDOWN_TIMEOUT", raising=False)
    settings = Settings(PROJECT_NAME="test", VERSION="0.0.0", DEBUG=True, PORT=8001, HOSTNAME="localhost")
    assert settings.GRACEFUL_SHUTDOWN_TIMEOUT == 30
