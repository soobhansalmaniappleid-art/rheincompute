# RheinCompute

**An open-source AI platform for agencies and teams that run AI features for several clients.**
One OpenAI-compatible API with a project per client, prepaid usage billing, a customer portal and an
operator console — plus a control plane for dedicated GPU servers when a client needs one.

> **Status:** early-stage, built and maintained by one developer. It runs in production at
> rheincompute.de, but has no paying customers yet and has not been tested on a real GPU node.
> Issues and pull requests are welcome; responses are best effort.

Hosted version: [rheincompute.de](https://rheincompute.de) · Clickable demo with sample data:
[rheincompute.de/demo](https://rheincompute.de/demo) · License: [AGPL-3.0](LICENSE)

## What it does

- **Hosted AI API** — `/ai/v1/chat/completions`, `/ai/v1/embeddings` and `/ai/v1/models`, compatible
  with the OpenAI SDKs, forwarding to inference providers you configure (any OpenAI-compatible
  endpoint). Prompts and outputs are never stored; only token counts, timing and price.
- **A project per client** — own keys, monthly budget and rate limit per project; usage per model and
  per key with CSV export for your invoices; a printable data-processing overview (where requests
  go, which providers process them, what is stored) generated from configuration.
- **Prepaid credit** — bank transfer or Stripe top-ups, an append-only ledger, per-token settlement
  and per-second GPU metering with automatic stop when credit runs out.
- **Operator console** — providers with encrypted API keys and a live connection test, models with
  sourced cost and customer price, margin per organization, customers, leads, support, audit log.
- **GPU control plane** — register dedicated GPU nodes, deploy vLLM + LiteLLM with Ansible, read-only
  node agents for telemetry, self-service GPU instances fulfilled by an operator.
- **Portal in English and German**, email verification, password reset, invoices with VAT fields.

Honest limits: GPU provisioning at providers is manual (no automatic provider API connector yet);
legal texts (Impressum, AGB, AVV) are not included and must be your own.

## Stack

Next.js 16 (App Router, TypeScript) · FastAPI + SQLAlchemy 2 + Alembic · PostgreSQL ·
a PostgreSQL-backed worker · Caddy · Docker Compose · Ansible, vLLM and LiteLLM on GPU nodes.

```
frontend/         public site, customer portal and admin console
backend/          API, worker, data model and migrations
infrastructure/   Docker Compose, Caddy, GPU-node stack, Ansible, backups
scripts/          checks, packaging and deployment helpers
docs/             architecture, runbooks and product notes
```

## Run it locally

Requirements: Python 3.11+, Node.js 22, Docker with Compose. The full walkthrough is in
[docs/runbooks/local-development.md](docs/runbooks/local-development.md); in short:

```sh
# 1. PostgreSQL
# Create .env with DEV_POSTGRES_PASSWORD, DEV_POSTGRES_PORT and the matching
# DATABASE_URL=postgresql+psycopg://rheincompute:<password>@127.0.0.1:<port>/rheincompute
docker compose --env-file .env -f infrastructure/docker/development.compose.yml up -d

# 2. Backend
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head
SESSION_COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --port 8001

# 3. Frontend (second terminal)
cd frontend && npm ci && BACKEND_INTERNAL_URL=http://127.0.0.1:8001 npm run dev -- -p 3001
```

Checks: `python3 scripts/check-backend.py` (migrations and tests against a disposable database),
`npm test` and `npm run build` in `frontend/`.

## Deploy to production

Use `infrastructure/docker/control-plane-small.compose.yml` behind Caddy on a small VM (2 GB RAM is
enough for the control plane). See [docs/deployment-runbook.md](docs/deployment-runbook.md),
[backups](docs/runbooks/backup-and-restore.md) and the [hosted AI API runbook](docs/runbooks/hosted-ai-api.md).

## Hosting, setup and support

The software is free. If you would rather not run it yourself:

- **Hosted** — the same software on [rheincompute.de](https://rheincompute.de), run from Frankfurt.
- **Setup** — installation on your own server or cloud at a fixed price agreed in advance.
- **Support plans** — updates and a guaranteed response time for self-hosters.

Ask through [rheincompute.de/request-quote](https://rheincompute.de/request-quote) or
rheincompute@gmail.com.

## License

[GNU Affero General Public License v3.0](LICENSE). You may use, change and self-host it. If you offer
a modified version to others over a network, you must publish your changes under the same license,
and keep a link to the source in your deployment (`frontend/lib/site.ts`).

Contributions: see [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: see [SECURITY.md](SECURITY.md).
