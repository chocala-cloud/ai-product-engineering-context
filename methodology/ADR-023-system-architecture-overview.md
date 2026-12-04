---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-12-04
status: proposed
tags:
  [
    arc42,
    c4,
    system-context,
    container,
    architecture-overview,
    system-landscape,
    placement,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-002-arc42-structure.md,
    methodology/ADR-003-c4-model.md,
    methodology/ADR-013-content-origin.md,
    methodology/ADR-021-bounded-contexts-vs-repositories.md,
    methodology/ADR-022-documentation-placement-and-granularity.md,
    repos.md,
    architecture/README.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
  ]
---

# ADR-023: System Architecture Overview Home (arc42 §3/§5 — the system context + container landscape)

**Status:** Proposed
**Date:** 2026-09-24

> Amended on 2026-12-04 by [ADR-028](ADR-028-diagrams-drawio-svg.md): a view's diagram is a draw.io SVG next to its document, no longer Mermaid; the views and their placement are unchanged.

## Context

There was no home for the one diagram every reader asks for first: **the whole system and how its components communicate** — "what talks to what". `methodology/ADR-002-arc42-structure.md` maps content to arc42 folders and `methodology/ADR-003-c4-model.md` adopts C4 (Context / Container / Component) as the altitude model, but the **system-level C4 Context (arc42 §3) and Container (arc42 §5, level 1) views** had no folder, and the gap was already noticed in the repository this method was adopted from, whose system map (`repos.md`) explicitly deferred "the full C4 Context + Container diagram … to a dedicated system architecture overview (arc42 §3/§5) — home to be confirmed".

None of the existing folders fits this view:

- **`repos.md`** (§1/§5) is the **index** — "what exists" (a list of services and their contract links), not "what talks to what". Its authors deliberately kept the full diagram out of it.
- **`integrations/`** (§3) is **one external system per file** (how we authenticate, what we use), not a whole-system landscape.
- **`data-models/`** (§5) is **one domain entity per file**, not the container-level building-block view.
- **`infrastructure/`** (§7) is the **deployment** topology — where components run (clusters, networks, environments) — a different question from the logical landscape.
- **`patterns/`** (§8) documents the **rules** (e.g. the protocol every component uses to talk to another), not the topology.
- **`flows/`** (§6) documents **per-journey runtime** behaviour, not the static, whole-system picture.

`methodology/ADR-002-arc42-structure.md` constrains us in two directions at once: folders **follow the arc42 mapping and are not added ad hoc**, yet each arc42 concern **must have a home**. The §3/§5 system view is a genuine arc42 concern with no home, so introducing a folder is itself a methodology decision — recorded here rather than created silently.

## Decision

Introduce a top-level **`architecture/`** folder as the home for the system-level architecture overview — the C4 **Context** (arc42 §3) and **Container** (arc42 §5, level 1) landscape, i.e. the system, its external actors, and how its components communicate.

- **Altitude: Context/Container only** (`methodology/ADR-003-c4-model.md`). The modules _inside_ a container are Component-level and stay on the repository axis (`repos/<repo>/CONTEXT.md`) and in `data-models/` — they are not redrawn here.
- **Atomic: one view per file** (`methodology/ADR-006-writing-conventions.md`): `architecture/system-context.md` (the system + external actors, §3) and `architecture/system-landscape.md` (the internal containers and their connections, §5). Start with one and add the other when needed (arc42 "everything is optional").
- **`type: reference`** in frontmatter — no new document type is introduced (same choice `repos.md` already makes), so the type enum and the validators are untouched.
- **Prose-first, then the diagram** (`methodology/ADR-003-c4-model.md`, `methodology/ADR-006-writing-conventions.md`): every diagram is accompanied by prose conveying the same information; the diagram is a draw.io SVG next to the document (`methodology/ADR-028-diagrams-drawio-svg.md`).
- **Reference, never copy** (`methodology/ADR-013-content-origin.md`): contracts and config stay in `repos.md` / the owning service; `architecture/` links them.
- **Distinguish current vs target** explicitly: a planned-but-unimplemented component (e.g. event streaming) is marked as such, never drawn as if live.

This sits cleanly between the neighbours and does not absorb them: `repos.md` stays the index ("what exists"); `architecture/` is the relationship view ("what talks to what"); `infrastructure/` keeps the deployment view (§7); `integrations/` keeps one-external-system-per-file (§3); `patterns/` keeps the communication rule (§8); `flows/` keeps per-journey runtime (§6). This is consistent with `methodology/ADR-021-bounded-contexts-vs-repositories.md` (repository ≈ C4 container) and `methodology/ADR-022-documentation-placement-and-granularity.md` (one concern, one home).

