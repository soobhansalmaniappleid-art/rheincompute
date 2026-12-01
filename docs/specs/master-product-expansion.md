# RHEINCOMPUTE — MASTER PRODUCT EXPANSION & IMPLEMENTATION PROMPT
## Intelligent AI Infrastructure Control Plane

You are continuing the development of RheinCompute using the previous MASTER IMPLEMENTATION PROMPT and the two original technical specifications.

Your task is to evolve the existing RheinCompute application into a serious, production-oriented AI Infrastructure Control Plane.

This is an extension and improvement of the existing project, NOT a reason to discard or rewrite working code.

You are responsible for the frontend, backend, database, infrastructure automation, GPU Node agents, monitoring, cost intelligence, deployment orchestration, and production architecture.

You must implement actual working software in the repository.

Do not respond with a proposal, a mockup, a theoretical architecture, or isolated code snippets.

---

# 1. NEW PRODUCT VISION

RheinCompute should become:

**The intelligent control plane for AI infrastructure.**

Positioning:

"One workload. Any infrastructure. Fully managed."

RheinCompute should allow businesses to manage AI infrastructure independently of where their GPUs are hosted.

A customer should eventually be able to connect:

- GPU servers rented from external providers.
- Dedicated GPU servers.
- Their own physical GPU servers.
- On-premise GPU infrastructure.
- Private cloud infrastructure.
- Multiple GPU nodes across different European regions.
- Infrastructure from multiple providers.

The customer should manage these resources through one unified platform.

RheinCompute should combine:

1. Managed GPU Infrastructure.
2. Universal GPU Control Plane.
3. Portable Deployment Blueprints.
4. GPU Cost Intelligence.
5. Infrastructure Monitoring.
6. AI Infrastructure Operations.
7. Controlled Automation and Remediation.

The business model remains managed infrastructure with setup fees and recurring management fees.

Do not turn the product into a generic GPU marketplace.

Do not remove the original managed-service workflow.

Instead, build a software platform that makes the managed service more powerful, scalable, and valuable.

IMPORTANT:

Do not claim that these features are unique to RheinCompute or that competitors do not offer them unless this has been independently verified.

Our objective is to build a stronger combination of capabilities and a better customer experience.

---

# 2. PRODUCT ARCHITECTURE EXPANSION

Preserve the existing two-environment architecture.

## A. RheinCompute Control Plane

The Control Plane should manage all infrastructure and customer operations.

Existing stack:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- FastAPI
- Python
- SQLAlchemy 2
- PostgreSQL
- Alembic
- PostgreSQL-backed background worker
- Docker Compose
- Caddy
- Ansible
- WireGuard

Extend this architecture with the following modules:

1. Infrastructure Registry
2. Provider Adapter System
3. Node Agent Management
4. Deployment Blueprint Engine
5. GPU Cost Intelligence Engine
6. Telemetry Ingestion Engine
7. Infrastructure Policy Engine
8. Operations and Incident Engine
9. Recommendation Engine
10. Audit and Approval Engine

Do not introduce microservices or Kubernetes just for architectural appearance.

Keep the architecture modular and suitable for a small engineering team.

## B. Customer GPU Nodes

Each GPU Node should be independently manageable.

A Node may belong to an external GPU provider or directly to a customer.

The Control Plane must be able to:

- Register the Node.
- Verify its identity.
- Collect hardware information.
- Monitor its health.
- Inspect installed services.
- Deploy models.
- Manage approved configurations.
- Collect infrastructure telemetry.
- Report incidents.
- Execute authorized operations.

Use a secure Node Agent architecture where appropriate.

Do not expose arbitrary shell execution to customers.

---

# 3. NEW FEATURE: UNIVERSAL GPU CONTROL

Build a unified GPU infrastructure management system.

This should be one of the most important sections of RheinCompute.

## 3.1 Infrastructure Registry

Implement a central registry of all infrastructure resources.

Each GPU Node should have:

- Node ID
- Node name
- Provider
- Provider server ID, if available
- Customer organization
- Ownership type
- Region
- Availability zone, if available
- IP metadata
- Operating system
- CPU model
- CPU cores
- RAM
- Storage capacity
- GPU model
- GPU count
- VRAM
- NVIDIA driver version
- CUDA compatibility information, where available
- Docker version
- NVIDIA Container Toolkit status
- Node Agent version
- Node health
- Last heartbeat
- Last successful health check
- Current deployments
- Hourly provider cost
- Currency
- Lifecycle status

