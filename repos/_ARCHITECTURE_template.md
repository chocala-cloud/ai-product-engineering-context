---
type: reference
scope: repo:<service-name>
section_path: arc42/§5-building-blocks
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# ARCHITECTURE.md — <service-name>

The **internal building-block view** (arc42 §5, C4 Component level) of this repository: where the
parts live and how they relate. Optional — add it only where the internal structure is genuinely
non-obvious (a monorepo workspace graph, a modular monolith with closed modules, a layout that
contradicts its framework's defaults). Most repositories need only `CONTEXT.md` (ADR-009, ADR-026).

Reference it from this repository's `CONTEXT.md` so the always-loaded surface stays short and this
depth loads on demand.

> One question, one file. If a section answers something else, it belongs in that question's home and
> this file links to it:
>
> | If you are writing…                       | It belongs in                     |
> | ----------------------------------------- | --------------------------------- |
> | An end-to-end runtime journey             | `flows/` (§6) — one flow per file |
> | Environments, clusters, deploy topology   | `infrastructure/` (§7)            |
> | How one mechanism works, in depth         | `repos/<repo>/patterns/`          |
> | Commands, conventions, forbidden, tooling | `repos/<repo>/CONTEXT.md`         |
> | The system and what talks to what         | `architecture/` (§3/§5) — ADR-023 |
>
> The test: if it is not "where does what live here, and how do the parts relate", it is not this file.

## Layout

The top-level structure and what each part is responsible for. Name the real directories and modules;
reference the live source rather than reproducing it (ADR-013).

## How the parts relate

The dependency or extension relationships between those parts — what may depend on what, and what is
forbidden from doing so. Prose first; add a diagram only after the prose says the same thing
(ADR-006). The diagram is a draw.io SVG next to this file, `ARCHITECTURE.drawio.svg` (ADR-028).

## Boundaries that must not break

The structural invariants a change here must preserve, and where they are enforced (a build plugin, an
architecture test, a lint rule). Link the deeper explanation in `repos/<repo>/patterns/` rather than
explaining the mechanism here.

## Related decisions

The ADRs and patterns that constrain this structure, as repo-relative links.
