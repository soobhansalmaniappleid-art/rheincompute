# Local development and verification

Prerequisites: Python 3.11 or 3.12, Node.js 22, Docker Engine with Compose, and an available loopback port. Never reuse production credentials.

1. Create a private local `.env` with `DEV_POSTGRES_PASSWORD`, `DEV_POSTGRES_PORT`, and a matching `DATABASE_URL=postgresql+psycopg://rheincompute:<password>@127.0.0.1:<port>/rheincompute`.
2. Start PostgreSQL: `docker compose --env-file .env -f infrastructure/docker/development.compose.yml up -d`.
3. In `backend/`, create a virtual environment, install `requirements-dev.txt`, export `DATABASE_URL`, and run `alembic upgrade head`.
4. In `backend/`, run `uvicorn app.main:app --host 127.0.0.1 --port 8001`.
5. In `frontend/`, run `npm ci` and `BACKEND_INTERNAL_URL=http://127.0.0.1:8001 npm run dev -- -p 3001`.
6. Visit `http://127.0.0.1:3001`. The FastAPI OpenAPI document is available at `http://127.0.0.1:8001/api/openapi.json` during local development.
7. For database-backed tests, create a separate database ending in `_test` and set both `DATABASE_URL` and `TEST_DATABASE_URL` to it before running `pytest -q`. The tests roll back their changes.

The browser login cookie is Secure by default and requires HTTPS. For loopback-only login testing, set `SESSION_COOKIE_SECURE=false` in the local backend environment. Never use this setting in production.

The production Docker image uses Next.js standalone output. Local `npm run dev` is for development; the production container runs `.next/standalone/server.js`.

Frontend interaction tests run with `npm test` in `frontend/`; they use Vitest, React Testing Library and jsdom with controlled API responses. Run `npm run build` separately to check the production build and TypeScript.

On a disk-constrained development machine, `RHEINCOMPUTE_BUILD_CACHE=0 npm run build` disables the optional persistent build cache while retaining the complete production build.

Use `python3 scripts/check-backend.py` from the repository root for disposable PostgreSQL migration/API/worker checks, including the latest downgrade/upgrade. `python3 scripts/check-stack.py` uses the built frontend and disposable services for HTTP integration checks. Some macOS installations provide `docker-compose` instead of the `docker compose` CLI plugin; use the installed equivalent for local Compose commands. GPU-host automation explicitly installs the reviewed Compose plugin.

`python3 scripts/check-restore.py` verifies an actual dump/restore between isolated PostgreSQL containers, including invoice snapshots and schema. It does not read a project database or production archive. See [manual billing](billing.md) for financial workflows and limits.

Read [Node Agent setup](node-agents.md) for read-only telemetry enrollment and install checks. Customer/admin Command Center pages use `/api/v1/customer/command-center` and `/api/v1/admin/command-center`. Admin → Service packages controls the published pricing catalog; no packages are seeded into production. The customer Playground requires a real running deployment and its virtual API key.
