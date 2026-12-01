"""Browser end-to-end check of the self-service purchase path on a real local stack.

Starts disposable PostgreSQL, FastAPI and the built Next.js server, then runs Playwright.
Requires `npm run build` in frontend/ and `npx playwright install chromium`.
"""
import secrets
import shutil
import subprocess
import tempfile

from local_postgres import ROOT, port, postgres
from local_servers import ready, stop

server = ROOT / "frontend/.next/standalone/server.js"
if not server.is_file():
    raise SystemExit("Run npm run build in frontend/ first")
# Like the Dockerfile: the standalone server does not include client assets, and without
# them the browser never hydrates, so forms would never become interactive.
shutil.copytree(ROOT / "frontend/.next/static", server.parent / ".next/static", dirs_exist_ok=True)

with postgres() as env, tempfile.TemporaryFile(mode="w+") as log:
    env.update(SESSION_COOKIE_SECURE="false", ADMIN_EMAIL="e2e-admin@example.org", ADMIN_PASSWORD=secrets.token_urlsafe(32))
    subprocess.run([".venv/bin/alembic", "upgrade", "head"], cwd=ROOT / "backend", env=env, check=True)
    subprocess.run([".venv/bin/python", "-m", "app.core.create_admin"], cwd=ROOT / "backend", env=env, check=True)
    api_port, web_port = port(), port()
    while web_port == api_port:
        web_port = port()
    backend = subprocess.Popen([".venv/bin/uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
                               cwd=ROOT / "backend", env=env, stdout=log, stderr=log, start_new_session=True)
    frontend = None
    try:
        ready(f"http://127.0.0.1:{api_port}/health", backend)
        frontend = subprocess.Popen(["node", str(server)], cwd=server.parent, stdout=log, stderr=log,
                                    start_new_session=True,
                                    env=dict(env, PORT=str(web_port), HOSTNAME="127.0.0.1", NODE_ENV="production",
                                             BACKEND_INTERNAL_URL=f"http://127.0.0.1:{api_port}"))
        origin = f"http://127.0.0.1:{web_port}"
        ready(origin, frontend)
        result = subprocess.run(["npx", "playwright", "test"], cwd=ROOT / "frontend",
                                env=dict(env, E2E_BASE_URL=origin, BACKEND_DIR=str(ROOT / "backend")))
        if result.returncode:
            log.seek(0)
            print(log.read()[-4000:])
            raise SystemExit(result.returncode)
    finally:
        if frontend:
            stop(frontend)
        stop(backend)
