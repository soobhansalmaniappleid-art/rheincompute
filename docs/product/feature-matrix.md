# Product feature status

| Feature | Status | Evidence / remaining requirement |
| --- | --- | --- |
| Public site, quotes, identity, customer/admin | Implemented and software-tested | Real PostgreSQL/Next.js/FastAPI flows; account recovery/invitations and complete browser review remain |
| Registry and node details | Implemented and software-tested | Customer ownership, optional providers, separate lifecycle, scoped history/metrics/audit and retirement guards |
| Command Center | Implemented and software-tested | Actual registered nodes and freshness labels; overview is limited to 500 nodes |
| Agent telemetry | Implemented, not NVIDIA-host verified | Short-lived registration, heartbeat, retry-stable credentials, basic discovery, replay-safe batches and bounded offline journal tested; individual inference-service discovery and commands remain partial |
| Agent commands | Unsupported currently | No arbitrary or destructive execution channel; allowlisted operations need separate approval/policy work |
| Model deployment and gateway | Implemented, not hardware verified | PostgreSQL worker locking and controlled Ansible/gateway tests; real NVIDIA/public inference remains required |
| Blueprint Studio | Planned | Existing deployment settings are not an immutable portable registry |
| Self-service GPU compute | Implemented, manual fulfilment | Prepaid credit ledger (bank-transfer top-ups, adjustments, per-second usage), admin-enabled organizations, published offers, worker metering and credit stops. Orders wait for an operator until a provider API adapter is verified; Stripe card top-up and Ollama/Open WebUI templates are next |
| Billing | Implemented and software-tested | Actual supplier records, contracts and invoice snapshots; no payment receipt or tax calculation inferred |
| Cost Intelligence and budgets | Planned | No allocation or savings calculation without measured runtime, prices and matching periods |
| Provider Intelligence | Partial | Manual offers and adapter boundary; automatic APIs and verified availability are absent |
| Incidents and operations | Partial | Real probes/incidents and confirmed admin jobs; independent approvals and remediation remain planned |
| Migration, failover, serverless, training | Unsupported execution | Assessment intake is not an execution engine or uptime promise |
| Production readiness | Partial | Local checks/restore pass; live GPU, networking, encrypted off-host recovery and security acceptance remain |

See [the roadmap](roadmap.md) and [implementation evidence](../architecture/implementation-plan.md). A working interface is not hardware verification.
