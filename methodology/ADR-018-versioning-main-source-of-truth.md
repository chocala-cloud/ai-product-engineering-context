---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags: [versioning, main, agreed-design, source-of-truth, releases, methodology]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-017-feature-lifecycle.md,
    methodology/ADR-004-adrs-immutable.md,
  ]
---

# ADR-018: Versioning — `main` Is the Source of Truth for the Agreed Design

**Status:** Proposed
**Date:** 2026-09-24

## Context

A context repository needs a versioning model: does `main` always hold the truth, or do we tag/branch documentation snapshots per release? The naive answer — "`main` mirrors current reality" — breaks on two facts about this organization:

1. **`main` is not production.** `main` holds the latest merged state; production is whatever release tag is deployed. They are not the same.
2. **Releases are partial and per-repo.** A release may cover one repository, two, or several — there is no single platform-wide version. So there is no "platform release" that a documentation snapshot could correspond to.

A second distinction matters, because the repository holds two kinds of content with different temporal behavior:

- **Decisions** (ADRs/BDRs) — a forward-looking _log_. A decision is true the moment it is agreed and may describe design that is not yet implemented. A decision is never "stale"; it is superseded.
- **Descriptions** (patterns, flows, data models, repos map) — _current-state_. They describe how the system actually works.

Together these force a precise answer to _what truth the repository holds_ — and what it deliberately does not.

## Decision

**`main` is the single source of truth for the _agreed design_ — not a mirror of production bytes.**

- **Decisions lead.** BDRs/ADRs that must precede development land when agreed, before or during implementation. They are a forward-looking log; an accepted decision may describe agreed design not yet implemented.
- **Descriptions follow implementation.** patterns/flows/data-models/repos describe the agreed design _as implemented_ — i.e., "how it works today" — and are updated when a feature's implementation completes (the Definition-of-Done gate, `methodology/ADR-017-feature-lifecycle.md`). "How it works today" is _derived_ from the accumulated, implemented decisions.
- **The agreed-but-not-yet-implemented gap is read structurally.** If a decision exists but the descriptions do not yet reflect it, that decision is agreed but not yet implemented — the gap _is_ the signal. No "implementation status" field is added (it would also fight ADR immutability); tracking in-flight work is the feature epic's job (GitHub Issues / Projects), not this repository's.
- **No documentation branches or tags per release.** Releases are partial and per-repo, so there is no platform-wide release a documentation snapshot could correspond to — per-release doc versioning would be fiction. Document lifecycle is expressed via frontmatter (`status`: current/deprecated/superseded, `last_updated`); point-in-time reconstruction is via Git history.
- **The repository does not mirror exact per-environment production state.** "Which exact version is in production for repo X" is answered by that code repository's release tag, not here. This repository answers "what is the agreed design, and how does the implemented system work."

## Alternatives Considered

### Alternative A: Tag documentation snapshots per release

- **Description:** Tag the docs at every release.
- **Pros:** Lets you reproduce "the docs as of release X."
- **Cons:** Releases here are partial and per-repo — there is no single release to tag against, and a docs tag would not correspond to any coherent platform state. Even where it could, it encourages reading stale tagged docs as current, and Git history already serves point-in-time reconstruction.
- **Rejected because:** It does not map to a partial, per-repo release model, and adds standing overhead for a need Git history already covers.

### Alternative B: Branch per release

- **Description:** Maintain a documentation branch per release line.
- **Pros:** Isolates each release's documentation.
- **Cons:** Merge and maintenance burden; multiple diverging "truths"; the canonical documentation anti-pattern — and there is no platform release line to branch on anyway.
- **Rejected because:** It guarantees drift and overhead with no release line to anchor to.

### Alternative C: `main` mirrors current production reality

- **Description:** Keep `main` equal to exactly what is deployed.
- **Pros:** "Read `main`, know production."
- **Cons:** Impossible here — `main` is latest-merged; production is a patchwork of per-repo tags; no single documentation state equals "production." Chasing it would make the docs perpetually wrong.
- **Rejected because:** It is unachievable under partial, per-repo releases. (This was the unstated, wrong assumption behind the first draft of this ADR.)

### Alternative D: External versioned docs site (Docusaurus/MkDocs versioning)

- **Description:** Use a docs-site generator's built-in version dropdown.
- **Pros:** Polished UX for versioned product docs.
- **Cons:** This repository is architecture/context, not user-facing product documentation; it adds tooling; and there is no platform version to drive the dropdown.
- **Rejected because:** Wrong use case, and no version axis to expose.

### Alternative E: Status field only, with no agreed-vs-implemented distinction

- **Description:** Express everything via `status`, treating all merged content as equally "current."
- **Pros:** Simplest.
- **Cons:** Conflates _agreed_ (decisions) with _implemented_ (descriptions), losing the signal needed to tell "decided" from "live."
- **Partially adopted:** We use `status`/`last_updated` for lifecycle, but layered on the decisions-lead / descriptions-follow model — not as the whole answer.

## Consequences

### Positive

- One truth for the agreed design; no branch/merge overhead and no competing versions.
- The "agreed vs implemented" distinction is legible: ADRs/BDRs (agreed, may lead) versus descriptions (implemented, how it works today).
- Matches a partial, per-repo, continuous release model where no documentation snapshot could represent "the platform."
- History is preserved by Git plus immutable ADRs (`methodology/ADR-004-adrs-immutable.md`).

### Negative

- The repository does **not** answer "exact bytes in production environment X" — by design; that is the code repositories' release tags.
- There is a window where a decision is agreed but its descriptions are not yet updated (intentional — it is the in-flight signal); closing it relies on the DoD gate (`methodology/ADR-017-feature-lifecycle.md`) at feature completion.
- "The latest intended architecture" requires reading the decisions (ADRs/BDRs), not only the descriptions.

### Constraints Introduced

- Documentation lives on `main`; no per-release documentation branches or tags.
- Decisions land when agreed (may lead implementation); descriptions are updated when the feature is implemented.
- The repository describes the agreed design and the implemented system; it does not mirror per-environment production state.
- Document lifecycle is expressed via `status`/`last_updated`; point-in-time recovery is via Git history.

## References

- `methodology/ADR-017-feature-lifecycle.md` (descriptions updated at feature completion)
- `methodology/ADR-004-adrs-immutable.md` (decision history via supersession)
- `methodology/ADR-001-docs-as-code.md` (Git-native history)
