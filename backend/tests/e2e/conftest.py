import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from sqlalchemy import delete, text

from app.models import User
from tests.conftest import TestSessionLocal

BACKEND_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"

BACKEND_PORT = 8010
FRONTEND_PORT = 5183
BACKEND_URL = f"http://127.0.0.1:{BACKEND_PORT}"
FRONTEND_URL = f"http://127.0.0.1:{FRONTEND_PORT}"


def _wait_for_port(host: str, port: int, timeout: float = 45) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            if sock.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.5)
    return False


def _kill(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                check=False,
            )
        else:
            proc.terminate()
            proc.wait(timeout=10)
    except Exception:
        proc.kill()


@pytest.fixture(scope="session")
def live_servers():
    """Starts a real backend (uvicorn) and frontend (vite dev) server on
    dedicated ports for the E2E suite, torn down after all E2E tests run."""
    backend_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(BACKEND_PORT),
        ],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not _wait_for_port("127.0.0.1", BACKEND_PORT):
        _kill(backend_proc)
        pytest.fail("Backend server failed to start for E2E tests")

    frontend_env = os.environ.copy()
    frontend_env["VITE_API_BASE_URL"] = BACKEND_URL
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--port", str(FRONTEND_PORT), "--strictPort"],
        cwd=str(FRONTEND_DIR),
        env=frontend_env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if not _wait_for_port("127.0.0.1", FRONTEND_PORT):
        _kill(backend_proc)
        _kill(frontend_proc)
        pytest.fail("Frontend dev server failed to start for E2E tests")
    time.sleep(1)  # let Vite finish its first optimize/compile pass

    yield {"backend": BACKEND_URL, "frontend": FRONTEND_URL}

    _kill(backend_proc)
    _kill(frontend_proc)


@pytest.fixture(scope="session")
def e2e_user_emails():
    """Collects emails registered through the UI during E2E tests so they
    (and their documents, via cascade) can be removed from Neon afterwards."""
    emails: list[str] = []
    yield emails
    if not emails:
        return

    async def _cleanup():
        async with TestSessionLocal() as session:
            await session.execute(delete(User).where(User.email.in_(emails)))
            await session.execute(
                text(
                    "DELETE FROM tags WHERE id NOT IN "
                    "(SELECT DISTINCT tag_id FROM document_tags)"
                )
            )
            await session.commit()

    asyncio.run(_cleanup())
