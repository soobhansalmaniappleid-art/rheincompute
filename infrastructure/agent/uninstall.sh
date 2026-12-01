#!/usr/bin/env bash
set -euo pipefail
if [[ "$(id -u)" != "0" ]]; then
  printf 'Run on the reviewed node as root.\n' >&2
  exit 1
fi
if [[ "${AGENT_CREDENTIAL_REVOKED:-}" != "1" ]]; then
  printf 'Revoke agent access in the Control Plane, then set AGENT_CREDENTIAL_REVOKED=1.\n' >&2
  exit 1
fi
systemctl stop rheincompute-agent.service
systemctl disable rheincompute-agent.service
rm -f /etc/systemd/system/rheincompute-agent.service /usr/local/bin/rheincompute-agent
rm -rf /usr/local/lib/rheincompute-agent
systemctl daemon-reload
printf 'Agent removed. Protected configuration and unacknowledged telemetry in /etc/rheincompute and /var/lib/rheincompute-agent are preserved for reviewed recovery/removal.\n'
