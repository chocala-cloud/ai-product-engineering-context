# Architecture — arc42 §3/§5 (System Context & Building Blocks)

The **system-level overview**: the whole system, its external actors, and how its components (repositories ≈ C4 containers) communicate — "what talks to what". This is the C4 **Context** (arc42 §3) and **Container** (arc42 §5, level 1) landscape, the entry point for understanding the architecture before drilling into a single service.

- One view per file. Use [`_template.md`](_template.md). The four views: [`system-context.md`](system-context.md) (C4 Context — the system, its users and the external systems around it, §3), [`system-landscape.md`](system-landscape.md) (C4 Container — every component, including delivery and the SSM contracts, and how they connect, §5), [`api-request-path.md`](api-request-path.md) (C4 Container — only the request path from the browser through the web BFF and the two API entries: the team's agreed target diagram, drawn faithfully, §5) and [`target-system.md`](target-system.md) (C4 Container — the target only, as agreed so far: the channels, the entries, the domain modules and the events, each linked to the decision behind it, §5).
- **The AWS pictures are shown here, not redrawn.** [`system-landscape.md`](system-landscape.md) shows the deployed AWS diagram and [`target-system.md`](target-system.md) the target one; both files belong to [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md) (§7), and one view stays one file ([ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md)).
- **Current vs target is drawn, not implied:** in the context and landscape views, solid nodes and edges are what exists in code today; **dashed** ones are the target state (the serverless API on API Gateway, reached through the Amplify proxy, with CloudFront only for the future mobile entry) that no repository implements yet. The prose says the same thing for each element.
- Altitude is **Context/Container only** ([ADR-003](../methodology/ADR-003-c4-model.md)); the modules inside a container are Component-level and belong to the repository axis (`repos/<service>/CONTEXT.md`) and [`data-models/`](../data-models/README.md).
- **Prose-first, then the diagram** ([ADR-003](../methodology/ADR-003-c4-model.md), [ADR-006](../methodology/ADR-006-writing-conventions.md)): every diagram is accompanied by prose conveying the same information. The diagram is a draw.io SVG next to its document, named after it ([ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md)).
- **Reference, never copy** contracts/config ([ADR-013](../methodology/ADR-013-content-origin.md)); the authoritative service map and contract links live in [`repos.md`](../repos.md).
- **Distinguish current vs target** explicitly — a component that is planned-but-not-implemented (e.g. event streaming) must be marked as such, never drawn as if it were live.

## What lives here vs. its neighbours

- **`architecture/` (here, §3/§5)** — the system landscape: which components exist and **how they connect** ("what talks to what").
- [`repos.md`](../repos.md) (§1/§5) — the **index**: the list of services and their contracts ("what exists"), not the relationship diagram.
- [`infrastructure/`](../infrastructure/README.md) (§7) — **deployment** topology: where components run (clusters, networks, environments).
- [`integrations/`](../integrations/README.md) (§3) — **one external system per file**: how we authenticate and what we use, not the whole-system picture.
- [`patterns/`](../patterns/README.md) (§8) — the **rules** (e.g. the mandated protocol between components), not the topology.
- [`flows/`](../flows/README.md) (§6) — **per-journey runtime** behaviour (the ordered steps for one capability), not the static landscape.

This folder exists per [ADR-023](../methodology/ADR-023-system-architecture-overview.md).