Support different ownership types:

- `rheincompute_managed`
- `customer_owned`
- `customer_provided`
- `external_provider`

Support Node states:

- `pending`
- `registering`
- `online`
- `offline`
- `degraded`
- `maintenance`
- `provisioning`
- `failed`
- `retired`

Implement real backend APIs and database models.

Do not populate production hardware information with fabricated values.

## 3.2 Node Agent

Design and implement a lightweight Python Node Agent.

The agent should run on compatible GPU Nodes.

Responsibilities:

- Secure registration with the Control Plane.
- Periodic authenticated heartbeat.
- Hardware discovery.
- NVIDIA GPU discovery through supported NVIDIA interfaces.
- CPU and memory metrics.
- Disk metrics.
- Network metrics.
- Docker service health.
- vLLM service health.
- LiteLLM service health.
- Deployment status reporting.
- Secure command polling or an authenticated command channel.
- Agent version reporting.
- Agent health reporting.

Use an enrollment mechanism with short-lived registration tokens.

After registration, issue revocable node-specific credentials.

Store only hashed or otherwise securely protected credentials where appropriate.

Requirements:

- TLS.
- Authentication.
- Replay protection where appropriate.
- Request signing or equivalent authenticated communication.
- Rate limiting.
- Strict command allowlisting.
- No arbitrary customer-supplied shell commands.
- No hardcoded secrets.
- No unnecessary inbound ports.

The agent must not automatically execute destructive commands.

Create:

- `infrastructure/agent/`
- Installation scripts.
- Configuration examples.
- Service files for systemd.
- Upgrade documentation.
- Uninstall documentation.
- Agent tests.

The agent should operate even when the Control Plane is temporarily unreachable and safely reconnect later.

Do not silently lose telemetry during temporary connectivity problems.

---

# 4. NEW FEATURE: INFRASTRUCTURE COMMAND CENTER

Build a new customer-facing and administrator-facing interface.

Add:

- `/dashboard/command-center`
- `/dashboard/infrastructure/nodes`
- `/dashboard/infrastructure/nodes/[id]`

Admin routes:

- `/admin/command-center`
- `/admin/infrastructure/nodes`
- `/admin/infrastructure/nodes/[id]`

The Command Center should display:

- Total GPU Nodes.
- Online Nodes.
- Offline Nodes.
- Degraded Nodes.
- Active Deployments.
- GPU utilization.
- VRAM utilization.
- CPU and RAM usage.
- Storage usage.
- Current infrastructure costs.
- Recent incidents.
- Deployment failures.
- Last telemetry update.

Build a detailed Node view.

It should include:

1. Overview
2. Hardware
3. GPU Metrics
4. Services
5. Deployments
6. Logs
7. Cost
8. Events
9. Configuration
10. Security and Access

Use real telemetry.

If a Node is offline or telemetry is stale, display that explicitly.

Do not display old values as current values.

Every chart must indicate its measurement period and data freshness.

---

# 5. NEW FEATURE: DEPLOYMENT BLUEPRINT ENGINE

This is a core differentiator we want to build.

A Deployment Blueprint describes how an AI workload should be deployed independently of one particular GPU server.

A Blueprint should contain:

- Blueprint name.
- Description.
- Model identifier.
- Model version or revision.
- Container image.
- Container image version.
- Inference runtime.
- vLLM configuration.
- LiteLLM configuration.
- Required GPU architecture.
- Minimum VRAM.
- GPU count.
- CPU requirements.
- RAM requirements.
- Storage requirements.
- Context length.
- Quantization.
- Tensor parallelism.
- Data type.
- Environment configuration references.
- Network requirements.
- Persistent storage requirements.
- Health-check configuration.
- Resource limits.
- Deployment policy.
- Version history.

Never store sensitive secrets directly inside a Blueprint.

Use references to securely managed secrets.

## 5.1 Blueprint Registry

Implement:

- Create Blueprint.
- Edit Blueprint.
- Duplicate Blueprint.
- Version Blueprint.
- Archive Blueprint.
- Validate Blueprint.
- Deploy Blueprint.
- Compare Blueprint versions.
- View deployment history.

