# Per-Repository Context

`repos/<service>/CONTEXT.md` holds implementation-level guidance an AI assistant (or a new engineer) needs **before** changing code in that service: the exact build/test commands, conventions that override defaults, hard "never do X" constraints, and non-standard tooling.

- **Human-owned** (AI may draft; a named human curates — [ADR-015](../methodology/ADR-015-authorship-human-owned-ai-assisted.md)).
- **Short (~150 lines) and non-inferable** — do not repeat what is obvious from the codebase ([ADR-009](../methodology/ADR-009-context-md-agent-skills.md)).
- Evolves toward the **Agent Skills** (`SKILL.md`) standard and progressive disclosure as tooling matures.

Create one folder per service: `repos/<service>/CONTEXT.md`, from [`_CONTEXT_template.md`](_CONTEXT_template.md).

## Repositories documented here

| Repository              | CONTEXT.md                                                | ARCHITECTURE.md                                                     |
| ----------------------- | --------------------------------------------------------- | ------------------------------------------------------------------- |
| `web-subscriptions`     | [`CONTEXT.md`](../repos/web-subscriptions/CONTEXT.md)     | [`ARCHITECTURE.md`](../repos/web-subscriptions/ARCHITECTURE.md)     |
| `cdk-platform-infra`    | [`CONTEXT.md`](../repos/cdk-platform-infra/CONTEXT.md)    | —                                                                   |
| `cdk-bff-subscriptions` | [`CONTEXT.md`](../repos/cdk-bff-subscriptions/CONTEXT.md) | [`ARCHITECTURE.md`](../repos/cdk-bff-subscriptions/ARCHITECTURE.md) |
| `cdk-modulith-core`     | [`CONTEXT.md`](../repos/cdk-modulith-core/CONTEXT.md)     | [`ARCHITECTURE.md`](../repos/cdk-modulith-core/ARCHITECTURE.md)     |

What each repository owns and its cross-repository contract are in [`repos.md`](../repos.md).

## What else can live on the repository axis

Both of these are **optional** and referenced from that service's `CONTEXT.md`, so the always-loaded
surface stays short and the depth loads on demand.

| File                              | Holds                                                                                               | Decision                                                                     |
| --------------------------------- | --------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `repos/<service>/patterns/*.md`   | One mechanism per file, specific to this repository and not a rule others must follow               | [ADR-022](../methodology/ADR-022-documentation-placement-and-granularity.md) |
| `repos/<service>/ARCHITECTURE.md` | The internal building-block view (arc42 §5, C4 Component): where the parts live and how they relate | [ADR-026](../methodology/ADR-026-per-repo-architecture-view.md)              |

Add an `ARCHITECTURE.md` only where the internal structure is genuinely non-obvious — a monorepo with a
workspace graph, a modular monolith with closed modules, a layout that contradicts its framework's
defaults. Most services need only `CONTEXT.md`. Start from
[`_ARCHITECTURE_template.md`](_ARCHITECTURE_template.md), which carries the boundary: a runtime journey
belongs in `flows/`, a deployment topology in `infrastructure/`, an in-depth mechanism in
`patterns/`, and commands or conventions in `CONTEXT.md`.
