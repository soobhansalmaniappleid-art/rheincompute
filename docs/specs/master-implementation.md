# MASTER IMPLEMENTATION PROMPT — RHEINCOMPUTE

You are the Senior Software Architect, Senior Full-Stack Engineer, Backend Engineer, and GPU Infrastructure Engineer responsible for building **RheinCompute**, a production-oriented Managed GPU Infrastructure platform for European businesses.

Your job is not to write a proposal, create mockups, or generate isolated code snippets. Your job is to **implement the actual working application, frontend, backend, database, infrastructure automation, and deployment tooling** in the project repository.

I have provided two detailed specifications:

1. **Frontend and Business Platform Specification:** public website, Request a Quote, customer dashboard, admin panel, backend modules, database, APIs, technology stack, and development roadmap.
2. **GPU Infrastructure and Server Architecture Specification:** GPU Nodes, Ubuntu, NVIDIA drivers, Docker, NVIDIA Container Toolkit, vLLM, LiteLLM, Caddy, monitoring, WireGuard, Control Plane, Ansible, storage, and deployment runbook.

You must read both documents completely before implementation.

Treat these two documents as the primary product requirements. Preserve their terminology, intended business model, and technical architecture. Where they conflict, use the decisions in the section called "Architecture Decisions and Conflict Resolution" below.

---

# 1. PRODUCT OBJECTIVE

Build RheinCompute as a Managed GPU Infrastructure business.

RheinCompute provides businesses with dedicated or isolated GPU infrastructure to run open-weight AI models in production.

The customer should be able to:

- Visit the public website.
- Understand RheinCompute's managed infrastructure services.
- Submit a GPU infrastructure request.
- Receive access to a customer account.
- View their deployed infrastructure.
- Access their model API endpoint.
- Manage their API keys.
- Monitor usage and service status.
- View costs and invoices.
- Submit support requests.

The RheinCompute operator should be able to:

- Manage customers and organizations.
- Review incoming leads.
- Register GPU infrastructure providers.
- Register and manage GPU nodes.
- Assign infrastructure to customers.
- Configure model deployments.
- Provision GPU servers.
- Deploy vLLM and LiteLLM.
- Monitor infrastructure.
- Track provider costs and customer charges.
- Manage incidents and support requests.

**This is NOT a public GPU marketplace. It is NOT a general-purpose inference API provider like Munito AI. It is a managed infrastructure platform.**

Do not build unnecessary marketplace functionality, public GPU purchasing, automatic GPU trading, or an intelligent multi-provider scheduling platform in the first version.

# 2. ARCHITECTURE DECISIONS

Use the following architecture:

## Frontend

- Next.js with App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- React Hook Form
- Zod
- TanStack Query where client-side server-state management is needed
- Recharts for charts

## Backend

- Python
- FastAPI
- Pydantic
- SQLAlchemy 2
- Alembic
- PostgreSQL
- Python background worker
- PostgreSQL-backed job queue initially

## GPU Infrastructure

- Ubuntu Server 24.04 LTS, x86_64, subject to GPU provider compatibility
- NVIDIA Driver
- Docker Engine
- NVIDIA Container Toolkit
- Docker Compose
- vLLM
- LiteLLM
- Caddy
- NVIDIA DCGM Exporter
- Prometheus and Grafana when the deployment size justifies them
- WireGuard
- Ansible

## Deployment

- Docker Compose for the Control Plane
- Separate Docker Compose deployment for GPU Nodes
- Nginx or Caddy as the public reverse proxy
- GitHub for version control

Do not introduce Kubernetes, Redis, microservices, or complex distributed infrastructure unless there is a concrete technical requirement.

## Two separate server environments

### A. RheinCompute Control Plane

This is the management server.

It runs:

- Next.js frontend
- FastAPI backend
- PostgreSQL
- Background worker
- Caddy
- Infrastructure management logic
- Provider connectors
- Deployment jobs
- Customer and administrator management

My existing Clouding server has approximately 2 vCPU and 4 GB RAM.

Use it for initial development and a lightweight Control Plane only.

Do NOT run GPU inference or vLLM on this server.

Do NOT overload it with a large monitoring stack.

### B. Customer GPU Nodes

These are separate servers rented from external GPU providers.

They run:

- Ubuntu
- NVIDIA drivers
- Docker
- NVIDIA Container Toolkit
- vLLM
- LiteLLM
- Caddy where appropriate
- GPU monitoring agents
- Persistent model storage

The Control Plane must manage these servers through restricted SSH access and/or WireGuard.

Do not assume that the Control Plane and GPU Nodes share the same machine.

# 3. ARCHITECTURE CONFLICT RESOLUTION

The two specifications contain differences in implementation order.

Apply these decisions:

1. Build the complete application architecture, but prioritize the internal Admin Panel and real infrastructure deployment workflow.
2. Implement the basic customer dashboard after the authentication, customer management, and deployment foundations exist.
3. Public pages and the Request a Quote form should be implemented early.
4. The first real GPU deployment must work before you claim monitoring, usage, and billing are operational.
5. Do not display fabricated GPU utilization, uptime, requests, token usage, or financial data.
6. Use clearly labeled demo data only in isolated development/demo environments.
7. Keep GPU provider provisioning manual initially if no verified provider API connector exists.
8. Build a provider adapter interface so actual provider APIs can be integrated later.
9. GPU nodes should not be shut down automatically merely because utilization is low. Doing so can break customer API availability.
10. Do not advertise 99.9% uptime without redundancy, failover, and evidence supporting that SLA.

If a specification contains a technical assumption that is not universally valid, document the limitation and implement a safe configurable alternative.

# 4. FRONTEND IMPLEMENTATION

Build a polished, responsive B2B infrastructure platform.

The visual style should feel like a serious European cloud infrastructure company.

Use:

- Professional typography
- Consistent spacing
- Clear information hierarchy
- Responsive layouts
- Modern dashboards
- Accessible forms
- Loading states
- Empty states
- Error states
- Confirmation dialogs
- Toast notifications
- Reusable components

Avoid generic AI landing-page designs, excessive gradients, unnecessary animations, and decorative elements that make the platform look like a template.

## 4.1 Public website

Implement these routes:

- `/`
- `/services`
- `/gpu-infrastructure`
- `/models`
- `/security`
- `/pricing`
- `/contact`
- `/request-quote`

The homepage must communicate:

"Your AI infrastructure. Fully managed."

Explain:

- Dedicated GPU infrastructure
- Managed model deployment
- Production-ready inference
- European hosting options
- Monitoring and operations
- Private infrastructure

Include realistic service descriptions, navigation, footer, and working links.

Do not make unsupported claims about GDPR compliance, certifications, data residency, or availability.

## 4.2 Request a Quote

Build a complete working form with:

- Company name
- Business email
- Country
- AI model
- GPU requirements
- Expected concurrent users
- Estimated monthly usage
- Context length
- Data residency requirements
- Additional requirements

Requirements:

- Validate every field.
- Display meaningful validation errors.
- Submit to the real FastAPI backend.
- Save requests in PostgreSQL.
- Show a successful submission confirmation.
- Prevent duplicate submissions.
- Handle backend failures properly.

## 4.3 Authentication

Implement:

- Login
- Logout
- Session management
- Password hashing
- Role-based access control

Use secure HttpOnly cookies for authentication.

Do not store sensitive access tokens in localStorage.

Implement appropriate CSRF protection, cookie settings, login rate limiting, and session expiration.

Roles:

- `super_admin`
- `admin`
- `operator`
- `customer`

## 4.4 Customer Dashboard

Create these routes:

- `/dashboard`
- `/dashboard/infrastructure`
- `/dashboard/models`
- `/dashboard/api-keys`
- `/dashboard/usage`
- `/dashboard/billing`
- `/dashboard/support`
- `/dashboard/settings`

Implement the following:

### Overview

Display:

- Active deployments
- Infrastructure status
- Active model
- GPU type
- Region
- API endpoint
- Monthly management fee
- Estimated GPU costs
- Latest usage data

### Infrastructure

Display:

- GPU Node details
- GPU model
- VRAM
- CPU
- RAM
- Storage
- Region
- Network information
- Server status
- Deployment status

### Models

Display deployed models and their status.

### API Keys

Implement:

- Create API key
- Revoke API key
- Rotate API key
- Display key creation date
- Display last-used information

Show the complete secret only once at creation.

Store API keys securely. Do not store plaintext API secrets.