A Blueprint must be reusable across compatible Nodes.

## 5.2 Deployment Compatibility Engine

Before deploying a Blueprint, check:

- GPU model compatibility.
- Available VRAM.
- GPU count.
- CUDA and driver compatibility.
- Runtime compatibility.
- Available RAM.
- Available storage.
- Existing resource consumption.
- Network requirements.
- Model-specific requirements.

Return structured compatibility results.

For example:

- Compatible.
- Compatible with warnings.
- Incompatible.

Explain exactly why a deployment cannot run.

Do not assume that two GPUs with equal VRAM are interchangeable.

Include hardware-specific compatibility rules where available.

## 5.3 Portable Deployment

Implement the ability to redeploy an existing Blueprint onto another compatible Node.

The process must:

1. Validate the destination Node.
2. Check hardware compatibility.
3. Check storage requirements.
4. Check model availability.
5. Prepare the destination.
6. Deploy the same Blueprint version.
7. Perform health checks.
8. Report the new endpoint.
9. Preserve deployment history.

Do not automatically delete or stop the original deployment.

Do not claim zero-downtime migration unless a real migration mechanism supports it.

For the first version, implement controlled redeployment rather than complex automatic migration.

---

# 6. NEW FEATURE: GPU COST INTELLIGENCE

Build a genuine cost analysis system.

This must be a backend calculation engine, not merely a frontend chart.

## 6.1 Cost Data Model

Track:

- Provider hourly prices.
- Provider monthly charges.
- GPU Node running time.
- Storage charges.
- Network charges.
- Additional provider fees.
- RheinCompute setup fees.
- RheinCompute management fees.
- Customer-specific charges.
- Actual provider invoices.
- Estimated costs.
- Actual costs.

Separate estimated costs from confirmed costs.

Never represent estimates as invoices.

## 6.2 Cost Attribution

Calculate costs at multiple levels:

- Organization.
- Customer.
- Provider.
- GPU Node.
- Deployment.
- Model.
- Time period.

Support:

- Hourly costs.
- Daily costs.
- Monthly costs.
- Historical costs.
- Forecasts.
- Budget limits.
- Budget alerts.
- Cost allocation.

Where possible, calculate deployment-level GPU cost using actual GPU allocation and running time.

If several deployments share one GPU, do not pretend that the full server cost belongs to each deployment.

Use a documented allocation method.

## 6.3 Cost Intelligence Dashboard

Add:

- `/dashboard/cost-intelligence`
- `/admin/cost-intelligence`

Display:

- Current estimated monthly cost.
- Confirmed provider costs.
- Management fees.
- Cost by Node.
- Cost by Deployment.
- Cost by Model.
- Historical cost trends.
- Budget consumption.
- Forecasted cost.
- Idle infrastructure cost.
- Cost per million input tokens.
- Cost per million output tokens.
- Cost per successful request.

Only calculate token costs when reliable token and cost data exist.

Clearly label estimates.

## 6.4 Cost Optimization Recommendations

Build a recommendation engine that identifies:

- Nodes with prolonged idle periods.
- Underutilized GPU resources.
- Overprovisioned configurations.
- Expensive deployments.
- Potentially cheaper compatible GPU options.
- Models that may fit on cheaper hardware.
- Opportunities for quantization.
- Excessive storage consumption.
- Unexpected cost increases.

Example recommendation:

"Your current deployment is estimated to cost €420/month. A compatible alternative is estimated at €265/month. Potential saving: €155/month."

This example is illustrative only.

Never generate real recommendations using invented prices or hardware availability.

Every recommendation must include:

- Current configuration.
- Proposed configuration.
- Evidence.
- Estimated savings.
- Performance trade-offs.
- Compatibility result.
- Confidence level.
- Timestamp.
- Required customer approval.

Do not automatically migrate customer infrastructure.

---

# 7. NEW FEATURE: PROVIDER INTELLIGENCE

Extend the existing Provider Adapter architecture.

RheinCompute must be able to compare different infrastructure providers without becoming dependent on one provider.

## 7.1 Provider Adapter Interface

Support these operations where the provider API actually supports them:

