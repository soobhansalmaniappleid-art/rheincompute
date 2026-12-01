# Admin operations and verification

## Business records

All routes are under `/api/v1`, including through the Next.js proxy. `/api/docs` and `/api/openapi.json` expose the generated API contract. Existing shorter proxy routes remain compatible.

Admin overview counts actual customers, running nodes/deployments, pending leads, failed deployment jobs and open incidents. Current-period financial cards distinguish recorded provider charges, total issued customer charges, recurring management fees and issued service charges (management, setup and additional service lines). They do not represent cash collection or net profit.

Collection APIs support bounded `limit`/`offset`, search, supported sort fields and applicable status filters. Search uses bound SQL expressions. Customer/provider/node/deployment/incident/audit pages provide corresponding controls; lookup selects request up to 200 records and need search-based selectors before larger installations.

Provider disablement blocks new capacity registration and new offers. Existing nodes remain manageable. Credentials use Fernet encryption, and response schemas return metadata only. Registered regions constrain new node/offer placement.

Node identity/ownership changes are limited to nodes without deployment, usage, financial or automation history. A node with history requires a new registration and an explicit operational migration; ownership is never rewritten onto another customer's historical records. Active jobs block edits. Hardware/key-policy changes require a non-running node and do not retroactively alter existing gateway credentials.

## Suspension

Admin confirms suspension with a reason. An organization lock prevents new access while status becomes `suspending`. Keys are revoked in the real gateway and progress is committed; only confirmed revocation of every key yields `suspended`. A gateway failure leaves a visible partial state and can be retried. Active infrastructure jobs must finish first.

Suspended organizations retain read access, invoices and support; new key creation/rotation and deployment/restart are blocked. GPU capacity is not automatically powered off. Reactivation does not restore revoked keys. Audit entries record the operator and affected organization.

## Deployment jobs

Reviewed model records identify repository/revision, license review reference and context ceiling. These are operator attestations, not an automated license or VRAM compatibility guarantee. Plans validate GPU allocation/tensor parallelism against the registered node and model limits.

PostgreSQL stores deployment jobs and node-action jobs separately; `GET /admin/jobs` merges both into one operational view. This avoids maintaining a duplicate third queue. Workers claim using `FOR UPDATE SKIP LOCKED`; API mutations share organization/node locks. Deploy requests accept a unique `request_id` for idempotency. Confirmed retries retain the original job and permit up to three linked attempts; retry the latest failed attempt.

Deployment states are `pending`, `provisioning`, `preparing`, `deploying`, `health_check`, `running`, `stopping`, `stopped`, `failed`, and `degraded`. Transitions store time and a safe detail message. Host preparation can progress a pending plan through provisioning/preparing back to pending; it does not imply inference exists.

Interrupted operations become verification-required jobs and degraded deployments. They are not automatically replayed. Inspect the node before submitting a reviewed replacement operation. Stop/restart require confirmation, audit entries and post-action verification. A monitoring thread remains available during long deployment commands and skips nodes with active operations.

## Security boundaries and evidence

Administrative mutations and customer key operations use durable per-account rate limits in addition to login attempt limits. Validation errors omit submitted inputs, including provider secrets. Responses include request identifiers. Safe task logs deliberately exclude raw Ansible output.

The Control Plane proxy bounds streamed request bodies to 128 KiB and forwards canonical `/api/v1` paths. Unexpected backend errors return a generic JSON error with a request ID and do not log exception messages that may contain sensitive values.

Run `python3 scripts/check-backend.py`, `npm test --prefix frontend`, and `npm run build --prefix frontend`. After building, `python3 scripts/check-stack.py` starts disposable PostgreSQL, FastAPI and the Next.js production server, exercises quote/admin/session/OpenAPI behavior over HTTP, then removes its own resources. It never uses a project/production database.

Database tests include tenant isolation, partial suspension, encrypted credential storage, node assignment restrictions, model parameters/revisions, bounded retries, interrupted jobs and two concurrent workers claiming one real PostgreSQL job. Full GPU workflow tests mock SSH/Ansible and GPU responses explicitly. The live HTTP stack check is real software integration; GPU drivers, inference, firewall effectiveness, backup restoration and production capacity remain deployment gates.