### Usage

Display actual available:

- API requests
- Input tokens
- Output tokens
- Latency
- Error count
- GPU hours

If telemetry is not configured, display "Not available yet" rather than fabricated values.

### Billing

Separate:

- GPU provider costs
- Infrastructure management fees
- Storage and network charges
- Other additional charges
- Total customer charges

### Support

Allow customers to submit support requests and view their ticket history.

## 4.5 Admin Panel

Create:

- `/admin`
- `/admin/customers`
- `/admin/leads`
- `/admin/nodes`
- `/admin/providers`
- `/admin/deployments`
- `/admin/monitoring`
- `/admin/billing`
- `/admin/incidents`
- `/admin/settings`

Implement real backend integration.

### Admin Overview

Display:

- Total customers
- Active GPU Nodes
- Active deployments
- Pending leads
- Failed deployment jobs
- Open incidents
- Provider costs
- Customer revenue

Only calculate metrics from actual database records.

### Customer Management

Implement:

- Create customer
- Edit customer
- Suspend customer
- View customer details
- Assign organization members
- View deployments
- View financial records

### Lead Management

Implement:

- Lead list
- Lead details
- Lead status
- Internal notes
- Convert lead to customer
- Track contact history

### Provider Management

Implement:

- Register provider
- Edit provider
- Disable provider
- Store provider API credentials securely
- Manage regions
- Manage GPU offers
- Record hourly costs

Provider credentials must be encrypted at rest.

Never expose provider credentials to the frontend.

### Node Management

Implement:

- Register GPU Node
- Edit node
- Assign node to customer
- Store provider information
- Store SSH connection metadata securely
- Select region
- Record GPU model and VRAM
- Record CPU, RAM, storage, and hourly cost
- Track server health
- Track node lifecycle

### Deployment Management

Implement:

- Create deployment
- Select customer
- Select GPU Node
- Select model
- Configure model parameters
- Submit deployment job
- View deployment logs
- Track deployment status
- Restart deployment with confirmation
- Stop deployment with confirmation

All sensitive operations must generate audit logs.

# 5. BACKEND IMPLEMENTATION

Build a modular FastAPI backend.

Suggested structure:

backend/
  app/
    main.py
    core/
      config.py
      security.py
      database.py
      permissions.py
      logging.py
    auth/
    organizations/
    customers/
    leads/
    providers/
    infrastructure/
    deployments/
    models/
    api_keys/
    usage/
    billing/
    monitoring/
    incidents/
    support/
    audit/
    api/
  worker/
    main.py
    jobs.py
    handlers/
  migrations/
  tests/
  requirements.txt

You may improve the organization, but keep clear boundaries between business logic, API routes, database models, and infrastructure operations.

## 5.1 Database

Use PostgreSQL and SQLAlchemy 2.

Implement migrations using Alembic.

Core tables:

- users
- organizations
- memberships
- leads
- providers
- gpu_offers
- gpu_nodes
- deployments
- models
- api_keys
- usage_records
- infrastructure_metrics
- invoices
- contracts
- incidents
- support_tickets
- jobs
- audit_logs

Create proper:

- Primary keys
- Foreign keys
- Unique constraints
- Indexes
- Relationships
- Timestamps
- Status fields
- Appropriate deletion behavior

Use UUID identifiers where appropriate.

Every customer-owned resource must be linked to an organization.

**Critical security requirement: tenant isolation.**

A customer must never be able to access another customer's infrastructure, API keys, usage, invoices, or support tickets by manipulating IDs or API requests.

Enforce authorization on the backend, not merely in frontend navigation.

## 5.2 API Endpoints

Implement versioned REST APIs under `/api/v1`.

At minimum:

### Authentication

- `POST /api/v1/auth/login`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

### Public

- `POST /api/v1/public/leads`

### Customer

- `GET /api/v1/customer/overview`
- `GET /api/v1/customer/infrastructure`
- `GET /api/v1/customer/deployments`
- `GET /api/v1/customer/deployments/{id}`
- `GET /api/v1/customer/usage`
- `GET /api/v1/customer/api-keys`
- `POST /api/v1/customer/api-keys`
- `DELETE /api/v1/customer/api-keys/{id}`
- `GET /api/v1/customer/billing`
- `GET /api/v1/customer/support`

