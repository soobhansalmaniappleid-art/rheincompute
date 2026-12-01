# Read-only Node Agent and Command Center

The collector runs on a reviewed Linux GPU host and pushes hardware samples every 45 seconds to the Control Plane over HTTPS. It cannot fetch commands, execute remote instructions, stop services, change packages or grant infrastructure access. Existing confirmed SSH/Ansible jobs remain separate.

## Enrollment and installation

1. Register the real provider/node and tenant assignment. The hardware may belong to the customer; record its actual source and private access. Registration does not certify model fit.
2. In Admin → GPU nodes or the node's Security and Access section, request agent enrollment with confirmation. Copy its one-time registration token once; it expires in ten minutes. The agent exchanges it for a revocable 90-day node credential. The server stores hashes, not raw registration or machine secrets. Revoke an existing machine credential before registering its replacement. Revocation does not stop inference.
3. Outside the repository, create a private `<node-id>.agent.json` file with mode `0600`:

   ```json
   {
     "control_plane_url": "https://YOUR_REAL_CONTROL_PLANE_DOMAIN",
     "token": "COPY_THE_TEN_MINUTE_REGISTRATION_TOKEN",
     "disk_path": "/srv/data",
     "state_directory": "/var/lib/rheincompute-agent"
   }
   ```

4. Review the node's Ubuntu compatibility, private SSH inventory and outbound HTTPS access. `disk_path` must exist and be readable. Verify that `/usr/bin/nvidia-smi` can run under the restricted `rhein-agent` account; if unavailable, GPU samples remain empty rather than showing zero utilization.
5. Run the dedicated playbook over the approved private connection, targeting one node:

   ```bash
   ansible-playbook -i /private/inventory.ini \
     infrastructure/ansible/playbooks/configure-node-agent.yml \
     --limit CUSTOMER_NODE \
     -e node_agent_config_file=/private/NODE_ID.agent.json
   ```

   It installs the dependency-free Python collector, protected configuration and a restricted systemd service. The service has no Linux capabilities, no new privileges, a read-only system filesystem, bounded CPU/memory and no shell login. Installation/reconfiguration restarts only the agent.
6. Inspect `systemctl status rheincompute-agent` on that node and the customer/admin Command Center. Check observed timestamps, actual device names and sample age against the real host. This installation has not yet been executed on an actual customer NVIDIA server.

## Data and security boundaries

- Production Caddy sends `/api/v1/agent/*` and the retained legacy `/api/v1/agents/telemetry` path to FastAPI. Enrollment requires the short-lived registration bearer; heartbeat/telemetry require the node credential. Browser cookies authorize neither. CSRF exceptions enumerate only the implemented machine POST paths. Unknown command/event routes remain unsupported; there is no command execution channel.
- Requests are bounded to 32 KiB. Batches contain at most ten identified samples. The receiver enforces a ten-second interval, rejects unknown fields and out-of-range timestamps, derives tenant/node from the credential, and deduplicates sample IDs. Reusing an ID with different observed data fails. Buffered samples may arrive out of order within seven days; latest-state queries sort by observation time, never receipt time. Legacy single samples retain their five-minute window.
- The collector requires an HTTPS origin, validates certificates, rejects redirects and disables environment-configured HTTP proxies. It does not print tokens or raw remote errors. Protect the local credential file and system account.
- CPU/network rates are unavailable on the first collection. Network counters aggregate non-loopback interfaces and may double-count virtual paths; they are operational indicators, not billing. Unsupported NVIDIA values remain null/empty. Discovery reads OS, architecture, CPU/RAM/storage, driver version where supported, Docker CLI version and daemon service state. Toolkit presence is unverified installation evidence; CUDA compatibility and individual vLLM/LiteLLM health remain unknown rather than inferred.
- Agent hardware reports are distinct from inference probes. They never set a deployment `running`, overwrite registered hardware specifications or prove public API availability. A report older than three minutes is labeled stale.
- The Command Center is tenant-scoped, refreshes every 45 seconds and shows at most 500 registered nodes. Displayed hourly/monthly prices are recorded estimates, not sampled financial charges.
- Worker housekeeping deletes samples by their observation age after seven days. Enrollment/credential history prevents reassignment of historical nodes to another customer; register a new inventory record instead.

## Durable delivery and rotation (agent 0.2.0)

The protected systemd StateDirectory stores `credential.json`, retry identity and a SQLite telemetry journal; no separate database service is required. Credentials are atomically written with mode `0600`. Registration retries for the same token/registration ID return the same credential during the token's validity, never an extra credential or extended expiry. If a token expires before registration/recovery completes, request a new approved token. New-token configuration is detected; the previous cached credential is retained until the replacement exchange succeeds.

The journal retains unacknowledged samples across process/network failures and removes only server-acknowledged IDs. It sends up to ten samples per 45-second cycle and can include a heartbeat without samples. Payload storage is capped at 32 MiB (plus SQLite overhead), a sample is capped at 20 KiB for transport batching, and observations expire after seven days. Retention/capacity discard is never silently represented as continuous coverage: a persistent loss counter, local log and server-side `telemetry_loss` node event report it. Review those events before using history for analysis. This is bounded operational buffering, not indefinite lossless storage.

The old direct 90-day credential API and single-sample endpoint remain for compatibility. New UI enrollment and the current collector use the short-lived registration/batch protocol. Upgrade the Control Plane schema/Caddy first, then the collector modules and systemd unit. Preserve protected agent state when upgrading.

Backend tests exercise authentication, hashed credentials, body/time/value bounds, tenant visibility, stale data and revocation. A Linux-container check reads actual host counters with no GPU and sends no telemetry. Ansible syntax and Caddy configuration checks do not establish live SSH, TLS/DNS, firewall or NVIDIA compatibility.

Blueprints, cost recommendations, migration, approval policies and auto-remediation are later phases in [the Control Plane strategy](../specs/control-plane-strategy.md).
