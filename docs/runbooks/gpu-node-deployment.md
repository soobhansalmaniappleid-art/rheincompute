# GPU-node deployment acceptance

Follow the executable [deployment runbook](../deployment-runbook.md) and [Ansible procedures](../../infrastructure/ansible/README.md). Each initial customer uses a dedicated compatible GPU host, reviewed OS/driver/runtime/image versions, persistent storage, approved private access and a real API domain.

Register actual ownership and inventory. Maintenance blocks new prepare/deploy/restart jobs; stop is a separately authorized operation. Lifecycle and agent contact never replace host `nvidia-smi`, container GPU access, model loading or live inference.

Acceptance evidence must include host/container GPU probes, model revision/license, a real LiteLLM chat response, public HTTPS rejection without a valid key, private internal ports, persistent data after restart and customer endpoint visibility. No customer NVIDIA deployment has yet been verified.
