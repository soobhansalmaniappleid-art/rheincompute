# RheinCompute Control Plane strategy

Source: the user's product direction supplied on 2026-11-02. This extends the managed-infrastructure specifications; it does not declare unimplemented functionality operational.

Positioning: **One workload. Any infrastructure.** An organization should retain a reason to use RheinCompute when its GPU is rented from another company or belongs to the organization itself. The product joins inventory, deployments, telemetry, costs and recorded operations in one authorized workspace.

## Connected capabilities

1. Universal GPU Control: tenant-scoped multi-node/provider inventory including customer cloud and on-premise environments; actual GPU/VRAM/temperature, CPU/RAM/disk/network, model state and recorded costs. A registered node is not automatically a verified compatible host.
2. GPU Cost Intelligence: derive workload costs, idle periods and price alternatives only from time-aligned telemetry, allocation evidence, reviewed prices and real provider records. Distinguish estimates, invoices and service revenue. Never infer model fit or throughput from VRAM alone.
3. Portable Deployment Blueprint: immutable versioned definitions containing model/revision, GPU/VRAM requirements, concurrency/context, runtime parameters, storage, gateway, network, security and performance acceptance criteria. Validate against a destination before an explicitly approved deployment. Migration and failover are separate operations with potential downtime.
4. Controlled Operations: Observe, Recommend, Approved execution and policy-bounded low-risk auto-remediation. Sensitive execution requires authorization, evidence and audit history. No utilization-triggered shutdown or arbitrary agent command execution.

## Product areas and sequence

- Phase 1: Infrastructure Command Center, multi-node inventory and read-only Node Agent telemetry.
- Phase 2: Deployment Studio with versioned Blueprints and an initial Cost Intelligence view based on measured/recorded data.
- Phase 3: GPU Intelligence and reviewed provider comparisons, including price freshness, hardware/region constraints and explicit uncertainty.
- Phase 4: Operations Center recommendations, approval records and controlled low-risk remediation policies.
- Phase 5: Approved migration and failover automation after real multi-node hardware validation.

Current implementation includes the phase-1 software path, existing guarded operator deployment actions, a customer inference playground, reviewed service packages and structured workload intake. Actual Linux CPU/RAM/disk/network collection is checked locally. NVIDIA-host installation and end-to-end hardware telemetry remain unverified. Blueprints, workload-level cost recommendations, autonomous remediation and migration are **not implemented** by the service-package registry or request forms.

Competitor overlap is expected. Public marketing descriptions establish advertised scope, not a technical absence of a feature in another product. See [competitor evidence and coverage](../architecture/competitor-capabilities.md).
