# Competitor evidence and implementation coverage

Official product pages reviewed on 2026-11-02. This is an advertised-feature review, not hands-on validation, contractual due diligence or a claim of feature exclusivity.

| Source | Relevant advertised scope |
| --- | --- |
| [GPUMarket Managed GPU](https://www.gpumarket.eu/en/managed-gpu) | GPU sourcing plus managed software, networking, security and operations; its navigation includes on-premise and consulting services |
| [WZ-IT Managed GPU](https://wz-it.com/en/ai/gpu-server/) | Dedicated GPU packages, vLLM, Open WebUI and ongoing operations; fixed and custom configurations |
| [AxForge Managed GPU](https://axforge.ai/managed-gpu/) | Scoped dedicated deployments with a model endpoint; hardware and management are priced separately |
| [Scaleway Managed Inference](https://www.scaleway.com/en/inference/) | Dedicated inference, model choices, cost estimation and cloud integration |
| [Nebius](https://nebius.com/) | GPU cloud, training/inference infrastructure, managed tooling and support |
| [OVHcloud AI Endpoints](https://www.ovhcloud.com/en/public-cloud/ai-endpoints/) | Managed model APIs within a wider compute, storage and networking cloud |
| [Verda](https://verda.com/) | GPU instances/clusters, serverless containers, storage and developer tooling; [DataCrunch](https://datacrunch.io/) redirects here and is not a separate current comparison row |

No competitor price is copied into RheinCompute's offers. No absent feature is inferred from a page that does not describe it.

| Capability | RheinCompute software path | Actual limit / next evidence |
| --- | --- | --- |
| Dedicated multi-provider nodes | Existing operator inventory and deployment workflow; shared customer/admin Command Center | Actual supply and hardware are manually verified; no automatic provider purchasing |
| Existing cloud / on-premise / hybrid | Structured quote intake including hardware, runtime and access constraints; visible to Admin | Assessment only until connectivity, compatibility and operational responsibility are agreed |
| Service packages | Admin draft/review/publish/archive; bilingual public pricing; authoritative quote snapshots | No seeded prices, guaranteed capacity or automatic contracts |
| Managed model endpoint | Existing vLLM/LiteLLM jobs, key limits and private management | First real NVIDIA inference deployment still required |
| Chat interface | Customer playground calls the real gateway with the customer's virtual key; developer quickstart | Controlled remote responses in tests; no GPU proof, Open WebUI installation or fabricated output |
| Host/GPU telemetry | Read-only collector, scoped machine credentials, bounded authenticated ingestion and stale-aware multi-node view | Linux host counters checked locally; actual NVIDIA readings and systemd installation need hardware verification |
| Costs and usage | Recorded supplier lines, contracts/invoices, gateway usage import and observed costs | No model-level allocation, savings recommendation or guessed cost per million tokens |
| Portable Blueprints | Existing deployment parameters are a foundation | Immutable registry, destination compatibility and approval workflow are the next software milestone |
| Controlled operations | Existing confirmed deploy/restart/stop, incidents and audit records | Agent is observe-only; policy recommendations, approval requests and remediation are pending |
| Other runtimes / image / training / fine-tuning / batch | Typed intake for engineering assessment | No execution engine or runtime support is implied by a request |
| Clusters / serverless / VM cloud / object storage / marketplace | No implementation claimed | Separate products requiring real provider APIs, scheduling, isolation and operational capacity; not represented as working buttons |
| Migration / failover / 24-hour human response | Scope can be recorded; redundancy is not assumed | Real destination capacity, approval, rollback, staffing and tested recovery are required |

The current strategy intentionally prioritizes a working multi-node control plane over simultaneous cloud-product replication. See [the phased strategy](../specs/control-plane-strategy.md).
