# RheinCompute — project status notes

RheinCompute is a managed AI infrastructure product: a public site, customer portal, internal control plane, and a deployable single-customer GPU-node stack.

## Repository

- `frontend/`: styles live in `frontend/styles/` (tokens, base, layout, components, marketing, portal), imported in cascade order by `app/globals.css`. Next.js, TypeScript, Tailwind, shadcn-style UI primitives, React Hook Form/Zod, TanStack Query, Recharts and English/German portals.
- `backend/`: FastAPI, PostgreSQL data model, sessions, access control, and management API.
- `backend/app/api/admin_*.py`: separate identity, supply, deployment, finance and operations routes backed by domain services.
- `infrastructure/docker/`: CPU control-plane Compose deployment.
- `infrastructure/gpu-node/`: dedicated vLLM, LiteLLM, Caddy and optional private monitoring stack.
- `infrastructure/ansible/`: private GPU-node deployment playbook.
- `docs/`: architecture and deployment boundaries.

## Current behavior

Registration and login create durable accounts and sessions. The quote form validates input and creates a lead visible to admins. Admins can filter requests, record contact history, convert leads and inspect or edit customer organizations. Customers see only their organization's infrastructure, deployments, invoices and support requests. Admins can register organizations, providers, nodes, deployment plans, service contracts, actual provider charge lines, invoice drafts and incidents. Invoice service fees come from the contract covering the billed month. An explicitly confirmed deployment job uses private SSH, Ansible and live inference verification before it can become `running`; lifecycle events are visible in the admin timeline.

Admin can suspend/reactivate customers, edit or disable providers, manage regions, update eligible nodes, select reviewed model revisions and resource parameters, prepare hosts, deploy, stop/restart and explicitly retry failed jobs. Suspensions revoke gateway keys with a durable partial state on failure. Node history prevents unsafe cross-customer reassignment. Job/state/task logs and an audit viewer expose actual recorded progress. Overview separates provider expenses, issued customer charges and service charges. [Manual billing](runbooks/billing.md) now categorizes supplier costs, preserves invoice cost snapshots, supports confirmed draft edits and requires confirmation before issue/void; no payment receipt is inferred.

The app does not invent GPU metrics, usage, API keys, payments, provider prices or uptime. Metrics and usage appear only after a real node and gateway are connected; virtual keys are created in that gateway. Payment collection and provider-specific billing API connectors are not present.

Customer API keys support explicitly confirmed replacement, revocation, creation dates and last observed use. Failed replacements remain visible for recovery. Usage distinguishes unavailable telemetry from a synchronized zero, reports observed latency/error samples and shows synchronization coverage. Recharts visualizes the latest 100 observed requests with that scope labeled. TanStack Query cancels obsolete requests and its cache is cleared on authentication changes. Accessible confirmation dialogs and toast notifications accompany key actions. The overview uses actual contracts and registered GPU estimates. See [key lifecycle and usage](runbooks/api-keys-and-usage.md) for budget, reconciliation and telemetry boundaries.

## Control Plane direction

**One workload. Any infrastructure.** The [phased strategy](specs/control-plane-strategy.md) prioritizes registered multi-node control and real telemetry before portable Blueprints, cost intelligence and policy automation. Customer/admin Command Center pages show tenant-scoped inventory, agent hardware reports, model states and recorded estimates. A dependency-free Linux collector sends authenticated, bounded samples; it is read-only and never executes remote commands. See [Node Agent setup](runbooks/node-agents.md). Linux host counter collection was executed locally without a GPU; NVIDIA/systemd/customer-host validation remains open.

Admin service packages now have draft/publish/archive workflows, bilingual public pricing and immutable request snapshots. The quote form captures customer cloud, on-premise, hybrid, workload and runtime preferences for engineering review. `/docs` and the customer Playground provide an actual gateway-backed chat path using a customer virtual key, never a management master key. Tests use controlled model responses. No catalog prices, savings, training jobs or provider integrations are invented. See [competitor evidence and coverage](architecture/competitor-capabilities.md).

## Before deployment

The complete [expansion brief](specs/master-product-expansion.md) is preserved. The Registry increment adds providerless customer-owned hardware, a separate administrative lifecycle, guarded retirement, dedicated customer/admin node pages and scoped metric/event/log/audit histories. Existing inference status and financial records are preserved. See [feature status](product/feature-matrix.md) and [the expansion roadmap](product/roadmap.md). Registry verification passed 36 backend tests, 19 frontend tests, fifteen migrations, a production build and the running HTTP stack.

Agent 0.2.0 adds ten-minute registration, retry-stable exchange for a protected/revocable machine credential, basic hardware/version discovery, heartbeat and idempotent batched telemetry. A local bounded SQLite journal retries unacknowledged observations across restarts/disconnection; retention/capacity loss is explicitly reported. Current verification: 41 backend tests, 19 frontend tests, sixteen migrations without drift, production frontend build, real HTTP registration/telemetry/tenant flow, disposable restore, Linux discovery/journal check, eleven-playbook validation, Caddy validation and uninstall-script shell syntax. No agent commands, NVIDIA/systemd installation, Blueprint registry, cost recommendation or privileged policy engine is claimed operational.

Supply the real domain and DNS, server access, PostgreSQL and admin secrets, and database backup destination. A GPU deployment additionally needs the provider, GPU model and capacity, model repository/license, API domain, reviewed image digests, private access path and gateway secrets. See `docs/deployment-runbook.md`.


## Specifications and local development

The original implementation brief and the two product specifications are in [`docs/specs/`](specs/). Current decisions and milestone status are in [`docs/architecture/`](architecture/). To run the software locally with PostgreSQL, follow [`docs/runbooks/local-development.md`](runbooks/local-development.md).

Verified locally: sixteen Alembic migrations on PostgreSQL with no schema drift, upgrade/downgrade of the latest migration, forty-one database-backed API/worker tests, nineteen frontend interaction tests and a Next.js production build. The running Next.js/FastAPI/PostgreSQL HTTP check exercises public quotes, oversized-body rejection, lead conversion, published packages, node/agent enrollment, scoped telemetry, categorized costs, draft editing, invoice issue, customer visibility/permissions, OpenAPI and sessions. A real custom-format dump/restore between disposable PostgreSQL servers verifies invoice snapshots, ownership and schema; encrypted off-host recovery remains unverified. Ansible validation covers eleven playbooks, the rendered firewall shell and a real localhost callback check proving secret-free task outcomes. The Control Plane Caddy configuration validates with the dedicated machine-ingestion route. GPU deployment tests use controlled SSH/Ansible/inference mocks; no real GPU deployment or live firewall installation has been performed.

Reproduce checks using `python3 scripts/check-backend.py`, `npm test --prefix frontend`, `npm run build --prefix frontend`, `npm run format:check --prefix frontend`, `npm run i18n:check --prefix frontend`, `python3 scripts/check-stack.py`, `python3 scripts/check-e2e.py` (browser purchase path; needs `npx playwright install chromium` once), and `python3 scripts/check-restore.py`. Ansible image/check commands are in [the automation runbook](../infrastructure/ansible/README.md). See [Admin operations](runbooks/admin-operations.md) for lifecycle, retry, API and security boundaries, and [specification coverage](architecture/spec-coverage.md) for remaining release work.
