---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    arc42,
    granularity,
    atomicity,
    glossary,
    data-models,
    flows,
    integrations,
    patterns,
    repo-axis,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-002-arc42-structure.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-021-bounded-contexts-vs-repositories.md,
  ]
---

# ADR-022: Documentation Placement and Granularity (arc42 section per concern; repo-specific patterns on the repo axis)

**Status:** Proposed
**Date:** 2026-09-24

## Context

`methodology/ADR-002-arc42-structure.md` maps content to arc42 folders and `methodology/ADR-006-writing-conventions.md` mandates atomicity ("one subject per file"), but two things were left implicit, and the gap produced real drift while documenting the first service in the repository this method was adopted from:

1. **Which arc42 slice each per-context concern belongs to.** The first glossaries grew into per-module _dossiers_ that mixed §12 vocabulary with a §5 domain overview, §6 lifecycle/behaviour and a cross-context relationship narrative. A glossary stopped being a disambiguation tool and became a module description.
2. **Where a pattern that is specific to one repository is documented.** A modular monolith typically has internal mechanisms (a transactional **outbox**/event-driven model, **in-process inter-module communication** via named module interfaces and ports) that are _not_ rules other repositories must follow. `methodology/ADR-021-bounded-contexts-vs-repositories.md` separates the domain and repository axes and `methodology/ADR-009-context-md-agent-skills.md` anticipates progressive disclosure beyond `CONTEXT.md`, but neither states explicitly where a repo-specific pattern lives.

This ADR makes both explicit so the structure stays unambiguous as content scales, without re-opening the accepted ADRs.

## Decision

**1. One concern, one arc42 home.** Per-context knowledge is split across arc42 sections and not conflated:

- **§12 `glossary/<context>.md`** — _only_ the Ubiquitous Language: a term→definition table plus the named states/types that are themselves vocabulary. No overview, no behaviour, no relationship narrative (reaffirms `methodology/ADR-005-glossary-ubiquitous-language.md` and `methodology/ADR-021-bounded-contexts-vs-repositories.md`).
- **§5 `data-models/<entity>.md`** — the domain model, **one entity/aggregate per file** (ADR-006 atomicity).
- **§6 `flows/<flow>.md`** — runtime behaviour, **one flow per file**. A flow may be an intra-context lifecycle (e.g. _subscription cancellation_) or a cross-repository journey (e.g. _create-subscription_); both are valid.
- **§3 `integrations/<system>.md`** — **one external system per file**.
- Cross-context **homonyms/relationships** → the glossary **Context Map** (`glossary/README.md`).

**2. Top-level `patterns/` is system-wide only.** It holds cross-cutting patterns that apply **across repositories** — rules a feature must follow system-wide (e.g. "HTTP REST is the standard communication between components/repos").

**3. Repo-specific patterns live on the repository axis.** A pattern that is specific to a single repository — a framework/internal mechanism other repositories are **not** required to follow (e.g. a modular monolith's outbox/event-driven mechanism and its in-process inter-module communication) — is documented under **`repos/<repo>/patterns/*.md`**, atomic (one pattern per file), and **referenced from `repos/<repo>/CONTEXT.md`** (progressive disclosure, `methodology/ADR-009-context-md-agent-skills.md`). It is not placed in top-level `patterns/`. A pattern is "repo-specific" only if it is not a mandatory cross-cutting rule for other repositories.

## Alternatives Considered

### Alternative A: Leave granularity implicit (rely on ADR-006 alone)

- **Description:** Trust atomicity without naming which arc42 slice each concern belongs to.
- **Pros:** Nothing new to write.
- **Cons:** It is exactly what allowed the first glossaries to drift into per-module dossiers; "where does the overview/behaviour/relationship go?" stayed ambiguous.
- **Rejected because:** The ambiguity already caused rework; making the slice explicit is cheap and prevents recurrence.

### Alternative B: Put repo-specific patterns in top-level `patterns/`, scoped `repo:<service>`

- **Description:** Keep all patterns in one folder, distinguishing reach by `scope`.
- **Pros:** One place to look for "patterns".
- **Cons:** Top-level `patterns/` is the **system-wide** cross-cutting surface (the rules every repo follows); mixing repo-scoped patterns there conflates the two axes (`methodology/ADR-021-bounded-contexts-vs-repositories.md`) and dilutes that surface.
- **Rejected because:** Repo-specific = repository axis; system-wide = `patterns/`. Keeping them separate keeps each surface meaningful.

### Alternative C: Fold repo-specific patterns into `repos/<repo>/CONTEXT.md`

- **Description:** Document the outbox/inter-module mechanisms inside `CONTEXT.md`.
- **Pros:** No new files.
- **Cons:** `CONTEXT.md` is the short (~150-line) entry point (ADR-009); a full pattern explanation does not fit and would bloat it.
- **Rejected because:** `CONTEXT.md` should stay a high-signal entry point that **references** the deeper pattern docs (progressive disclosure).

### Alternative D: One file per bounded context for data-models/flows (coarse-grained)

- **Description:** One `data-models/<context>.md` and one `flows/<context>.md` per context.
- **Pros:** Fewer files.
- **Cons:** Violates ADR-006 atomicity; harms findability, reuse and freshness; recreates the dossier problem one level down.
- **Rejected because:** Atomicity (one entity / one flow per file) is the established rule.

## Consequences

### Positive

- Each artifact has exactly one home; the glossary stays a true §12 disambiguation tool.
- Repo-specific implementation knowledge has a clear, atomic home that does not bloat `CONTEXT.md` and does not pollute the system-wide `patterns/` surface.
- Granularity is predictable as the corpus grows (one entity / one flow / one integration / one pattern per file).

### Negative

- More, smaller files.
- Contributors must know which arc42 slice a piece of knowledge belongs to (mitigated by this ADR, the templates, and the per-folder READMEs).

### Constraints Introduced

- Glossary files hold **only** §12 vocabulary; a context's overview/model belongs in `data-models/` (§5), its behaviour in `flows/` (§6), its cross-context relationships in the glossary Context Map.
- `data-models/`: one entity/aggregate per file. `flows/`: one flow per file (intra-context lifecycle or cross-repo journey). `integrations/`: one external system per file.
- Top-level `patterns/` is **system-wide only**.
- Repo-specific patterns live under `repos/<repo>/patterns/*.md`, atomic, referenced from `CONTEXT.md`; a pattern is repo-specific only if it is not a mandatory cross-cutting rule for other repositories.

## References

- `methodology/ADR-002-arc42-structure.md` (arc42 folder mapping) · `methodology/ADR-005-glossary-ubiquitous-language.md` (glossary per bounded context)
- `methodology/ADR-006-writing-conventions.md` (atomicity, one subject per file) · `methodology/ADR-009-context-md-agent-skills.md` (CONTEXT.md + progressive disclosure)
- `methodology/ADR-013-content-origin.md` (reference, never copy) · `methodology/ADR-021-bounded-contexts-vs-repositories.md` (the two axes)
