---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [arc42, c4, building-blocks, repo-axis, placement, granularity, methodology]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-022-documentation-placement-and-granularity.md,
    methodology/ADR-023-system-architecture-overview.md,
    repos/README.md,
  ]
---

# ADR-026: Per-repository architecture view (arc42 §5 Component level) lives in `repos/<repo>/ARCHITECTURE.md`

**Status:** Proposed
**Date:** 2026-09-24

## Context

Two accepted decisions, read together, leave one concern homeless.

[ADR-023](ADR-023-system-architecture-overview.md) introduced `architecture/` for the system-level C4 **Context** and **Container** views and drew its own boundary explicitly: _"the modules inside a container are Component-level and stay on the repository axis (`repos/<repo>/CONTEXT.md`) and in `data-models/` — they are not redrawn here."_ So the internal structure of one repository is assigned to `CONTEXT.md`.

[ADR-009](ADR-009-context-md-agent-skills.md) then constrains what `CONTEXT.md` can be: _"kept short (≈150 lines), containing only high-signal, non-inferable content under the sections **Commands**, **Conventions**, **Forbidden**, and **Non-standard tooling**"_ — a shape chosen deliberately, on evidence that generic architectural overviews in an always-loaded context file add token cost without measurable benefit.

A Component-level building-block view — where the parts of one repository live and how they relate — is none of those four sections, and it does not fit a budget already spent on them. ADR-023 sends it to `CONTEXT.md`; ADR-009 says `CONTEXT.md` cannot hold it. The concern is real: a monorepo workspace or a modular-monolith repository has an internal layout a newcomer must grasp before touching anything, and neither `patterns/` (which documents _mechanisms_, one per file) nor `data-models/` (one domain entity per file) answers "where does what live here".

The gap was already filled in practice before it was decided. In the repository this method was adopted from, a `repos/<repo>/ARCHITECTURE.md` existed at `status: current`, in a slot no ADR defined, for one of its fourteen documented repositories, with no template and no entry in `repos/README.md`. That is not an author improvising past the method — it is an author covering a hole the method leaves open. This ADR closes the hole, on the same terms ADR-023 used when it faced the same situation one altitude up: _"introducing a folder is itself a methodology decision — recorded here rather than created silently."_

The decision is **additive**. It neither edits nor supersedes ADR-023 or ADR-009 ([ADR-004](ADR-004-adrs-immutable.md)); it names the home that the two of them, together, imply is needed.

## Decision

The **Component-level building-block view of a single repository** lives at `repos/<repo>/ARCHITECTURE.md`.

- **Altitude: C4 Component, one repository** ([ADR-003](ADR-003-c4-model.md)). A repository is a C4 container ([ADR-021](ADR-021-bounded-contexts-vs-repositories.md)); this is the view _inside_ one. The system-wide Context and Container views stay in `architecture/` and are never redrawn here.
- **Optional, and only where it earns its place.** arc42's "everything is optional" applies: most repositories are served by `CONTEXT.md` alone. Add this file when the internal structure is genuinely non-obvious — a monorepo with a workspace graph, a modular monolith with closed modules, a repository whose layout contradicts its framework's defaults. Never as a matter of course, and never as a generic overview.
- **`type: reference`, `section_path: arc42/§5-building-blocks`, `scope: repo:<service>`.** No new document type, so the frontmatter enum and the validators are untouched — the same choice ADR-023 and `repos.md` already make.
- **Prose-first, then diagram** ([ADR-006](ADR-006-writing-conventions.md), [ADR-003](ADR-003-c4-model.md)): every diagram is paired with prose conveying the same information.
- **Reference, never copy** ([ADR-013](ADR-013-content-origin.md)): point at the live source; the file explains the shape, it does not reproduce it.
- **Referenced from `CONTEXT.md`**, so progressive disclosure holds ([ADR-009](ADR-009-context-md-agent-skills.md)): the always-loaded surface stays short and this depth loads on demand.

### The boundary — what this file is not

Declaring a slot without bounding it would recreate the failure [ADR-022](ADR-022-documentation-placement-and-granularity.md) was written to fix, where per-module glossaries grew into dossiers mixing §12 vocabulary with §5 structure and §6 behaviour. One concern, one home, still holds:

| Content                                                           | Belongs in                                          |
| ----------------------------------------------------------------- | --------------------------------------------------- |
| Where the parts live and how they relate; workspace/module layout | **`repos/<repo>/ARCHITECTURE.md`** — this file      |
| An end-to-end runtime journey, even one internal to the repo      | `flows/` (§6) — one flow per file                   |
| Where it runs: environments, clusters, deploy topology            | `infrastructure/` (§7)                              |
| How one mechanism works, in depth                                 | `repos/<repo>/patterns/` — one pattern per file     |
| Commands, conventions, forbidden actions, odd tooling             | `repos/<repo>/CONTEXT.md` (ADR-009's four sections) |
| A rule every repository must follow                               | `patterns/` (§8) — system-wide only                 |
| The system and what talks to what                                 | `architecture/` (§3/§5 level 1) — ADR-023           |

A section that answers a different question belongs in that question's home, with this file linking to it. The test is one sentence: **if it is not "where does what live in this repository, and how do the parts relate", it is not this file.**

## Alternatives Considered

### Alternative A: Redistribute the content and declare no slot

- **Description:** Push layout facts into `CONTEXT.md`, mechanisms into `repos/<repo>/patterns/`, runtime paths into `flows/`, and keep no per-repo architecture file.
- **Pros:** No new artifact; every existing home keeps its exact purpose; nothing to template or index.
- **Cons:** The structural view has nowhere to go. `CONTEXT.md` is capped at four sections and ≈150 lines by ADR-009, `patterns/` is one mechanism per file by ADR-022, and a workspace graph is neither. The reader who needs "how is this repository put together" would have to reassemble it from five files.
- **Rejected because:** It solves the placement question by deleting the concern rather than homing it, and the concern is real for monorepos and modular monoliths.

### Alternative B: Raise `CONTEXT.md`'s budget and add a fifth section

- **Description:** Amend the per-repo file to carry a Structure section, lifting the ≈150-line guidance.
- **Pros:** One file per repository; no new slot; progressive disclosure already points there.
- **Cons:** It contradicts ADR-009 on the evidence ADR-009 was decided on — that always-loaded context files degrade agent performance and that generic overviews are the low-signal part. `CONTEXT.md` is loaded whenever an agent works in that repository; a building-block view is exactly the content that should load on demand instead.
- **Rejected because:** It would require superseding ADR-009 to weaken the property that makes `CONTEXT.md` useful.

### Alternative C: A per-container file under `architecture/`

- **Description:** Keep all architecture views in one folder, one file per container.
- **Pros:** "Architecture" is one place to look; consistent with ADR-023's folder.
- **Cons:** ADR-023 states the opposite in terms: Component-level modules "are not redrawn here". It also splits a repository's documentation across two axes, against [ADR-021](ADR-021-bounded-contexts-vs-repositories.md) and [ADR-022](ADR-022-documentation-placement-and-granularity.md), which put repository-specific content on the repository axis.
- **Rejected because:** It contradicts an accepted decision explicitly, and would need to supersede ADR-023 rather than complete it.

### Alternative D: Leave it undeclared

- **Description:** Accept the existing file as a one-off and decide nothing.
- **Pros:** Zero work now.
- **Cons:** The next person documenting a repository cannot tell whether to copy the pattern; the file sits at `status: current` in a slot with no rules, no template, and no boundary, so it will drift into a dossier. This is the same drift ADR-022 recorded after documenting the first service.
- **Rejected because:** An undeclared slot is how the drift starts, and this repository's whole premise is that placement is decided, not improvised.

## Consequences

### Positive

- The Component-level view has one home, so a reader knows where to look and an author knows where to write.
- The gap between ADR-023 and ADR-009 is closed additively; neither is weakened, and `CONTEXT.md` keeps the short, high-signal shape its own evidence argued for.
- A per-repository architecture view, where one is written, is conforming content with a template and a boundary behind it, not an undeclared precedent.
- The boundary table makes the dossier failure mode explicit before it can recur across repositories.

### Negative

- One more optional artifact per repository, and one more judgement call ("is this repository's structure non-obvious enough?").
- The boundary is prose, not mechanical: no validator can tell a building-block view from a runtime journey, so it depends on review.
- The instance that prompted this decision did not respect the boundary — it carried a Request Path section (a §6 concern) and a Deploy Topology section (§7) — which shows the boundary is enforced by a curation pass at review, not by the template alone.

### Constraints Introduced

- `repos/<repo>/ARCHITECTURE.md` is the only home for a repository's Component-level building-block view, and it is **optional** — added only where the internal structure is genuinely non-obvious.
- It carries `type: reference`, `scope: repo:<service>`, `section_path: arc42/§5-building-blocks`, and is referenced from that repository's `CONTEXT.md`.
- It never holds a runtime journey (`flows/`), a deployment topology (`infrastructure/`), an in-depth mechanism (`repos/<repo>/patterns/`), or ADR-009's four `CONTEXT.md` sections.
- The system-level Context and Container views are never redrawn here; `architecture/` keeps them (ADR-023).
- New files start from `repos/_ARCHITECTURE_template.md`, and `repos/README.md` documents when to add one.

## References

- [`methodology/ADR-023-system-architecture-overview.md`](ADR-023-system-architecture-overview.md) (the Context/Container home, and the Component-level boundary this completes) · [`methodology/ADR-009-context-md-agent-skills.md`](ADR-009-context-md-agent-skills.md) (why `CONTEXT.md` cannot absorb it)
- [`methodology/ADR-022-documentation-placement-and-granularity.md`](ADR-022-documentation-placement-and-granularity.md) (one concern, one home; the dossier drift this bounds) · [`methodology/ADR-021-bounded-contexts-vs-repositories.md`](ADR-021-bounded-contexts-vs-repositories.md) (repository ≈ C4 container)
- [`methodology/ADR-003-c4-model.md`](ADR-003-c4-model.md) (the altitude model) · [`methodology/ADR-002-arc42-structure.md`](ADR-002-arc42-structure.md) (folders follow arc42, and every concern must have a home)
- [`methodology/ADR-006-writing-conventions.md`](ADR-006-writing-conventions.md) (prose-first, atomic) · [`methodology/ADR-013-content-origin.md`](ADR-013-content-origin.md) (reference, never copy) · [`methodology/ADR-004-adrs-immutable.md`](ADR-004-adrs-immutable.md) (why this completes rather than edits)
- [`repos/README.md`](../repos/README.md) (the repository axis) · [`repos/_ARCHITECTURE_template.md`](../repos/_ARCHITECTURE_template.md) (the template new files start from)
