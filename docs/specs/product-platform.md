# RheinCompute product and business platform specification

## Product

RheinCompute sells and operates dedicated AI infrastructure for businesses. The first release is an operator-led managed service: a prospect submits requirements, an operator chooses and prepares a dedicated GPU server, deploys an open-weight model, and delivers a secured API. It is neither a GPU marketplace nor a shared public inference product.

## Public website

The English and German website provides `/`, `/services`, `/gpu-infrastructure`, `/models`, `/security`, `/pricing`, `/contact`, and `/request-quote`. It explains dedicated GPU capacity, model deployment, operations, security boundaries, EU hosting options, and the difference between provider cost and RheinCompute's management fee. Claims about availability, compliance, retention, and residency require deployment evidence.

The quote form records company, business email, country, requested model, GPU needs, concurrent users, estimated monthly usage, context length, residency requirements, and additional needs. Valid input persists as a lead and appears in the admin panel. The operator reviews it and converts it into an organization; self-service GPU purchasing is outside this release.

## Identity and customer portal

Registration, login, logout, expiring HttpOnly sessions, rate limiting, and backend tenant authorization protect customer records. System roles are `super_admin`, `admin`, `operator`, and `customer`; organization membership is separate. The portal contains overview, infrastructure, models, API keys, usage, billing, support, and settings. An organization can only see its own nodes, deployments, keys, usage, invoices, and tickets. API secrets are displayed once and not stored in plaintext by the control plane. Missing telemetry is shown as unavailable.

## Internal control plane

Administrators manage leads, customers, providers, nodes, deployments, monitoring, costs, contracts, invoices, incidents, support, and settings. Sensitive actions require an explicit confirmation and an audit entry. Provider credentials are encrypted at rest and never returned to the browser. Provisioning may remain manual until a provider-specific connector has been verified. The operator records real provider charges and keeps them separate from estimated inference spend and contracted management fees.

## Required records and API

PostgreSQL stores users, organizations, memberships, leads, providers, credentials, GPU nodes, deployments and jobs, virtual-key metadata, usage, infrastructure metrics, contracts, invoices, provider charges, incidents, support, sessions, and audit logs. FastAPI exposes validated, versioned routes under `/api/v1` for public leads, authentication, customer resources, and admin operations. Pagination, filtering, consistent errors, and OpenAPI documentation are required before release.

## Acceptance workflow

A quote is saved; an operator sees and converts the lead; a dedicated node is registered; a reviewed model deployment is queued; the worker prepares or deploys it over a restricted private connection; a live inference and secured public API check succeed; the customer sees the endpoint and can create a bounded key. Without a real GPU node, only software and automation validation may be claimed.

Source: the user's first product/platform specification in this conversation, with conflict resolution from `master-implementation.md`.