- List GPU offers.
- Retrieve offer specifications.
- Retrieve regional availability.
- Retrieve pricing.
- Create server.
- Retrieve server status.
- Start server.
- Stop server.
- Delete server.
- Retrieve invoices or cost records.

Not all providers support every operation.

Create capability flags for each provider.

For example:

- `supports_offer_listing`
- `supports_server_creation`
- `supports_server_deletion`
- `supports_usage_data`
- `supports_invoice_import`
- `supports_gpu_metrics`

Implement a verified connector only when its official API and authentication method have been examined.

For unsupported providers, implement manual registration and manual provisioning.

Never invent provider API endpoints.

## 7.2 Provider Comparison Engine

Add an internal comparison engine.

Compare:

- GPU model.
- VRAM.
- GPU count.
- Region.
- CPU.
- RAM.
- Storage.
- Network.
- Hourly cost.
- Monthly estimated cost.
- Availability.
- Compatibility with a Deployment Blueprint.

The system should rank compatible offers based on configurable criteria.

Support different optimization goals:

- Lowest estimated cost.
- Highest performance.
- Lowest latency to a selected region.
- Highest VRAM.
- Best compatibility.
- Customer-defined preferences.

Never rank an offer as available unless availability has been verified.

Do not automatically purchase infrastructure without explicit authorization.

---

# 8. NEW FEATURE: AUTONOMOUS INFRASTRUCTURE OPERATIONS

Build an operations engine.

Its purpose is to detect problems, explain them, recommend actions, and safely execute approved operations.

## 8.1 Detection

Detect:

- Node offline.
- GPU unavailable.
- Excessive GPU temperature.
- VRAM exhaustion.
- Disk nearly full.
- High CPU or RAM utilization.
- vLLM service unavailable.
- LiteLLM service unavailable.
- Inference endpoint unhealthy.
- High error rate.
- Latency increase.
- Failed deployment.
- Abnormal cost increase.
- Missing telemetry.
- Expired credentials.

Use configurable thresholds.

Do not trigger incidents solely from one unreliable metric.

Support alert deduplication and recovery detection.

## 8.2 Incident Management

Each incident should contain:

- Incident ID.
- Organization.
- Node.
- Deployment.
- Severity.
- Category.
- Description.
- Evidence.
- First detected time.
- Last observed time.
- Status.
- Assigned operator.
- Related logs.
- Related metrics.
- Recommended action.
- Resolution details.

Incident states:

- `open`
- `acknowledged`
- `investigating`
- `awaiting_approval`
- `resolving`
- `resolved`
- `closed`

## 8.3 Approval-Based Operations

Create an Infrastructure Policy Engine.

Support four operational levels:

1. Observe: monitor only.
2. Recommend: provide suggestions.
3. Approved execution: wait for explicit approval.
4. Auto-remediation: execute only pre-approved low-risk actions.

Examples of operations:

- Restart an unhealthy service.
- Restart a failed deployment.
- Clean known temporary cache files.
- Collect diagnostic logs.
- Re-run a health check.
- Update a supported container version.
- Change a deployment configuration.

Classify every operation by risk.

Require approval for:

- Deleting a Node.
- Deleting persistent data.
- Stopping production infrastructure.
- Migrating workloads.
- Changing firewall rules.
- Changing network access.
- Rotating important credentials.
- Any action that could interrupt customer service.

Never allow an AI model to directly execute arbitrary commands.

Use predefined, validated operational actions.

Every action must generate an audit record.

## 8.4 Operations Center UI

Add:

- `/dashboard/operations`
- `/dashboard/operations/incidents`
- `/dashboard/operations/approvals`
- `/admin/operations`
- `/admin/operations/incidents`
- `/admin/operations/approvals`

Provide:

- Incident timeline.
- Suggested remediation.
- Supporting telemetry.
- Logs.
- Approval requests.
- Execution status.
- Action history.
- Operator notes.

---

# 9. NEW FEATURE: INTELLIGENCE AND RECOMMENDATION ENGINE

Create a modular recommendation engine.

It should combine:

- Hardware specifications.
- Model requirements.
- Deployment performance.
- GPU utilization.
- VRAM utilization.
- Inference metrics.
- Provider pricing.
- Customer budgets.
- Deployment policies.

It should answer questions such as:

