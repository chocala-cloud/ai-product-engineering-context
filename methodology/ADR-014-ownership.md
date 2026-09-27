---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    ownership,
    accountability,
    definition-of-done,
    governance,
    custodian,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-017-feature-lifecycle.md,
    methodology/ADR-016-freshness-review-gate.md,
  ]
---

# ADR-014: Ownership — Change-Driven Responsibility, Domain Accountability by Team, Platform as Custodian

**Status:** Proposed
**Date:** 2026-09-24

## Context

A context repository's value collapses the moment it goes stale, and that is the top risk for this initiative. Staleness is fundamentally an ownership problem — but a cross-cutting delivery structure makes the naive ownership models fail.

Delivery work falls into three cells. They are **roles**, not necessarily three separate teams — in a small organization one team wears several of these hats, and the rule below still applies:

- **Feature Teams** — build new features for tenants to adopt.
- **Professional Services** — client continuity; implement and adapt features per tenant.
- **Platform** — cross-platform features and platform improvements; the custodian of this repository.

Two facts shape the decision:

1. **Work is cross-cutting; no repository belongs to a single cell.** A `CODEOWNERS`-by-repository model has nothing to map to.
2. **The repository is curated by Platform, but its upkeep must not be Platform's alone.** Each cell is led on the business side by a Product Owner / designer, and each cell's knowledge must flow into the repository.

This ADR defines **who** is responsible and accountable. The concrete mechanisms that _enforce_ the updates (the CI merge-gate and the epic Definition-of-Done gate) live in `methodology/ADR-017-feature-lifecycle.md`; the staleness backstop lives in `methodology/ADR-016-freshness-review-gate.md`.

## Decision

### Responsible — change-driven ("you change it, you document it")

Whoever changes the system updates the repository, and that update is a **mandatory part of the feature epic's Definition of Done**. There is no separate documentation team. The update lives in the same epic and PR flow as the change itself (`methodology/ADR-001-docs-as-code.md`). This ADR establishes the _responsibility_; how it is enforced is `methodology/ADR-017-feature-lifecycle.md`.

### Accountable — by the layer where the change lands, owned by that cell's PO

Accountability follows where the work actually lands:

- Platform already supports it and only the feature is built → **Feature Teams**.
- An already-built feature is adapted/customized/abstracted for a tenant, within what the platform supports → **Professional Services**.
- The change needs a platform capability or abstraction (for example a shared scheduling capability, or a grouping abstraction every tenant can use) → **Platform**.

The accountable cell's PO answers for that domain's content being correct and current. This same rule indicates _which area of the repo_ is touched (a feature flow versus a platform capability/pattern). For a feature that spans cells, the cell whose layer the change requires work in is accountable; if it requires platform capability, Platform is accountable.

### Custodian of the "how" — Platform

Platform owns the **methodology, templates, structure, and the cross-cutting commons** (patterns, infrastructure, communication, security, glossary, `AGENTS.md`) — not the content of every domain. This replaces a rotating steward with a fixed, natural custodian: Platform bootstrapped the repo and owns the cross-cutting concerns. Standards (frontmatter, links, freshness) are enforced by CI, not by a human reviewer (`methodology/ADR-016-freshness-review-gate.md`).

### Backfill of existing content

Initial content for what already exists is filled by the cell with the domain knowledge; Platform seeds the structure and the commons. This is a bounded one-time effort coordinated by the cells' POs.

## Alternatives Considered

### Alternative A: CODEOWNERS by repository / team

- **Description:** Map ownership to repositories or subtrees via `CODEOWNERS`.
- **Pros:** Enforced reviewer routing; scales where repositories map cleanly to teams.
- **Cons:** Where no repository belongs to a single cell and work is cross-cutting, the mapping does not exist; forcing it creates friction without value.
- **Rejected because:** It does not fit the org's cross-cutting structure.

### Alternative B: Rotating context steward to review standards

- **Description:** A person, rotating quarterly, reviews that standards are followed.
- **Pros:** A single named accountable person; rotation spreads knowledge.
- **Cons:** Reviewing standards is mechanical and better done by CI; the role becomes a bottleneck or rubber stamp and adds human overhead; the cells' POs already form a leadership layer.
- **Rejected because:** Standards are automatable; the role adds friction without value.

### Alternative C: A single owner = Platform

- **Description:** Platform owns the whole repository, since it bootstrapped it.
- **Pros:** Consistency; one accountable cell.
- **Cons:** Upkeep would fall on one cell for content it does not own; bus-factor risk; the other cells disengage from their own domains.
- **Rejected because:** Maintainability must be shared, not Platform-only.

### Alternative D: A dedicated documentation / tech-writer team

- **Description:** A separate team owns and writes the repository.
- **Pros:** Consistent voice and quality.
- **Cons:** Separates the documentation from the people who hold the domain knowledge; the team becomes a bottleneck without domain depth; the cells disengage from their own domains.
- **Rejected because:** Ownership must sit with the cells that hold the knowledge.

### Alternative E: Collective ownership with no explicit accountability

- **Description:** "Everyone owns it"; anyone updates anything, no assigned accountability.
- **Pros:** Zero process.
- **Cons:** Diffusion of responsibility leads to drift — the top risk; the classic tragedy of the commons.
- **Rejected because:** It guarantees staleness.

## Consequences

### Positive

- Maintainability is shared across the cells, not Platform-only.
- Accountability matches where work actually lands — no artificial repo-to-team mapping.
- Responsibility lives in the existing epic/PR workflow (Definition of Done), not a separate process.
- Platform owns the commons it is naturally closest to.

### Negative

- Cross-cell features require applying the layer rule case by case.
- This ownership only produces fresh docs if the enforcement mechanism (`methodology/ADR-017-feature-lifecycle.md`) is actually in place — otherwise the responsibility is mere goodwill.

### Constraints Introduced

- Updating the repository is part of every feature epic's Definition of Done.
- Accountability is assigned by the layer where the change lands, owned by that cell's PO.
- Platform is custodian of the methodology, structure, and commons.
- Standards (frontmatter, links, freshness) are CI-enforced, not human-reviewed.

## References

- `methodology/ADR-017-feature-lifecycle.md` (how the updates are enforced)
- `methodology/ADR-016-freshness-review-gate.md` (staleness backstop and routing)
- `methodology/ADR-001-docs-as-code.md` (docs change in the same flow as code)
- [Scrum Guide — Definition of Done](https://scrumguides.org/scrum-guide.html#the-increment)