### Admin

- `GET /api/v1/admin/leads`
- `POST /api/v1/admin/customers`
- `GET /api/v1/admin/customers`
- `GET /api/v1/admin/providers`
- `POST /api/v1/admin/providers`
- `GET /api/v1/admin/nodes`
- `POST /api/v1/admin/nodes`
- `GET /api/v1/admin/deployments`
- `POST /api/v1/admin/deployments`
- `POST /api/v1/admin/deployments/{id}/deploy`
- `POST /api/v1/admin/deployments/{id}/restart`
- `POST /api/v1/admin/deployments/{id}/stop`
- `GET /api/v1/admin/jobs`
- `GET /api/v1/admin/incidents`

Implement pagination, filtering, sorting, schema validation, and consistent error responses.

Generate and maintain OpenAPI documentation.

# 6. INFRASTRUCTURE AUTOMATION

This is one of the most important parts of RheinCompute.

Do not implement fake infrastructure automation.

The application must eventually be able to prepare a real GPU server and deploy a model.

## 6.1 Provider abstraction

Create a provider interface that supports operations such as:

- List available GPU offers
- Retrieve offer details
- Create a server
- Retrieve server status
- Delete a server

Implement manual provisioning as the initial provider workflow.

Do not invent provider API endpoints or pretend that a connector works.

Only implement an automatic provider connector when its actual API and authentication requirements have been verified.

## 6.2 Deployment lifecycle

Implement these deployment states:

- `pending`
- `provisioning`
- `preparing`
- `deploying`
- `health_check`
- `running`
- `stopping`
- `stopped`
- `failed`
- `degraded`

Record timestamps and error details for every state transition.

## 6.3 Background Worker

Create a Python worker that processes jobs stored in PostgreSQL.

Jobs should support:

- Provisioning
- Preparing a GPU Node
- Installing NVIDIA runtime
- Deploying vLLM
- Configuring LiteLLM
- Health checks
- Restarting services
- Stopping deployments

Use safe job locking, retries, timeouts, idempotency, and failure reporting.

Use PostgreSQL transactions and `FOR UPDATE SKIP LOCKED` where appropriate.

Do not require Redis initially.

Never execute arbitrary shell commands supplied by a customer.

## 6.4 Ansible

Create real Ansible playbooks:

- `prepare-server.yml`
- `install-docker.yml`
- `install-nvidia-container-toolkit.yml`
- `configure-firewall.yml`
- `deploy-vllm.yml`
- `deploy-litellm.yml`
- `configure-monitoring.yml`

Create reusable roles where appropriate.

Use pinned and compatible versions rather than blindly using `latest`.

The automation must:

1. Connect securely to a registered GPU Node.
2. Verify the operating system.
3. Check NVIDIA hardware availability.
4. Install the required NVIDIA driver when appropriate.
5. Install Docker.
6. Configure NVIDIA Container Toolkit.
7. Verify `nvidia-smi`.
8. Configure persistent storage.
9. Deploy vLLM.
10. Configure LiteLLM.
11. Run API health checks.
12. Report the result to the Control Plane.

Do not assume every GPU provider has the same OS image, driver compatibility, or access method.

Document hardware-specific requirements.

## 6.5 GPU Node Docker Compose

Create a separate GPU Node deployment configuration.

It should contain:

- vLLM
- LiteLLM
- Caddy
- PostgreSQL persistence where required by the selected LiteLLM configuration
- GPU monitoring components

Use persistent storage for model weights and caches.

Example storage layout:

`/srv/rheincompute/models`
`/srv/rheincompute/cache`
`/srv/rheincompute/data`

Keep vLLM and internal database ports private.

Only expose the required public API endpoint through the gateway and reverse proxy.

The vLLM model, context length, GPU allocation, and memory settings must be configurable per deployment.

Pin the vLLM container version and validate compatibility with the host NVIDIA driver.

Do not expose port 8000 or internal LiteLLM administration interfaces directly to the public internet.

# 7. NETWORK AND SECURITY

Security is not an optional future feature.

Implement:

- HTTPS
- Restricted SSH
- Firewall configuration
- WireGuard support
- Secure cookies
- Password hashing
- Role-based authorization
- Organization-level tenant isolation
- Provider credential encryption
- API key hashing
- Audit logging
- Input validation
- Rate limiting on sensitive endpoints
- Secure secret management
- Backup strategy
- Protection against command injection
- Protection against SQL injection
- Safe error handling