- Which available GPU can run this model?
- Is the current Node overprovisioned?
- Why is inference slow?
- Why is VRAM exhausted?
- Which compatible infrastructure is cheaper?
- What is the estimated monthly cost?
- What would happen if the customer changed GPU?
- Can this workload be deployed to another Node?
- Is the current deployment healthy?

For the initial implementation, use deterministic rules and measurable calculations.

Do not introduce an LLM dependency merely to make the product look intelligent.

Design a provider-independent interface so an LLM-based explanation layer can be added later.

Any generated explanation must cite the actual metrics and records that support it.

Never allow an LLM to override security policies or execute unrestricted infrastructure commands.

---

# 10. FRONTEND: COMPLETE PRODUCT EXPERIENCE

The frontend must be redesigned and expanded to reflect the new product vision.

Keep the existing visual identity where appropriate.

The interface should look like a premium European infrastructure software company.

Design principles:

- Professional.
- Precise.
- Information-dense but readable.
- Consistent.
- Fast.
- Responsive.
- Accessible.
- Clear navigation.
- Real-time status where available.
- No decorative fake metrics.
- No generic AI landing-page template.

## 10.1 Main Navigation

Customer sidebar:

- Overview
- Command Center
- Infrastructure
- Nodes
- Deployments
- Blueprint Studio
- Models
- GPU Intelligence
- Cost Intelligence
- Operations
- API Keys
- Usage
- Billing
- Support
- Settings

Administrator sidebar:

- Overview
- Command Center
- Customers
- Leads
- Providers
- GPU Offers
- Infrastructure
- Nodes
- Deployments
- Blueprint Registry
- Provider Intelligence
- Cost Intelligence
- Monitoring
- Operations
- Incidents
- Approvals
- Billing
- Audit Logs
- Settings

Use permission-aware navigation.

Do not rely on frontend navigation to enforce permissions.

## 10.2 Command Center

Create a polished infrastructure overview with:

- Node health.
- GPU resource utilization.
- Active deployments.
- Current costs.
- Incidents.
- Pending approvals.
- Recent infrastructure events.

Provide filters by:

- Organization.
- Provider.
- Region.
- Node.
- Deployment.
- Date range.

## 10.3 Blueprint Studio

Build a visual but technically meaningful configuration interface.

It should support:

- Selecting a model.
- Selecting an inference runtime.
- Setting GPU requirements.
- Setting memory requirements.
- Configuring vLLM.
- Configuring context length.
- Configuring quantization.
- Configuring storage.
- Configuring health checks.
- Validating compatibility.
- Saving a version.
- Deploying to a selected Node.

Provide a configuration summary before deployment.

## 10.4 GPU Intelligence

Create a comparison interface for GPU options.

Include:

- Hardware specifications.
- Provider.
- Region.
- VRAM.
- GPU count.
- Estimated price.
- Compatibility.
- Availability status.
- Estimated deployment cost.

Allow the user to compare multiple options.

Do not show fabricated availability or prices.

## 10.5 Cost Intelligence

Build interactive cost charts.

Allow filtering by:

- Date.
- Provider.
- Node.
- Deployment.
- Model.

Separate:

- Estimated cost.
- Actual provider cost.
- Customer charges.
- Management revenue.

Show recommendations with their evidence and assumptions.

## 10.6 Operations Center

Build a professional incident-management interface.

Include:

- Severity indicators.
- Incident status.
- Timeline.
- Diagnostic information.
- Recommended remediation.
- Approval controls.
- Execution results.

Use confirmation dialogs for risky actions.

## 10.7 Node Detail Page

Each Node should have a dedicated operational page.

Sections:

- Overview
- Hardware
- GPU Metrics
- CPU and Memory
- Storage
- Network
- Deployments
- Services
- Logs
- Cost
- Incidents
- Agent
- Configuration
- Audit History

Do not overload the interface.

Use tabs and meaningful information hierarchy.

---

# 11. DATABASE EXPANSION

Inspect the existing database schema before changing it.

Preserve existing data and relationships.

Add or extend the following entities where necessary:

