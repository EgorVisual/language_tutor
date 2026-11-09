import os
import sys
import time
import signal
import socket
from pathlib import Path
import subprocess
import urllib.request

from core import database
from main import app
import pytest
from fastapi.testclient import TestClient


APP_DIR = Path(__file__).resolve().parents[2] / "app"


def test_lifespan_shutdown_disposes_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    disposed: list[bool] = []
    monkeypatch.setattr(database.engine, "dispose", lambda: disposed.append(True))
    with TestClient(app):
        pass
    assert disposed == [True]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_until_healthy(port: int, proc: subprocess.Popen[str], timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    url = f"http://127.0.0.1:{port}/healthz"
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            output = proc.stdout.read() if proc.stdout is not None else ""
            raise RuntimeError(f"server exited early with code {proc.returncode}: {output}")
        try:
            with urllib.request.urlopen(url, timeout=1.0) as response:  # noqa: S310
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError("server did not respond to /healthz within timeout")


def test_graceful_shutdown_on_sigterm() -> None:
    port = _free_port()
    env = os.environ.copy()
    env.update(
        {
            "PROJECT_NAME": "test",
            "VERSION": "0.0.0",
            "DEBUG": "false",
            "PORT": str(port),
            "HOSTNAME": "127.0.0.1",
            "WORKERS": "1",
            "GRACEFUL_SHUTDOWN_TIMEOUT": "30",
        }
    )
    proc = subprocess.Popen(  # noqa: S603
        [sys.executable, "main.py"],
        cwd=str(APP_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        _wait_until_healthy(port, proc)
        proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=40)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            pytest.fail("server did not shut down gracefully within the timeout")
        output = proc.stdout.read() if proc.stdout is not None else ""
        assert "Application shutdown complete" in output
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
