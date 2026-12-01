# Security boundaries

Browser access uses expiring HttpOnly sessions, same-origin proxy checks, bounded request bodies and the existing JSON/CSRF marker. Backend roles and organization membership filter customer nodes, metrics, events, safe task logs and audit records. Admin aliases require staff access even for a customer who owns the node.

Agent telemetry is a separate machine boundary: hashed ten-minute registration tokens, retry-stable exchange for revocable node credentials, TLS, bounded messages, timestamp/sample-ID replay checks, rate limits and tenant-scoped ingestion. CSRF exceptions enumerate only implemented machine paths; cookies do not grant machine access. Reports are not hardware attestation or inference-health proof. The protected local journal/cache survives disconnection, with explicit retention/capacity-loss reporting. No agent command execution channel is implemented.

Infrastructure jobs use private reviewed configuration, predefined Ansible actions, known-host SSH and WireGuard. There is no arbitrary customer/LLM shell execution. Maintenance gates new jobs without stopping the model. Retirement requires stopped/verified services and revoked agent access; historical inventory cannot silently change tenant identity. Independent approval policies and remediation remain planned.

Provider credentials are encrypted; API and machine secrets are hashed where appropriate and shown once. Safe logs omit raw module output. Future Blueprints must use secret references. Never commit private configuration, passwords, encryption keys or SSH/VPN material.

Only Caddy publishes web ports. Databases, vLLM and management/metrics services remain private. Local tests cover roles, tenancy, authentication, safe errors and worker locking. Actual NVIDIA/network/TLS acceptance, account recovery/invitations, wider security review and encrypted off-host archive/key recovery remain release checks.
