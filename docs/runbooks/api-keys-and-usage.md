# Customer credentials and observed usage

## Key lifecycle

The portal uses the private LiteLLM management API. Only SHA-256 hashes and metadata are persisted. Secrets are returned once on creation or replacement, never listed and never saved in browser storage. Mutations require sessions, tenant authorization and CSRF checks. Organization row locks serialize key mutations and enforce five active application keys.

Rotation creates a replacement with the original limits and budget, persists its hash as pending, revokes the old key, then returns the new secret. This uses ordinary generate/delete interfaces rather than LiteLLM's licensed native rotation interface. The replacement starts a fresh 30-day per-key budget, disclosed in the confirmation. This is not an organization-wide spending cap. Applications must update their credentials after rotation; no grace period is promised.

Deletion sends `{"keys": ["<hash>"]}` and requires that hash in `deleted_keys`. Timeouts or missing acknowledgement cannot be reported as successful revocation.

If old-key revocation fails, the service attempts to revoke the replacement. If cleanup also fails or the process stops, a pending record remains visible. Revoke it when connectivity returns and have an operator verify the original key before retrying. A timeout does not prove a remote operation failed. Failed persistence immediately after generation triggers a compensating delete; unsuccessful cleanup requires reconciliation against the gateway. PostgreSQL and LiteLLM do not share a distributed transaction.

## Usage

The worker imports paginated `/spend/logs/v2` records privately, deduplicating by node/request ID. Observed metadata can enrich earlier records. Supplied organization identity must match the node's owner. The importer does not persist prompts, responses, raw keys or error text.

Last-used time comes from matching observed key hashes. Missing observations do not prove a key was never used. Latency requires valid start/end timestamps. Error counts use explicit success/failure statuses and include sample counts. A successful empty synchronization means zero requests; an unconnected or malformed response means unavailable telemetry. The portal shows node coverage, synchronization time and staleness. GPU hours cover the current UTC month and are derived from recorded deployment transitions: time spent in `running` or `degraded`, multiplied by the deployment's allocated GPU count. They stay unavailable until a deployment has passed its health check at least once. They measure serving time, not the provider's billed rental time.

The ten-minute overlap window is based on request start time. Late logs outside that window may require operator backfill. Synchronized totals are not a complete billing ledger; provider invoices remain separate.

The Recharts graph groups only the latest 100 synchronized requests by UTC day; that scope is shown beside it. It is not a chart of the full billing period. Shared TanStack Query resource requests receive an AbortSignal, unused query data is removed immediately, and authentication changes clear the query cache. Secrets are mutation results held in page state, never query-cache entries.

## Verification gate

Database-backed tests cover replacement, failure/cleanup, pending recovery, tenant access, deduplication and missing telemetry using a controlled Gateway mock. Before production, validate generate/delete/spend-log contracts against the reviewed LiteLLM image on a real private node.

Run `npm test` in `frontend/` for React interaction tests of the confirmation flow, one-time secret dismissal, failure messages and unavailable-versus-zero usage. These run in jsdom and do not substitute for browser or hardware integration tests.

Primary references: [virtual keys](https://docs.litellm.ai/docs/proxy/virtual_keys), [key-management source](https://github.com/BerriAI/litellm/blob/main/litellm/proxy/management_endpoints/key_management_endpoints.py), [spend logs](https://docs.litellm.ai/docs/proxy/cost_tracking).
