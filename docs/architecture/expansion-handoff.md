# Expansion implementation handoff

The full user attachment is preserved in `docs/specs/master-product-expansion.md`; SHA-256 matches the attachment (`c62d74ebca21c6cb00dc3e20389e6f6b87ecb9f74bc68b82b9ebb40869887371`).

## Implemented milestones

- Audit/plan and all requested documentation entry points; existing working monorepo retained.
- Registry: optional providers for customer-owned/provided hardware, ownership metadata, distinct lifecycle, guarded retirement, scoped node lists/details/history/metrics/audit, customer/admin routes and meaningful tabbed views. Checkpoint commit: `de3b71f`.
- Agent hardening: short-lived registration, revocable node credentials, retry-stable exchange/cache, heartbeat, basic discovery, observation-ID replay protection, buffered batches, explicit telemetry-loss events, bounded durable local journal, protected systemd configuration and fixed-path uninstall script. Agent remains read-only.

Main files: `backend/app/infrastructure/{registry,lifecycle,details}.py`, `backend/app/agents/`, `backend/app/api/{nodes,agent_protocol}.py`, migrations `0015`/`0016`, `frontend/components/nodes/`, node routes, `frontend/components/admin/node-agent-controls.tsx`, `infrastructure/agent/`, its Ansible role and Caddy machine routes. Existing billing/jobs remain integrated.

## Verification

- `PYTHONDONTWRITEBYTECODE=1 python3 scripts/check-backend.py`: fresh migration, rollback/re-upgrade, no schema drift, 41 passing backend tests. One pre-existing Starlette/AnyIO deprecation warning remains.
- `npm test --prefix frontend`: 19 interaction tests.
- `RHEINCOMPUTE_BUILD_CACHE=0 npm run build --prefix frontend`: complete production build, including dynamic node-detail routes.
- `PYTHONDONTWRITEBYTECODE=1 python3 scripts/check-stack.py`: actual Next.js/FastAPI/PostgreSQL quote, catalog, short-lived enrollment, batch telemetry, tenant detail/history, lifecycle and financial workflow.
- `PYTHONDONTWRITEBYTECODE=1 python3 scripts/check-restore.py`: actual disposable PostgreSQL dump/restore through current schema.
- `python3 scripts/check-ansible.py`: eleven playbooks, safe callback and rendered firewall syntax.
- Caddy 2.10.2 configuration validation; `bash -n infrastructure/agent/uninstall.sh`; actual Linux-container discovery/journal smoke check with no GPU and no remote telemetry sent.

Earlier disk-allocation failures were resolved by removing only reproducible project build/bytecode caches. No source, customer data or unrelated containers/volumes were removed. No current test failure is being suppressed.

## Limits and exact next task

Expansion phase 1 is software-implemented; phase 2 remains partial. Implement an authenticated, strictly allowlisted **read-only diagnostic command/result channel**, bounded retries/idempotency and dedicated service-health evidence, with admin/customer visibility and tenant tests. Keep privileged execution disabled until independent approvals/policies exist. Then continue the portable immutable Blueprint registry and deterministic compatibility workflow using existing jobs.

Real customer NVIDIA/systemd installation, live SSH/VPN/TLS/network checks, encrypted off-host recovery and a full browser/accessibility/localization review remain unverified. Blueprint Studio, cost allocation/recommendations/budgets, verified provider connectors, policy remediation and migration/failover are not implemented by these milestones. No production deployment or full product completion is claimed.