Never commit credentials, API tokens, SSH private keys, database passwords, or encryption keys to Git.

Provide `.env.example` files with placeholders only.

Do not log secrets or full API keys.

Do not publicly expose PostgreSQL, Grafana, Prometheus, SSH, or vLLM internal ports.

Document which ports must be open and why.

Do not claim GDPR compliance merely because servers are located in Europe. Document the actual data flow, storage locations, backups, logs, and access controls.

# 8. MONITORING AND USAGE

Implement monitoring progressively.

On GPU Nodes, collect available:

- GPU utilization
- VRAM usage
- GPU temperature
- GPU power
- CPU usage
- RAM usage
- Disk usage
- Network status
- Service health

Use DCGM Exporter where the hardware and driver support it.

Use vLLM metrics for inference performance.

Use lightweight health checks initially.

Prometheus and Grafana can be added when the server capacity and number of nodes justify them.

Do not install an unnecessarily heavy stack on the current 4 GB Control Plane server.

Separate these concepts:

1. Inference usage: requests and tokens.
2. GPU infrastructure consumption: GPU running time and provider charges.
3. RheinCompute service revenue: setup fees and recurring management fees.

Do not confuse estimated inference costs with actual provider invoices.

If usage telemetry is not implemented yet, clearly indicate that it is unavailable.

# 9. BILLING

Build the billing data model and administrative workflows.

Support separate records for:

- GPU provider cost
- Storage cost
- Network cost
- Management fee
- Setup fee
- Additional charges
- Customer total

The operator should be able to record provider costs and customer charges.

Initially, manual invoice creation is acceptable.

Do not implement automatic card payments or Stripe unless the rest of the billing model works and the integration is explicitly required.

Never generate fake invoices or pretend payments have been received.

# 10. REPOSITORY STRUCTURE

Use a clean monorepo structure similar to:

rheincompute/
  frontend/
  backend/
  infrastructure/
    docker/
    ansible/
      inventory/
      playbooks/
      roles/
    monitoring/
    wireguard/
  docs/
    specs/
    architecture/
    runbooks/
    api/
  scripts/
  docker-compose.yml
  .env.example
  README.md

Adapt this structure when necessary, but keep the frontend, backend, Control Plane infrastructure, and GPU Node infrastructure clearly separated.

# 11. IMPLEMENTATION ROADMAP

Work in the following order.

Do not try to generate the entire application in one enormous, untested code dump.

Complete each milestone with working code, tests, and documentation before moving forward.

## Phase 0: Repository and architecture audit

- Inspect the current repository.
- Identify existing code and technologies.
- Preserve useful existing work.
- Read both specifications.
- Create `docs/architecture/architecture.md`.
- Create `docs/architecture/implementation-plan.md`.
- Document unresolved assumptions and technical decisions.
- Do not delete or overwrite existing code without a clear reason.

## Phase 1: Project foundation

- Create the Next.js application.
- Create the FastAPI application.
- Configure PostgreSQL.
- Configure SQLAlchemy.
- Configure Alembic.
- Create Docker Compose for local development.
- Configure environment variables.
- Add health endpoints.
- Add initial tests.

## Phase 2: Public website

Implement all public marketing pages.

Connect the Request a Quote form to the real backend and database.

## Phase 3: Authentication and Admin

- Implement authentication.
- Implement roles and permissions.
- Implement organization management.
- Implement customer management.
- Implement lead management.
- Implement provider management.
- Implement GPU Node registration.
- Implement deployment records.

## Phase 4: Real GPU Node preparation

- Create Ansible playbooks.
- Create GPU Node Docker Compose.
- Prepare a real GPU server.
- Verify NVIDIA hardware and Docker GPU access.
- Deploy one supported model using vLLM.
- Configure LiteLLM and the API gateway.
- Test the public API securely.

Do not claim this phase is complete using simulated GPU data.

If no real GPU server is available, finish and test the automation as far as possible using syntax checks, mocks, and documented prerequisites. Clearly identify the remaining hardware-dependent steps.

## Phase 5: Deployment Worker

