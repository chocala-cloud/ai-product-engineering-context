---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-12-04
status: proposed
tags: [diagrams, drawio, svg, readme, portfolio, c4, mermaid, methodology]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-003-c4-model.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
    methodology/ADR-023-system-architecture-overview.md,
    business-decisions/BDR-006-public-repositories-one-organization-per-product.md,
    infrastructure/aws-architecture.md,
    patterns/repository-readme.md,
  ]
---

# ADR-028: Diagrams are draw.io SVGs with the diagram embedded

**Status:** Proposed
**Date:** 2026-12-04

> AI-drafted from the owner's decisions of 2026-12-01 and 2026-12-04 (AVL-51). On 2026-12-01 the owner
> chose a draw.io image for the context repository's README; on 2026-12-04 they widened it to every
> diagram, so that each one can be edited in draw.io and is kept in Git. A named human must own this
> record before it is accepted (ADR-015).

## Context

[ADR-003](ADR-003-c4-model.md) made every diagram Mermaid: text-based, diffable, rendered by GitHub, and
readable by an agent as text. Three things have changed since.

- **The repositories go public as a portfolio**
  ([BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)). A
  README is the front page a visitor reads first. Its architecture is a deployment picture: the
  repositories, the CloudFormation stacks each one deploys, the AWS services inside, and the calls
  between them. Readers recognise AWS services by their official icons. Mermaid cannot draw those icons
  on GitHub: its icon shapes and its `architecture-beta` diagrams need icon packs that the page
  registers, and GitHub registers none.
- **The owner draws in draw.io.** The AWS architecture, current and target, was kept as a draw.io file
  in `docs/`, a folder that is git-ignored in every repository. Nobody but the owner could see it, and
  it could be lost with a worktree.
- **One notation, one drawing per view.** A first version of this record allowed draw.io in README files
  only and kept Mermaid everywhere else. That left two drawings of the same view, the Mermaid in a
  document and the image in the README, which drift apart, and two notations to maintain. The owner
  rejected that split.

A draw.io SVG with the diagram embedded (`*.drawio.svg`) is one file that does both jobs: GitHub shows it
as an image, and draw.io, on the desktop or at app.diagrams.net, opens it as an editable diagram. When the
embedded diagram is exported uncompressed, its labels and the source and target of each connection stay
in the file as text, so `grep` and an agent can still find them.

## Decision

1. **Every diagram is a `*.drawio.svg`.** This covers every document in this repository, every README of
   a repository registered in [`repos.md`](../repos.md), and the organization's profile README. New
   diagrams are not written in Mermaid, and the ones that existed were converted in AVL-51 with their
   labels and connections unchanged.
2. **The file is the source.** It is edited in draw.io and committed. No separate `.drawio` file is
   kept, and no diagram source lives in a git-ignored folder such as `docs/`.
3. **One view, one file, next to the document that owns it.** The file sits in the document's folder and
   is named after it: `<document>.drawio.svg`, or `<document>-<view>.drawio.svg` when a document shows
   more than one view. Another page that shows the same view links to that file rather than copying it.
   A README in another repository keeps its images in that repository's `.github/readme/` folder.
4. **Prose comes with it** ([ADR-006](ADR-006-writing-conventions.md)). The document names the same
   components and connections in text, and the image carries alt text that says what it shows. A reader
   who cannot see the image, and an agent, lose nothing.
5. **Exported the same way every time.**
   - Light theme on a white background, so the image reads the same in GitHub's light and dark modes.
   - Labels as plain SVG text: _Formatted Text_ and _Word Wrap_ are off on every label, because either
     adds HTML and a fallback image per label. draw.io turns both on for new shapes, so turn them off.
   - The diagram embedded uncompressed. After editing, re-export the file from itself with the desktop
     application:
     `draw.io --export --format svg --embed-diagram --uncompressed --theme light --border 20 --output <file>.drawio.svg <file>.drawio.svg`.
     In the editor, the same result is _File → Properties_ with _Compressed_ off, then
     _File → Export as → SVG_ with _Include a copy of my diagram_ ticked and the light appearance.
