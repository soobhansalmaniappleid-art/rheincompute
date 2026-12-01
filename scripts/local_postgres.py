"""Disposable loopback PostgreSQL for software checks; never uses a project database."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import time
from urllib.parse import quote
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@contextmanager
def postgres():
    name, password, bound_port = "rheincompute-check-" + uuid4().hex[:10], secrets.token_urlsafe(32), port()
    env = dict(os.environ, POSTGRES_PASSWORD=password)
    subprocess.run(["docker", "run", "--name", name, "--log-driver", "none", "--tmpfs",
        "/var/lib/postgresql/data:rw,size=256m", "-e", "POSTGRES_PASSWORD",
        "-e", "POSTGRES_DB=rheincompute_test", "-p", f"127.0.0.1:{bound_port}:5432",
        "-d", "postgres:17.6-alpine"], env=env, check=True, stdout=subprocess.DEVNULL)
    try:
        for _ in range(60):
            ready = subprocess.run(["docker", "exec", name, "pg_isready", "-U", "postgres", "-d", "rheincompute_test"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if ready.returncode == 0:
                break
            time.sleep(.5)
        else:
            raise RuntimeError("Disposable PostgreSQL did not become ready")
        url = f"postgresql+psycopg://postgres:{quote(password)}@127.0.0.1:{bound_port}/rheincompute_test"
        env.update(DATABASE_URL=url, TEST_DATABASE_URL=url, RHEINCOMPUTE_CHECK_CONTAINER=name)
        yield env
    finally:
        subprocess.run(["docker", "rm", "-f", "-v", name], stdout=subprocess.DEVNULL, check=True)
