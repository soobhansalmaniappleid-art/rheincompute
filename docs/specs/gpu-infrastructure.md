# RheinCompute GPU infrastructure specification

## Trust boundaries

The lightweight management server hosts Next.js, FastAPI, PostgreSQL, a job worker, and Caddy. It does not host inference. Each initial customer has a separate GPU server. Management access uses WireGuard and restricted SSH. Customer traffic reaches Caddy over HTTPS, then LiteLLM, then vLLM on a private Docker network. PostgreSQL, vLLM, metrics, and gateway management ports are never exposed publicly.

## GPU host

Use a provider-compatible Ubuntu 24.04 x86_64 image, reviewed NVIDIA driver, Docker Engine, NVIDIA Container Toolkit, SSH, firewall, and WireGuard. Verify `nvidia-smi` on the host and from a reviewed CUDA container. The host does not need a full CUDA toolkit if the runtime image supplies the required userspace libraries. Review image versions and driver compatibility per GPU provider.

## Inference and gateway

vLLM loads a reviewed Qwen, Llama, DeepSeek, or other licensed open-weight model. Model weights and Hugging Face/vLLM caches live on persistent NVMe-backed storage. Choose context length, tensor parallel size, and GPU memory limits from the actual model and hardware; VRAM includes model weights, KV cache, and runtime overhead. LiteLLM provides separate virtual keys, request/token limits, budgets, and usage records backed by its own PostgreSQL database. API keys alone do not isolate customer GPU memory; the first release uses one server per customer.

## Operations

Caddy terminates TLS. Only 80/443 are public for API and certificate issuance; SSH is restricted; LiteLLM administration, Prometheus, Grafana, and GPU metrics are reachable only on the private network. DCGM Exporter, node exporter, vLLM metrics, Prometheus, and Grafana provide health and performance where compatible. The control plane records real telemetry, marks stale or unavailable data accordingly, and raises incidents for failed service probes.

Persistent volumes hold model/cache data, LiteLLM PostgreSQL, and Caddy state. Encrypted database backups must be copied off host and restore-tested. EU processing/storage claims require review of provider location, logs, database, backups, and operator access. A single GPU node has no high availability or guaranteed 99.9% uptime.

## Deployment runbook

Collect model, concurrency, context, throughput, region, and security requirements. Select a non-interruptible compatible GPU and persistent storage. Prepare and verify host runtime and private connectivity. Deploy reviewed immutable images with Docker Compose. Verify private model listing, live chat completion, and public HTTPS authentication before marking the deployment running. Give the customer the API URL, one-time key, model name, documentation, costs, and support scope. Provider invoices are recorded separately from LiteLLM estimated spend.

Source: the user's GPU server and control-plane architecture specification in this conversation, with conflict resolution from `master-implementation.md`.
