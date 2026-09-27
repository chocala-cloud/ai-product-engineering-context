---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    arc42,
    documentation-structure,
    methodology,
    architecture-documentation,
    taxonomy,
    templates,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-003-c4-model.md,
    methodology/ADR-004-adrs-immutable.md,
  ]
---

# ADR-002: arc42 as the Documentation Structure

**Status:** Proposed
**Date:** 2026-09-24

## Context

A context repository needs an agreed organizing structure. Where does "how authentication works" go, versus "why we chose PostgreSQL," versus "what a Tenant is"? Without a shared taxonomy, every contributor invents their own folders, documents pile up inconsistently, and both humans and AI assistants struggle to _find_ existing information or _decide where to place_ new information. The structure is not cosmetic — it is what makes a multi-author corpus navigable as it grows.

arc42 is the most widely used template for software architecture documentation. Created by Gernot Starke and Peter Hruschka in 2005, it is open-source, language- and tool-agnostic, and defines twelve sections: (1) introduction and goals, (2) constraints, (3) context and scope, (4) solution strategy, (5) building-block view, (6) runtime view, (7) deployment view, (8) cross-cutting concepts, (9) architecture decisions, (10) quality requirements, (11) risks and technical debt, (12) glossary. It reached its 20th anniversary in 2025 and remains actively maintained and recommended in 2026, including explicit community guidance to pair arc42 documentation with an AGENTS.md entry point for AI consumption.

A key arc42 principle is "everything is optional": you fill the sections that are relevant and leave the rest empty. The structure has value even when some compartments are empty — the cabinet metaphor.

## Decision

Adopt arc42's twelve sections as the canonical taxonomy for this repository, mapped onto folders rather than a single document (because we describe a multi-repo, polyglot architecture, not a single system). The mapping is, for example: a repositories map and building blocks → arc42 §1/§5; end-to-end flows → §6 runtime; decisions → §9; data models → §5; cross-cutting patterns → §8; infrastructure → §7; integrations → §3; glossary → §12; risks → §11.

Every document declares its arc42 section in YAML frontmatter (`section_path`), so its altitude and category are explicit to humans and agents. We apply the principle that empty sections are acceptable — we do not manufacture content to fill the template.

The rationale: arc42 gives a proven, recognizable structure for free. Anyone familiar with it — including AI agents trained on the large body of public arc42-structured documentation — immediately knows where to look and where to contribute, which eliminates repeated "where does this go?" decisions and keeps the corpus coherent.

## Alternatives Considered

### Alternative A: Diátaxis (tutorials / how-to / reference / explanation)

- **Description:** Daniele Procida's documentation framework that organizes content by user need into four modes.
- **Pros:** Excellent for product and user documentation and for onboarding; very clear separation of content types; widely adopted in developer-docs teams.
- **Cons:** It organizes around a _learning journey for users of a tool/product_, not around _describing a system's architecture_ to engineers and agents. It has no first-class home for architecture decisions, runtime flows, deployment, quality requirements, or cross-cutting concerns; forcing architecture content into "how-to/reference/explanation" buckets distorts it.
- **Rejected because:** It optimizes the wrong axis. (It remains a good fit for onboarding guides and how-to material that can live alongside this repo.)

### Alternative B: C4 model alone, as the whole structure

- **Description:** Use C4's Context / Container / Component / Code levels as the entire organizing scheme.
- **Pros:** Simple, visual, and excellent for decomposing a system.
- **Cons:** C4 is a _visualization and altitude_ model, not a documentation taxonomy. It has no place for decisions, quality requirements, risks, glossary, or integrations — it describes structure but not the surrounding context that makes documentation useful.
- **Rejected because:** It is too narrow on its own. We adopt C4 deliberately, but _as the depth model inside_ arc42 — see `methodology/ADR-003-c4-model.md`.

### Alternative C: ISO/IEC/IEEE 42010

- **Description:** The formal international standard for architecture description (stakeholders, concerns, viewpoints, views, correspondence rules).
- **Pros:** Rigorous, standardized vocabulary; valuable in regulated or contractual environments where conformance matters.
- **Cons:** Heavy, abstract, and process-oriented; high ceremony; not optimized for fast-moving engineering teams or for AI consumption. arc42 is, in practice, a pragmatic and concrete instantiation of the same ideas the standard describes abstractly.
- **Rejected because:** The ceremony is disproportionate to the goal, and arc42 already aligns with 42010's concepts at a fraction of the overhead.

### Alternative D: TOGAF / a formal enterprise-architecture framework

- **Description:** An enterprise architecture framework (Architecture Development Method, Architecture Content Framework).
- **Pros:** Comprehensive enterprise governance; explicitly aligns IT with business strategy across an organization.
- **Cons:** Its scope is enterprise architecture and governance, not software-architecture-for-a-system; it is very heavy and aimed at architecture boards, not engineers and coding agents. Using it for a context repository is a category and scale mismatch.
- **Rejected because:** Wrong scale and wrong audience.

### Alternative E: Ad-hoc / homegrown folder structure

- **Description:** Invent our own folders as needs arise, with no external template.
- **Pros:** Maximum flexibility; no specific scheme to learn; can be shaped exactly to today's needs.
- **Cons:** No shared mental model; structure diverges across contributors; relitigates "where does this go?" repeatedly; reinvents a solved problem; and it is not recognizable to AI agents trained on industry conventions, so they cannot rely on it to locate information.
- **Rejected because:** arc42 provides a proven structure at no cost; ad-hoc trades short-term flexibility for long-term inconsistency.

## Consequences

### Positive

- A recognizable, proven taxonomy with a clear home for each kind of knowledge.
- `section_path` frontmatter enables navigation and filtering for humans and agents.
- Agents and engineers trained on arc42 already know where to look and where to add.
- "Everything is optional" keeps the structure lightweight; sparse sections are fine.

### Negative

- Contributors must learn the section mapping (mitigated by the README and templates).
- Because we adapt arc42 to a multi-repo layout, our mapping is not vanilla arc42 and must be documented (in `AGENTS.md` and the README).
- Some sections (e.g., quality requirements) may stay sparse early on.

### Constraints Introduced

- New document types must map to an arc42 section or explicitly justify an extension.
- The folder taxonomy follows the arc42 mapping; folders are not added ad hoc.
- C4 is used as the depth/altitude model _within_ this structure — see `methodology/ADR-003-c4-model.md`.

## References

- [arc42 overview](https://arc42.org/overview) and [arc42 documentation](https://docs.arc42.org/home/)
- [arc42 — 20 years and our ecosystem](https://arc42.org/20yrs-ecosystem) (first presented 2005 by Starke & Hruschka; 20th anniversary 2025)
- [arc42 — After the 12 chapters: keep your docs alive (2026)](https://blog.hompus.nl/2026/02/25/arc42-after-the-12-chapters/)
- [Diátaxis documentation framework](https://diataxis.fr/)
- [ISO/IEC/IEEE 42010 — Architecture description](https://www.iso-architecture.org/42010/)
- [TOGAF — The Open Group](https://www.opengroup.org/togaf)
- `methodology/ADR-003-c4-model.md`