- `infrastructure_nodes`
- `node_agents`
- `node_enrollment_tokens`
- `node_credentials`
- `node_heartbeats`
- `node_capabilities`
- `node_gpu_devices`
- `node_events`
- `deployment_blueprints`
- `blueprint_versions`
- `blueprint_deployments`
- `deployment_compatibility_checks`
- `provider_capabilities`
- `provider_offers`
- `provider_price_history`
- `infrastructure_cost_records`
- `cost_allocations`
- `cost_forecasts`
- `budgets`
- `budget_alerts`
- `recommendations`
- `recommendation_evidence`
- `incidents`
- `incident_events`
- `infrastructure_policies`
- `operation_approvals`
- `operation_executions`
- `telemetry_samples`
- `telemetry_aggregates`

These are proposed logical entities, not a requirement to create redundant tables.

Choose the correct normalization and relationships.

Use PostgreSQL indexes and appropriate retention strategies for high-volume telemetry.

Consider partitioning only when actual data volume justifies it.

Use Alembic migrations.

All customer-owned data must have organization-level isolation.

All administrative operations must be permission-checked.

---

# 12. API EXPANSION

Keep the existing `/api/v1` convention.

Add endpoints such as:

## Nodes

- `GET /api/v1/customer/nodes`
- `GET /api/v1/customer/nodes/{id}`
- `GET /api/v1/customer/nodes/{id}/metrics`
- `GET /api/v1/customer/nodes/{id}/events`

## Agent

- `POST /api/v1/agent/enroll`
- `POST /api/v1/agent/heartbeat`
- `POST /api/v1/agent/telemetry`
- `POST /api/v1/agent/events`
- `GET /api/v1/agent/commands`
- `POST /api/v1/agent/commands/{id}/result`

## Blueprints

- `GET /api/v1/customer/blueprints`
- `POST /api/v1/customer/blueprints`
- `GET /api/v1/customer/blueprints/{id}`
- `POST /api/v1/customer/blueprints/{id}/validate`
- `POST /api/v1/customer/blueprints/{id}/deploy`
- `GET /api/v1/customer/blueprints/{id}/versions`

## Cost Intelligence

- `GET /api/v1/customer/costs/summary`
- `GET /api/v1/customer/costs/history`
- `GET /api/v1/customer/costs/allocations`
- `GET /api/v1/customer/costs/recommendations`
- `GET /api/v1/customer/budgets`
- `POST /api/v1/customer/budgets`

## Provider Intelligence

- `GET /api/v1/customer/gpu-options`
- `POST /api/v1/customer/gpu-options/compare`
- `GET /api/v1/admin/providers/{id}/capabilities`
- `GET /api/v1/admin/providers/{id}/offers`

## Operations

- `GET /api/v1/customer/incidents`
- `GET /api/v1/customer/operations/approvals`
- `POST /api/v1/customer/operations/approvals/{id}/approve`
- `POST /api/v1/customer/operations/approvals/{id}/reject`
- `GET /api/v1/customer/operations/history`

Implement the required admin endpoints as well.

These endpoint names are suggested API contracts. Adapt them to the existing routing conventions when necessary.

Implement pagination, filtering, validation, permission checks, and consistent error handling.

---

# 13. SECURITY REQUIREMENTS FOR THE NEW SYSTEM

Infrastructure management is a high-risk capability.

Implement:

- Secure agent enrollment.
- Revocable per-node credentials.
- Secure credential rotation.
- Authenticated agent communication.
- TLS.
- Replay protection.
- Strict command allowlisting.
- Role-based authorization.
- Organization-level tenant isolation.
- Approval workflows.
- Audit trails.
- Rate limits.
- Safe log redaction.
- Secret encryption.
- Secure SSH access.
- Restricted network exposure.
- Input validation.
- Safe job execution.
- Idempotent operations.

Separate:

- Customer permissions.
- Operator permissions.
- Administrator permissions.
- System-level permissions.

Customers must not be able to:

- Access another organization's Nodes.
- Execute arbitrary commands.
- Read provider credentials.
- Access another customer's logs.
- Change system-wide policies.
- Approve their own privileged actions when policy requires independent approval.

Build automated tests for these restrictions.

---

# 14. MONITORING AND TELEMETRY

Implement a real telemetry pipeline.

Use:

- NVIDIA DCGM Exporter where supported.
- NVIDIA management interfaces where appropriate.
- Node Exporter or lightweight system collectors.
- vLLM metrics.
- LiteLLM usage data where configured.
- Node Agent telemetry.

Collect:

GPU:
- Utilization.
- VRAM usage.
- Temperature.
- Power.
- GPU health.
- GPU allocation.

System:
- CPU.
- RAM.
- Disk.
- Network.
- Container health.

Inference:
- Requests.
- Input tokens.
- Output tokens.
- Latency.
- Time to first token where available.
- Tokens per second where available.
- Error rates.
- Queue information where available.

Store timestamps and source information.

Implement metric freshness checks.

Distinguish between:

- Missing metrics.
- Zero usage.
- Stale metrics.
- Unsupported metrics.

Do not interpret missing telemetry as zero utilization.

Do not run a heavy monitoring stack on the existing 2 vCPU / 4 GB Control Plane without a capacity assessment.

Prefer lightweight collection and aggregation initially.

---

# 15. REAL IMPLEMENTATION AND TESTING

You must implement actual functionality.

For each new feature:

1. Database schema.
2. Alembic migration.
3. Backend business logic.
4. API endpoints.
5. Authorization.
6. Frontend interface.
7. API integration.
8. Error handling.
9. Tests.
10. Documentation.

Do not create frontend-only functionality.

Do not use hardcoded sample data as production data.

Use controlled fixtures only in tests and isolated demo environments.

Create integration tests for:

- Node enrollment.
- Node authentication.
- Heartbeat processing.
- Telemetry ingestion.
- Stale telemetry detection.
- Node status transitions.
- Blueprint creation.
- Blueprint versioning.
- Compatibility validation.
- Deployment creation.
- Cost calculation.
- Cost allocation.
- Budget alerts.
- Recommendation generation.
- Incident creation.
- Approval workflows.
- Operation execution.
- Tenant isolation.
- Audit logging.

Test frontend workflows with real backend responses.

Use mocks only where external infrastructure or real hardware is unavailable.

Clearly mark every hardware-dependent feature that has not been tested on actual GPU hardware.

---

# 16. IMPLEMENTATION ROADMAP

Do not attempt to implement everything in one untested code dump.

Work milestone by milestone.

## Phase 0 — Existing Project Audit

- Read the previous master implementation prompt.
- Inspect the current repository.
- Inspect the existing frontend and backend.
- Inspect database migrations.
- Inspect existing infrastructure automation.
- Identify what already works.
- Identify missing components.
- Preserve existing working code.
- Create a detailed implementation plan.
- Record architectural decisions.

## Phase 1 — Core Control Plane

- Complete the existing authentication and tenant architecture.
- Complete customer and admin foundations.
- Implement the Infrastructure Registry.
- Implement Node lifecycle management.
- Implement Node detail pages.

## Phase 2 — Node Agent

- Build the Python Agent.
- Implement enrollment.
- Implement authentication.
- Implement heartbeats.
- Implement hardware discovery.
- Implement telemetry collection.
- Implement secure command handling.
- Add systemd installation and documentation.

## Phase 3 — Command Center

- Build customer Command Center.
- Build admin Command Center.
- Connect real Node and deployment data.
- Implement health and telemetry views.
- Implement stale data indicators.

## Phase 4 — Blueprint Studio

- Build Blueprint database models.
- Build versioning.
- Build compatibility engine.
- Build Blueprint frontend.
- Connect Blueprint deployment to the existing worker and Ansible system.

## Phase 5 — GPU Cost Intelligence

- Build cost records.
- Build cost attribution.
- Build budget management.
- Build forecasts.
- Build optimization recommendations.
- Build cost dashboards.

## Phase 6 — Provider Intelligence

- Extend provider adapters.
- Implement provider capabilities.
- Implement verified offer ingestion.
- Build GPU comparison.
- Implement compatibility ranking.

## Phase 7 — Operations Engine

- Build incident detection.
- Build incident management.
- Build policy engine.
- Build approval workflows.
- Build safe operational actions.
- Build audit history.

## Phase 8 — Production Readiness

- Security review.
- Agent security review.
- Tenant isolation review.
- Database performance review.
- Backup and recovery.
- Monitoring validation.
- Deployment documentation.
- End-to-end testing.

If an earlier phase has unfinished critical dependencies, do not pretend later phases are production-ready.

---

# 17. DESIGN QUALITY REQUIREMENTS

The interface must look and behave like a real enterprise infrastructure product.

