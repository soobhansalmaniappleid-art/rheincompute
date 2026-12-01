# Architecture

The [product expansion](../specs/master-product-expansion.md) extends this modular monolith. `gpu_nodes` remains the central Registry, with optional providers only for customer-owned/provided hardware. Registered capacity, administrative lifecycle, agent contact, reported hardware and inference health are separate facts. Scoped events and bounded seven-day telemetry support operational node pages without another monitoring database.

See [`../specs/product-platform.md`](../specs/product-platform.md), [`../specs/gpu-infrastructure.md`](../specs/gpu-infrastructure.md), and [`../architecture.md`](../architecture.md).

The public/control plane is Next.js → FastAPI → PostgreSQL. The job worker claims database jobs and uses restricted SSH over WireGuard to run Ansible on a dedicated customer GPU host. Customer inference traffic is HTTPS → Caddy → LiteLLM → vLLM → NVIDIA GPU. Gateway state lives in its private PostgreSQL; model/cache and service data remain persistent on the GPU host. The control plane imports usage and health via private addresses. Customer data is filtered by organization membership in backend queries.