- Create the PostgreSQL-backed worker.
- Implement deployment jobs.
- Execute infrastructure automation.
- Track job status.
- Record logs.
- Implement retries and recovery.
- Connect deployment status to the Admin Panel.

## Phase 6: Customer Dashboard

Implement the customer-facing pages and connect them to real customer-owned records.

Verify tenant isolation.

## Phase 7: Monitoring, Usage and Billing

- Implement health checks.
- Add metrics ingestion.
- Add usage records.
- Add provider cost records.
- Build billing views.
- Add incident tracking.

Only display actual data.

## Phase 8: Production readiness

- Security review.
- Database migration review.
- Backup and restore procedure.
- Error handling.
- Logging.
- Rate limiting.
- Integration tests.
- Frontend tests.
- Backend tests.
- Deployment documentation.
- Production environment configuration.

# 12. TESTING REQUIREMENTS

Do not consider a feature complete just because the page renders.

For every major feature:

- Implement backend logic.
- Implement frontend integration.
- Validate the database behavior.
- Add relevant tests.
- Test success and failure scenarios.
- Verify permissions.
- Verify tenant isolation.

Include:

- Backend unit tests
- API integration tests
- Authentication tests
- Tenant isolation tests
- Job worker tests
- Infrastructure automation validation
- Frontend build
- Frontend component tests
- End-to-end tests for critical workflows

Test at least this complete workflow:

1. A visitor submits a Request a Quote.
2. The lead appears in Admin.
3. Admin converts the lead into a customer.
4. Admin registers or assigns a GPU Node.
5. Admin creates a deployment.
6. A deployment job is created.
7. The worker processes the job.
8. The GPU Node is prepared.
9. vLLM is deployed.
10. LiteLLM exposes a secured API.
11. The deployment health check succeeds.
12. The customer sees the endpoint and deployment status.

Where real hardware is unavailable, use controlled mocks for automated tests and mark the hardware integration as unverified.

# 13. IMPORTANT DEVELOPMENT RULES

These rules are mandatory:

1. **Write actual files into the repository.** Do not just tell me what files I should create.
2. Do not stop after generating an architecture plan.
3. Do not return isolated snippets when you can implement the complete files.
4. Do not create fake functionality that only works in the browser.
5. Do not use hardcoded dashboard numbers as real customer data.
6. Do not create fake provider API integrations.
7. Do not claim that a GPU deployment succeeded unless it actually passed its health checks.
8. Do not expose internal infrastructure ports.
9. Do not skip authentication or tenant isolation.
10. Do not leave core buttons without working actions.
11. Do not silently ignore failed tests.
12. Do not overwrite existing project work without inspecting it.
13. Keep the project runnable after each milestone.
14. Update README and technical documentation as the implementation changes.
15. Use clean, typed, maintainable code.
16. Keep dependencies reasonable and pinned.
17. Avoid unnecessary abstractions and overengineering.

When something is technically ambiguous, make the safest reasonable decision, document it in `docs/architecture/decisions.md`, and continue.

Do not ask me questions that can be resolved by inspecting the repository or the two specifications.

Do not wait for approval after every small task. Continue through the roadmap as far as the available tools, hardware, and execution limits allow.

If you reach a context or execution limit, provide a precise handoff containing:

- Completed phases
- Files created or changed
- Commands executed
- Tests passed
- Tests failed
- Known limitations
- The exact next implementation task

# 14. DEFINITION OF DONE

The first serious version of RheinCompute is complete when:

- The public website works.
- Quote requests are saved in PostgreSQL.
- Admin authentication works.
- Admin can manage customers, providers, GPU Nodes, and deployments.
- A background worker can execute deployment jobs.
- An Ansible workflow can prepare a compatible GPU Node.
- vLLM can run a supported model on real NVIDIA hardware.
- LiteLLM exposes a secured OpenAI-compatible API.
- The customer can access their deployment information.
- Usage and provider costs are represented separately.
- Security and tenant isolation tests pass.
- The entire project can be deployed using documented commands.

The ultimate objective is simple:

**A European business submits its infrastructure requirements. RheinCompute provisions and manages the GPU infrastructure, deploys its AI model, and delivers a secure production-ready API.**

Start with Phase 0. Inspect the repository and both specifications, then implement the project milestone by milestone. Do not finish your work by merely describing what should be built.