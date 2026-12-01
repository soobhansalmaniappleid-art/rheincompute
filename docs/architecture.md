# RheinCompute architecture

The management server and customer GPU servers are separate trust boundaries. The management server contains the public Next.js site, FastAPI control plane and PostgreSQL. Each customer gets a dedicated GPU server with vLLM, LiteLLM, its own PostgreSQL database and Caddy TLS endpoint. GPU and gateway ports are never published directly.

The public quote form persists leads. Registration creates a user and company membership. Customer queries are filtered by membership; admin routes require an administrator account. Sessions use hashed random tokens in PostgreSQL and HttpOnly cookies. Admin mutations create audit records.

The admin creates deployment plans and explicitly starts deployment jobs. A worker claims jobs from PostgreSQL, runs Ansible over the node's private WireGuard address, starts the dedicated Compose stack, then sends a real inference request through LiteLLM before marking the deployment running. It polls private Prometheus and gateway endpoints, imports LiteLLM spend logs, and creates incidents when a gateway becomes unreachable. Customers can create bounded virtual keys for verified deployments; the secret is returned once and only its hash is retained by the control plane.

Actual provider invoice charges are recorded separately from LiteLLM's estimated USD spend. A customer contract records the monthly managed-service fee, term and support scope. An invoice draft requires a contract covering the full calendar month, calculates the managed fee from that contract, and sums recorded provider charge lines. Storage, network, setup and described additional charges are entered separately. Issuing an invoice refreshes the provider total from the ledger. A provider API connector needs the chosen provider and its authenticated billing interface; no provider invoice is invented.

No GPU performance, EU residency, zero-retention, SLA or compliance claim is implied by the code alone. These depend on the selected provider, deployment settings, logs, backups and contract.