## Alternatives Considered

### Alternative A: Put the diagram in `repos.md`

- **Description:** Keep the full Context + Container diagram in the existing system map.
- **Pros:** No new folder; one file to open for "the system".
- **Cons:** `repos.md` is an **index** (a per-service list with contract links); a heavy landscape dilutes that purpose, and its own authors already deferred the diagram out of it.
- **Rejected because:** Index and landscape are different artifacts with different altitudes; conflating them degrades both.

### Alternative B: Put it in `infrastructure/` (§7)

- **Description:** Treat "how the infra components communicate" as a deployment concern.
- **Pros:** A home already exists; the words "infra" and "components" suggest it.
- **Cons:** §7 is the **deployment** topology — _where_ things run (nodes, networks, environments). The logical "_what talks to what_" is §3/§5; merging them mixes two altitudes.
- **Rejected because:** Deployment (§7) answers a different question than the logical landscape (§3/§5); a deployment diagram remains welcome in `infrastructure/` as a separate view.

### Alternative C: Put it in `integrations/` (§3)

- **Description:** Use the §3 folder, since Context is arc42 §3.
- **Pros:** §3 is genuinely the Context section.
- **Cons:** `integrations/` is scoped to **one external system per file** (`methodology/ADR-022-documentation-placement-and-granularity.md`), not a whole-system overview.
- **Rejected because:** Wrong granularity — a landscape is not a per-integration document.

### Alternative D: Prose-only in `repos.md`, no dedicated diagram

- **Description:** Describe the landscape in text and skip the diagram.
- **Pros:** No diagram maintenance; maximally agent-friendly.
- **Cons:** A whole-system landscape is exactly where a Context/Container diagram earns its keep for human readers (`methodology/ADR-003-c4-model.md`).
- **Rejected because (partial merge):** We keep prose-first, but add the diagram alongside it — not instead of it.

### Alternative E: A root-level file, no folder

- **Description:** Drop `system-landscape.md` at the repo root next to `repos.md`.
- **Pros:** No new folder.
- **Cons:** `methodology/ADR-002-arc42-structure.md` keeps the taxonomy in arc42-mapped folders; a bare root file with no README/template breaks the established shape, and a second §5 view (`system-context.md`) would have nowhere consistent to go.
- **Rejected because:** A small folder with a README and template is the consistent, scalable fit.

## Consequences

### Positive

- A single, predictable home for the system landscape; readers and agents start the "big picture" in one place.
- The index (`repos.md`) stays lean and the per-folder concerns stay un-conflated.
- Consistent with arc42 (§3/§5) and C4 (Context/Container) and with the two-axes model (`methodology/ADR-021-bounded-contexts-vs-repositories.md`).

### Negative

- One more top-level folder to learn (mitigated by its README and `_template.md`).
- The landscape must be kept in sync with `repos.md` and reality; without a marked current-vs-target split it silently rots (freshness, `methodology/ADR-016-freshness-review-gate.md`).

### Constraints Introduced

- `architecture/` holds **only** system-level §3 (Context) and §5-level-1 (Container) views; per-entity §5 stays in `data-models/`, per-repo detail in `repos/<repo>/CONTEXT.md`.
- One view per file; `type: reference`; **prose-first + a draw.io SVG** (`methodology/ADR-003-c4-model.md`, `methodology/ADR-006-writing-conventions.md`, `methodology/ADR-028-diagrams-drawio-svg.md`).
- Deployment topology (§7) stays in `infrastructure/`; per-external-system detail (§3) stays in `integrations/`; the communication rule (§8) stays in `patterns/`; per-journey runtime (§6) stays in `flows/`.
- Contracts and config are **referenced, never copied** (`methodology/ADR-013-content-origin.md`).
- Current versus target state must be visually and textually distinguished.

## References

- [arc42 §3 Context and Scope](https://docs.arc42.org/section-3/) and [§5 Building Block View](https://docs.arc42.org/section-5/)
- [C4 model — System Context and Container diagrams](https://c4model.com/)
- `methodology/ADR-002-arc42-structure.md` (arc42 folder mapping) · `methodology/ADR-003-c4-model.md` (C4 altitude; repository ≈ container)
- `methodology/ADR-013-content-origin.md` (reference, never copy) · `methodology/ADR-021-bounded-contexts-vs-repositories.md` (the two axes) · `methodology/ADR-022-documentation-placement-and-granularity.md` (one concern, one home)
- `repos.md` (the system index) · `architecture/README.md`