Do not create generic SaaS pages with random cards.

Use consistent components for:

- Status indicators.
- Node cards.
- Deployment cards.
- Metric cards.
- Data tables.
- Time-series charts.
- Cost breakdowns.
- Incident timelines.
- Approval dialogs.
- Configuration forms.
- Empty states.
- Loading states.
- Error states.

Provide meaningful interactions.

Examples:

- Clicking a Node opens its detail page.
- Clicking a metric opens its history.
- Clicking an incident opens the investigation view.
- Clicking a recommendation opens its evidence.
- Clicking a deployment opens its configuration and logs.
- Clicking a pending approval opens the full operation details.

No dead buttons.

No fake charts.

No decorative controls that do nothing.

---

# 18. PERFORMANCE AND RESOURCE CONSTRAINTS

The initial Control Plane may run on a small server.

Respect its resource limits.

Do not deploy unnecessary infrastructure.

Avoid:

- Kubernetes.
- Redis unless justified.
- Multiple databases.
- Heavy observability stacks.
- Unnecessary background processes.
- Unbounded telemetry storage.
- Excessive polling.
- Expensive frontend rendering.

Use pagination, aggregation, caching where appropriate, and bounded retention.

The Node Agent must be lightweight.

The system must support a small initial deployment and allow future growth.

---

# 19. REQUIRED DELIVERABLES

You must create and maintain:

- `docs/architecture/architecture.md`
- `docs/architecture/implementation-plan.md`
- `docs/architecture/decisions.md`
- `docs/architecture/security.md`
- `docs/runbooks/node-agent-installation.md`
- `docs/runbooks/gpu-node-deployment.md`
- `docs/runbooks/backup-and-restore.md`
- `docs/runbooks/incident-response.md`
- `docs/product/feature-matrix.md`
- `docs/product/roadmap.md`

Also update:

- README.md
- `.env.example`
- Docker Compose files
- API documentation
- Deployment instructions
- Test documentation

Document which features are:

- Implemented and tested.
- Implemented but not hardware-verified.
- Partially implemented.
- Planned.
- Unsupported.

---

# 20. NON-NEGOTIABLE DEVELOPMENT RULES

1. Inspect before modifying.
2. Preserve existing working code.
3. Write actual files into the repository.
4. Implement frontend and backend together.
5. Use real database records.
6. Use real telemetry whenever available.
7. Never fabricate metrics, prices, availability, or cost savings.
8. Never invent provider API integrations.
9. Never claim a successful GPU deployment without a successful health check.
10. Never execute arbitrary shell commands from users or AI models.
11. Never bypass approval policies.
12. Never expose internal infrastructure ports.
13. Never weaken tenant isolation.
14. Never leave core buttons without functionality.
15. Never silently ignore failed tests.
16. Do not stop after producing architecture documentation.
17. Do not ask me to repeat information already available in the repository or specifications.
18. Continue implementing milestones without waiting for approval after every small task.
19. Make reasonable technical decisions and document them.
20. Keep the project runnable after each milestone.

If a real GPU server, provider API, credential, or external service is unavailable, implement the portions that can be completed safely and document the exact remaining requirement.

Do not pretend an untested feature works.

---

# 21. FINAL PRODUCT OBJECTIVE

The finished RheinCompute platform should allow a business to:

1. Connect its existing GPU infrastructure or request new infrastructure.
2. Manage multiple GPU Nodes from one Control Plane.
3. Discover hardware and monitor resource health.
4. Build reusable Deployment Blueprints.
5. Validate whether a model can run on a specific GPU.
6. Deploy models using a repeatable process.
7. Expose secure OpenAI-compatible inference endpoints.
8. Track real GPU usage and inference metrics.
9. Understand infrastructure costs.
10. Compare compatible infrastructure options.
11. Receive evidence-based optimization recommendations.
12. Detect infrastructure incidents.
13. Approve and execute controlled remediation.
14. Manage all operations through one customer interface.

The central product promise:

**RheinCompute gives businesses one intelligent control plane to deploy, monitor, optimize, and operate AI infrastructure across different GPU environments.**

Start now.

First inspect the existing repository and the previous implementation.

Then produce the implementation plan and immediately begin the highest-priority unfinished milestone.

Do not finish by merely telling me what you would build.

Build it.