6. **The C4 levels do not change.** [ADR-003](ADR-003-c4-model.md) still sets the altitude of each view,
   and current and target never share a diagram
   ([ADR-023](ADR-023-system-architecture-overview.md)); a target is drawn with dashed borders. Only the
   notation changes. ADR-003 and ADR-023 are amended to point here.
7. **A README draws only the current state**, and states the date it was read from the code. The target
   stays in the documents.

## Alternatives Considered

### Alternative A: Mermaid everywhere, as ADR-003 said

- **Description:** Keep every diagram in Mermaid, including the README's, without AWS icons.
- **Pros:** Text diffs; nothing to install; agents read the diagram as text.
- **Cons:** No AWS icons on GitHub. Visual editing is not possible, and the owner's draw.io diagrams stay
  outside Git.
- **Rejected because:** The owner maintains the architecture visually and wants it editable and
  versioned in one place.

### Alternative B: Mermaid in documents, draw.io in README files only

- **Description:** The first version of this record: README files may embed a `*.drawio.svg` of a view a
  Mermaid document owns; the Mermaid stays canonical.
- **Pros:** Smallest change to ADR-003.
- **Cons:** Two drawings of one view, which drift, with no validator to compare them; two notations to
  learn.
- **Rejected because:** One view should be drawn once.

### Alternative C: Commit SVG or PNG exports and keep the `.drawio` sources apart

- **Description:** Keep `.drawio` files as sources and commit plain image exports.
- **Pros:** Familiar.
- **Cons:** Two files per diagram that drift, and the sources were in `docs/`, which Git ignores. A PNG
  also blurs when zoomed and its text cannot be searched.
- **Rejected because:** The `.drawio.svg` is both files in one.

### Alternative D: Mermaid `architecture-beta` with AWS icon packs

- **Description:** Mermaid's architecture diagrams with an Iconify AWS pack.
- **Pros:** Text and icons together.
- **Cons:** GitHub does not register external icon packs.
- **Rejected because:** The icons do not render where the diagrams are read.

## Consequences

### Positive

- One notation and one visual language across the portfolio, with AWS icons where they help.
- Every diagram can be edited in draw.io, and its only source is in Git.
- The README and the document show the same file, so the picture cannot drift from itself.

### Negative

- A diagram's diff cannot be reviewed as text. The embedded diagram is text, but it is one long line; a
  reviewer checks the rendered image instead.
- Editing needs draw.io, which is free on the web and on the desktop.
- An agent reads the prose and the labels and connections in the embedded diagram, not the picture.
  Prose-first ([ADR-006](ADR-006-writing-conventions.md)) carries the meaning, as it already did.
- No validator yet checks that a diagram is a `*.drawio.svg` with its diagram embedded uncompressed, or
  that no Mermaid block remains; review catches it until one exists.

### Constraints Introduced

- Every diagram is a `*.drawio.svg` (a draw.io SVG with the diagram embedded uncompressed), in this repository's documents and in every registered repository's README; no new diagram is written in Mermaid.
- The `.drawio.svg` is the diagram's only source: it is edited in draw.io and committed, with no separate `.drawio` file and no source in a git-ignored folder.
- One view is drawn in one file, next to the document that owns it and named after it; other pages link to that file instead of copying it, and a README in another repository keeps its images in `.github/readme/`.
- Every diagram is paired with prose that names the same components and connections, and with alt text.
- Diagrams are exported in the light theme, on a white background, with plain SVG text labels.
- A README draws only the current state, and states the date it was read from the code.

## References

- [`methodology/ADR-003-c4-model.md`](ADR-003-c4-model.md) (the C4 levels; its Mermaid rule is replaced
  here) · [`methodology/ADR-006-writing-conventions.md`](ADR-006-writing-conventions.md) (prose with
  every diagram)
- [`methodology/ADR-023-system-architecture-overview.md`](ADR-023-system-architecture-overview.md)
  (current and target never share a diagram) ·
  [`methodology/ADR-007-ai-consumption-retrieval-strategy.md`](ADR-007-ai-consumption-retrieval-strategy.md)
  (agents read the repository as text)
- [`business-decisions/BDR-006-public-repositories-one-organization-per-product.md`](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)
  (the repositories go public as a portfolio)
- [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md) (the deployed view the
  root README shows) · [`patterns/repository-readme.md`](../patterns/repository-readme.md) (the README
  standard)
