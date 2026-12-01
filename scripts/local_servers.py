"""Start-up helpers for local verification servers."""
import os
import signal
import subprocess
import time
from urllib.error import URLError
from urllib.request import urlopen


def ready(url, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("Local verification server exited before readiness")
        try:
            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError):
            time.sleep(.2)
    raise RuntimeError("Local verification server did not become ready")


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
