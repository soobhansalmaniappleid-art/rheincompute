# Private GPU-node automation

The initial supported GPU host is Ubuntu 24.04 x86_64 with Docker's iptables firewall backend. Provider acquisition remains manual. Bootstrap a restricted private SSH/WireGuard path before submitting preparation from Admin; the worker does not connect to an arbitrary public host.

## Reviewed host preparation

Copy `inventory/host-preparation.example.json` to the private node-secret directory as `<node-id>.host.json`. Replace every version/image placeholder with values reviewed for the actual provider, GPU and driver. Set the private WireGuard file path inside that directory; keep its permissions at 0600. These files must not be committed.

The worker reads that JSON and uses the registered node's WireGuard IP. To run manually from this directory:

```sh
ansible-playbook -i /private/inventory.ini playbooks/prepare-server.yml --extra-vars @/private/node.host.json -e wireguard_ip=10.0.0.10
```

All Docker, containerd, Buildx, Compose and NVIDIA Toolkit package versions are explicit. Driver installation is opt-in: set `install_nvidia_driver=true` with a versioned `nvidia_driver_package`. Existing provider drivers are retained by default and verified with host `nvidia-smi` and the reviewed CUDA container probe. The playbook refuses unsupported platforms and missing NVIDIA PCI hardware.

Existing UFW rules outside the managed allowlist require manual review; the automation does not reset unknown host firewall policy. Published management ports also receive a dedicated Docker access chain scoped to the original WireGuard destination and manager address. Docker restarts reapply that policy through systemd. Native nftables-only Docker installations fail this precondition and need a separately reviewed policy. See [Docker firewall behavior](https://docs.docker.com/engine/network/packet-filtering-firewalls/) and [Docker iptables filtering](https://docs.docker.com/engine/network/firewall-iptables/). Validate the effective provider firewall, host rules and connectivity on real hardware before customer delivery.

## Model deployment and controls

`deploy-gpu-node.yml` uses reusable stack, vLLM, LiteLLM and optional monitoring roles. Individual playbooks can install Docker/Toolkit, apply firewall policy, deploy vLLM/LiteLLM or configure monitoring. `configure-management-vpn.yml` supports the lightweight control-plane peer; it installs no GPU inference service.

Provide a reviewed private node `.env` using `../gpu-node/.env.example`. Image references for GPU components require immutable digests. Compose interpolates all profile definitions, so monitoring image references/passwords must be supplied even when `ENABLE_MONITORING=false`; the monitoring services themselves stay off. Do not modify private configuration during a queued or running job.

The worker passes the recorded context length, GPU allocation, tensor parallelism, memory fraction and model revision as a restricted JSON override set. Persistent model/cache/database paths stay on the host. Confirm that their backing storage survives the provider's restart/recovery procedures; creating directories does not provision durable NVMe storage.

vLLM has outbound network access for model downloads and no published host port. An isolated Docker network alone cannot fetch uncached weights. Strict offline deployments must pre-stage the reviewed weights/cache and apply a reviewed egress restriction after acquisition; verify Hugging Face/CDN access, token handling and the actual data flow before making residency or retention commitments.

Restart recreates the inference container and must pass live inference and public TLS authentication checks. Stop verifies that no vLLM container remains running. The worker marks inference `running` only after health verification.

## Task logs and software checks

The custom callback writes task name, outcome and timestamp only. Arguments, module output, failure text and secrets are excluded. Task events are persisted after each Ansible invocation returns, including timeout/failure paths; lifecycle phases remain visible while a command is running.

From the repository root:

```sh
docker build -t rheincompute-worker:local -f infrastructure/docker/worker.Dockerfile .
python3 scripts/check-ansible.py
```

This checks all playbook syntax, rendered firewall shell syntax and secret-free callback output using harmless localhost tasks. It does not install a driver, change a live firewall or run a GPU model.

The additional `configure-node-agent.yml` playbook installs the read-only collector with a protected private configuration; it does not deploy a model or run remote instructions. See [Node Agent setup](../../docs/runbooks/node-agents.md). Eleven playbooks now pass syntax checks; Linux collector counters and the credential/ingestion path are checked separately from actual GPU installation.
