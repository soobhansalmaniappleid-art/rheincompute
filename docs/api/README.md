# API contracts

Generated OpenAPI is served at `/api/openapi.json`, with interactive docs at `/api/docs`. Browser clients use `/api/v1` through the same-origin proxy. These contracts come from registered FastAPI routes rather than a duplicated static schema.

Customer Registry paths include `/customer/nodes`, `/nodes/{id}`, `/metrics`, `/events`, `/logs` and `/audit`. Admin inventory uses `/admin/infrastructure/nodes`, `/admin/nodes/{id}` and a confirmed `/lifecycle` action. Lists/events are bounded and paginated. Metrics include the requested window, source, sample limit and truncation. Tenant checks protect all customer paths; admin aliases require staff access.

Agent APIs: an admin issues `/admin/nodes/{id}/agent-enrollments`; the machine exchanges it at `/agent/enroll`, then calls `/agent/heartbeat` or `/agent/telemetry` with its node-scoped bearer credential. Batches include UUID sample IDs, observation timestamps, bounded typed discovery and explicit loss counters. Legacy `/agents/telemetry` is retained. See [protocol limits](../runbooks/node-agents.md). Command polling/results are unsupported currently.

Registration JSON contains `registration_id` (UUID) and `agent_version` (semantic version). Batch JSON contains `agent_version`, typed `inventory`, `dropped_samples` and at most ten `samples`; each sample has `sample_id`, timezone-aware `observed_at`, nullable host readings and a bounded GPU list. A successful batch returns `accepted_sample_ids` and `heartbeat_accepted`. Never discard local samples on a network error or an unrecognized acknowledgement. The protocol accepts observations within seven days and at most two minutes in the future; legacy single samples retain their tighter window.

Existing auth, quotes, service packages, deployments/jobs, API keys, usage, billing and support remain compatible. Planned Blueprint/Cost/Policy routes are not represented as operational APIs.
