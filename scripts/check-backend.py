"""Exercise migrations and tests against an isolated disposable database."""
import subprocess
from local_postgres import ROOT, postgres

with postgres() as env:
    for command in (
        [".venv/bin/alembic", "upgrade", "head"],
        [".venv/bin/alembic", "downgrade", "0010_key_usage_metadata"],
        [".venv/bin/alembic", "upgrade", "head"],
        [".venv/bin/alembic", "check"],
        [".venv/bin/pytest", "-q"],
    ):
        result = subprocess.run(command, cwd=ROOT / "backend", env=env)
        if result.returncode:
            raise SystemExit(result.returncode)
