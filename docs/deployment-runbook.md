# Deployment runbook

## Control plane

1. Configure a real domain and DNS, PostgreSQL password, private GPU-node secret directory, SSH identity and known-hosts file, and an administrator email/password in a private environment file based on `.env.example`.
2. On a CPU host with Docker Compose, run `docker compose --env-file .env -f infrastructure/docker/control-plane.compose.yml up -d --build` from the repository root.
3. Run `docker compose --env-file .env -f infrastructure/docker/control-plane.compose.yml exec -e ADMIN_EMAIL -e ADMIN_PASSWORD backend python -m app.core.create_admin` after exporting the two administrator values into the calling environment. The command refuses to modify an existing account.
4. Store database backups and follow the [isolated recovery procedure](../infrastructure/backups/README.md) before accepting customer data. `python3 scripts/check-restore.py` checks the database format with disposable fixtures; it does not validate the real encrypted backup destination.

## GPU node

1. Select an Ubuntu 24.04 GPU host and review exact driver, Docker, Toolkit and CUDA probe versions for its hardware. Use `infrastructure/ansible/playbooks/prepare-server.yml` with those versions, a private WireGuard configuration, approved SSH CIDR and explicit firewall confirmation. It installs the host runtime and probes the GPU from a reviewed CUDA container.
2. Choose the model and GPU together, review model license, context length and VRAM, and select reviewed image digests. Put real values in a private `.env` based on `infrastructure/gpu-node/.env.example`.
3. Prepare `/srv/models/huggingface`, `/srv/cache/vllm` and `/srv/data` on persistent storage. Plan backups for `/srv/data/litellm-postgres` and Caddy data.
4. Put each node's private environment file at `<GPU_NODE_SECRET_HOST_DIR>/<node UUID>.env` on the management host. It must match the node's WireGuard IP, API domain and selected model. Populate the reviewed image digests and gateway secrets. The worker copies this file to the node with mode `0600`.
5. Register the node and plan its `customer-model` deployment in the internal admin panel. Start the job with administrator confirmation. The worker runs `deploy-gpu-node.yml` over WireGuard, starts Compose (monitoring is opt-in), and verifies an inference response through LiteLLM and public HTTPS authentication before marking it running.
6. A customer can then create bounded virtual keys in their portal. The public Caddy endpoint passes only `/v1/*` requests. The control plane stores only key hashes and returns each secret once.
7. Prometheus, Grafana and the LiteLLM management port bind only to the node's WireGuard IP. Keep the host firewall and provider firewall restricted accordingly. Run encrypted PostgreSQL backups for the control plane and each gateway, copy them off-host, and verify restores.

The GPU node requires a real GPU provider, DNS name, model selection, driver compatibility check, image digests, private network design and credentials before it can run. No Kubernetes or GPU marketplace is included.
