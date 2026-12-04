---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-12-04
status: proposed
tags: [c4-model, diagrams, altitude, drawio, methodology, visualization]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-002-arc42-structure.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
  ]
---

# ADR-003: C4 Model as the Altitude and Visualization Hierarchy

**Status:** Proposed
**Date:** 2026-09-24

> Amended on 2026-12-04 by [ADR-028](ADR-028-diagrams-drawio-svg.md): diagrams are draw.io SVGs with the diagram embedded, no longer Mermaid. The C4 levels below are unchanged.

## Context

arc42 (see `methodology/ADR-002-arc42-structure.md`) tells us _where_ things go, but not _how to think about depth_: how to move from "the whole system and its external actors" down to "the modules inside one service." Without a shared notion of altitude, diagrams and prose drift in detail — some documents are too granular, others too vague — and a reader (human or AI) cannot tell what level a given document operates at. Mixed altitude is a primary cause of architecture documentation becoming noise.

The C4 model, created by Simon Brown, provides exactly this depth hierarchy. It defines four levels of abstraction: **Context** (the system and its external actors and users), **Container** (deployable/runnable units — services, databases, queues, front-ends), **Component** (the modules inside a container), and **Code** (classes and functions). Each level zooms one step deeper, and the guiding principle is "different diagrams for different audiences." C4 diagrams can be expressed as text via Mermaid or the Structurizr DSL, which keeps them diffable and version-controllable.

## Decision

Adopt C4 as the altitude hierarchy for both diagrams and prose depth across the repository. High-level documents (the repositories map, end-to-end flows) operate at the Context/Container level; detailed documents (data models, per-repo context) operate at the Component level. We generally stop at Component: the Code level lives in the code itself, which AI assistants and engineers read directly — duplicating it here would only create drift.

Diagrams are draw.io SVGs with the diagram embedded, editable in draw.io and versioned in Git (`methodology/ADR-028-diagrams-drawio-svg.md`, which replaced this record's original choice of Mermaid), and are always accompanied by prose that conveys the same information (see `methodology/ADR-006-writing-conventions.md`). This altitude model maps naturally to progressive disclosure: a reader or agent starts at Context and drills down only as far as the task requires.

## Alternatives Considered

### Alternative A: Full UML

- **Description:** The Unified Modeling Language and its full suite of diagram types (class, sequence, component, deployment, state, etc.).
- **Pros:** Highly expressive; standardized; broad tooling support.
- **Cons:** Heavyweight and notation-dense; teams rarely keep the full set current, so it drifts; it over-specifies; and as agent context it has poor signal-to-noise. Most of its diagram types are not needed to understand a system at the level this repo targets.
- **Rejected because:** Ceremony and drift outweigh the expressiveness. (A one-off UML sequence diagram may still be used to clarify a specific flow.)

### Alternative B: 4+1 architectural view model (Kruchten)

- **Description:** Philippe Kruchten's model of logical, development, process, and physical views, tied together by scenarios.
- **Pros:** Well established; explicitly multi-stakeholder.
- **Cons:** It predates and conceptually overlaps C4 but is more abstract and less prescriptive about _levels of zoom_; it is less intuitive for engineers and has a weaker text-rendering/tooling story. arc42's runtime and deployment views already cover the "process/physical" needs it emphasizes.
- **Rejected because:** C4's nested zoom is clearer and more practical for our audience.

### Alternative C: ArchiMate

- **Description:** An enterprise architecture modeling language with business, application, and technology layers.
- **Pros:** Rich, standardized enterprise modeling.
- **Cons:** Enterprise-architecture scope and complexity; steep learning curve; overkill for describing software/system architecture; not engineer- or agent-friendly.
- **Rejected because:** Wrong scope and weight — the same objection as a formal EA framework.

### Alternative D: Ad-hoc boxes-and-arrows diagrams

- **Description:** Draw whatever makes sense for each diagram, with no underlying model.
- **Pros:** Fast and flexible; no learning curve.
- **Cons:** Inconsistent altitude and notation across documents; a "box" has no shared meaning; readers and agents cannot infer the level being described; coherence is hard to maintain as the repo grows.
- **Rejected because:** C4 provides consistency for almost no additional cost.

### Alternative E: Prose-only, no diagram model

- **Description:** Describe architecture purely in text, with no structured visual model at all.
- **Pros:** Maximally friendly to AI consumption (text is what agents read); zero diagram maintenance.
- **Cons:** Humans lose the fast visual overview; some structural relationships are far clearer as a picture; and there is no shared altitude vocabulary to keep prose depth consistent.
- **Rejected because (partial merge):** We keep prose-first (`methodology/ADR-006-writing-conventions.md`), but C4-structured Mermaid diagrams add cheap human value without sacrificing the prose that agents rely on. This is adopted _alongside_ prose, not instead of it.

## Consequences

### Positive

- Consistent altitude across documents; it is clear which level any document targets.
- Maps directly onto progressive disclosure — top-down navigation for humans and agents.
- Every diagram can be edited in draw.io and its only source is in Git (`methodology/ADR-028-diagrams-drawio-svg.md`).

### Negative

- Contributors must internalize the four levels (low cost).
- Occasional debate over "is this Container or Component?" (mitigated by treating the level as a guide, not a law).
- The Code level is intentionally omitted here (acceptable — the code is the source of truth for it).

### Constraints Introduced

- Diagrams are draw.io SVGs with the diagram embedded (`methodology/ADR-028-diagrams-drawio-svg.md`) and must be accompanied by prose (`methodology/ADR-006-writing-conventions.md`).
- Documents declare or clearly imply their C4 level.
- The Code level is delegated to the codebase and not duplicated in this repository.

## References

- [C4 model (Simon Brown)](https://c4model.com/)
- [C4 diagrams in Mermaid](https://mermaid.js.org/syntax/c4.html) (officially experimental — syntax may change)
- [Structurizr DSL](https://structurizr.com/dsl)
- Kruchten, "The 4+1 View Model of Architecture" (IEEE Software, 1995)
- [ArchiMate — The Open Group](https://www.opengroup.org/archimate-forum)
- `methodology/ADR-002-arc42-structure.md`
