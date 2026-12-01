# Implementation plan and verified state

## Expansion audit: 2026-11-02

Agent hardening checkpoint: `0016_agent_registration` adds hashed short-lived tokens, idempotent registration, scoped machine credentials, observation-ID deduplication, buffered batches and explicit loss events. Collector 0.2.0 has protected atomic credential state, stable retry identity, basic discovery and a bounded durable local journal. Tests cover lost registration responses, approved replacement enrollment, retry deduplication, conflicting payload rejection, disconnect/restart/ack behavior, expiry and queue limits. Current suite: 41 backend tests and 19 frontend tests. Linux discovery/journal ran without a GPU; real NVIDIA/systemd/network deployment remains unverified.

The highest-priority unfinished Agent work is an authorized read-only diagnostic command/result channel with strict action allowlisting and dedicated service-health evidence. It must not introduce Docker-socket/root-equivalent access or arbitrary shell commands. Privileged actions still require the later independent-approval/policy engine. Blueprint/Cost phases remain planned until these dependencies are addressed.

Registry checkpoint: ownership/optional providers, lifecycle guards, node list/detail/history APIs and connected customer/admin views passed 36 backend tests, 19 frontend tests, migration rollback/re-upgrade, production build and real local HTTP integration. No NVIDIA-host operation is claimed. Its next dependency, short-lived registration and durable offline delivery, is now implemented by the Agent checkpoint above; expansion phase 2 remains partial for commands/service-specific evidence.

The complete 1,513-line [expansion brief](../specs/master-product-expansion.md) is preserved. Existing sessions, tenant access, manual providers, jobs, vLLM/LiteLLM automation, billing, agent telemetry and Command Center remain useful foundations.

Implement the next milestones in the expansion brief's dependency order:

1. Complete Infrastructure Registry ownership, optional providers for customer hardware, separate administrative lifecycle, scoped node-detail/history APIs and customer/admin node detail pages. Preserve the existing inference-service status and financial data. Verify non-destructive lifecycle controls and tenant access.
2. Strengthen Agent enrollment with short-lived one-time tokens, revocable machine credentials and bounded durable telemetry retry; add discovery, version/service reporting, install/upgrade/uninstall guidance. Keep remote actions disabled until an approval/allowlist path is implemented and tested.
3. Complete freshness-aware Command Center detail links and bounded histories; do not imply stale/missing hardware readings are current zero usage.
4. Add immutable Blueprint versions, deterministic compatibility checks and approved deployments through the existing jobs only after the earlier critical dependencies are sound.
5. Add time-aligned cost attribution/budgets, then reviewed provider comparisons; preserve the distinction between recorded estimates, invoices and unavailable evidence.
6. Build incident evidence/timelines and independent approvals before policy remediation or migration. No LLM execution authority.

Each milestone needs migrations, backend authorization, frontend integration, meaningful failure/tenant tests and updated documentation. NVIDIA installation, live provider APIs and actual failover remain hardware/external checks; none is replaced by a simulated success. Current milestone evidence appears below and will be updated after executable verification.

Audited against both [product](../specs/product-platform.md) and [GPU](../specs/gpu-infrastructure.md) specifications and the complete [master implementation brief](../specs/master-implementation.md). Existing useful code is preserved. Work is organized into executable milestones rather than regenerated applications.

| Phase | Implemented and locally verified | Remaining evidence or implementation |
| --- | --- | --- |
| 0. Audit and specifications | Monorepo inspected; source specifications, architecture and technical decisions recorded | Reconcile decisions as milestones change |
| 1. Foundation | Next.js/FastAPI/PostgreSQL; sixteen migrations; fresh upgrade, rollback/re-upgrade and schema checks | Full containerized release startup and real environment configuration |
| 2. Public site | All marketing routes and persisted quote requests; HTTP path through running Next.js/FastAPI/PostgreSQL | Full browser visual/accessibility/localization checks |
| 3. Identity/admin | Sessions, roles, tenant access, lead conversion, member assignment, suspension, providers/offers, node/model registration and connected admin actions | Account recovery/invitations and wider security review |
| 4. GPU preparation | Separate GPU Compose, pinned private configuration, eleven syntax-checked playbooks, safe task callback, rendered firewall shell validation | Actual compatible GPU, driver/container access, WireGuard/firewall, DNS, vLLM/LiteLLM and secured public inference proof; this phase is incomplete |
| 5. Worker | PostgreSQL claims with two-worker concurrency test, state/task logs, bounded linked retries, interrupted-job handling, controlled deployment/action/host-preparation tests | Live hardware timeouts, partial-state reconciliation and recovery |
| 6. Customer portal | Connected tenant-scoped resources, key lifecycle, observed usage, invoices and support; interaction and isolation tests | Real gateway and full browser workflows |
| 7. Monitoring/billing | Health probes, optional samples, incidents, usage import, actual categorized supplier records, contract fees, editable invoice drafts, immutable issued snapshots and customer cost breakdown | Real telemetry/supplier reconciliation, alerts, provider-billed GPU time, invoice delivery and payment reconciliation |
| 8. Release | Forty-one backend tests; nineteen frontend tests; production frontend build; real local HTTP workflow; actual disposable PostgreSQL dump/restore with ownership/snapshot/schema checks | Production HTTPS/network/security review, encrypted off-host archive and secret recovery, actual deployment environment |

Verification commands: `python3 scripts/check-backend.py`, `npm test --prefix frontend`, `RHEINCOMPUTE_BUILD_CACHE=0 npm run build --prefix frontend`, `python3 scripts/check-stack.py`, `python3 scripts/check-restore.py`, and `python3 scripts/check-ansible.py`. The HTTP check starts real local services and stops its own resources afterward; GPU calls are controlled mocks in automated tests. No real GPU deployment, live firewall installation, payments or production availability are claimed.

Next hardware-dependent task: obtain one compatible dedicated GPU host and reviewed domain/private-access/model/image configuration, run the host-preparation and deployment workflow, then record host/container GPU checks, actual chat response and public API authentication. See [deployment runbook](../deployment-runbook.md). Browser review and the real encrypted-backup recovery drill remain independent release checks.

## Control Plane product increment

The latest [product strategy](../specs/control-plane-strategy.md) adds a phased Control Plane direction. Phase-1 software now includes customer/admin multi-node Command Center views, read-only Linux collector, node-scoped expiring/revocable credentials, bounded authenticated telemetry and stale reporting. Collector host counters were read from an actual Linux container; no NVIDIA device or remote systemd installation was available. Credential/telemetry/tenant tests and the running-stack enrollment path passed. The new service catalog, existing-infrastructure intake and customer-key inference playground are connected to real backend records; chat tests explicitly mock the remote model.

The earlier strategy's next feature was the Blueprint registry. The complete expansion brief now takes precedence: finish the Agent diagnostic/authorization dependency before an immutable versioned registry, compatibility checks and reviewed execution. Cost attribution follows measured periods, allocation and reviewed prices. Automatic providers, policy remediation, migration/failover and cloud storage/training/serverless engines remain future work. See [the precise handoff](expansion-handoff.md) and [competitor coverage](competitor-capabilities.md).
