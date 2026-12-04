---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-12-02
status: proposed
tags: [diagrams, drawio, svg, readme, portfolio, c4, mermaid, methodology]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-003-c4-model.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-023-system-architecture-overview.md,
    business-decisions/BDR-006-public-repositories-one-organization-per-product.md,
    infrastructure/aws-architecture.md,
    patterns/repository-readme.md,
  ]
---

# ADR-028: A README may show its architecture as a draw.io SVG with the diagram embedded

**Status:** Proposed
**Date:** 2026-12-01

> AI-drafted on 2026-12-01 from the owner's decision of that day (AVL-51): the context repository's
> README shows what is deployed as the draw.io diagram the owner maintains, with AWS icons, rather than
> as Mermaid. A named human must own this record before it is accepted (ADR-015).

## Context

[ADR-003](ADR-003-c4-model.md) makes every diagram in this repository Mermaid: text-based, diffable,
rendered by GitHub, and readable by an agent as text. That rule serves the documents well, and nothing
here changes it for them.

[BDR-006](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md) makes
Chocala's repositories public as a portfolio, and the owner requires every README to reach a public bar
first (AVL-51). A README is the front page a visitor reads first. Its job differs from a document's:
show, in a few seconds, what the system is and what runs where.

The view that does that is a deployment picture: the repositories, the CloudFormation stacks each one
deploys, the AWS services inside each stack, and the calls between them. Readers recognise AWS services
by their official icons. Mermaid cannot draw those icons on GitHub: its flowchart icon shapes and its
`architecture-beta` diagrams need icon packs registered by the page, and GitHub registers none. The
owner already maintains this view in draw.io, generated from the stacks on `main` of each repository.
Until now it lived only in the git-ignored `docs/` folder, so no reader could see it.

A draw.io SVG with the diagram embedded (`*.drawio.svg`) is one file that is both things at once:
GitHub shows it as an image, and draw.io opens it as an editable diagram. The question this ADR answers
is whether a README may carry one without giving up what ADR-003 protects.

## Decision

1. **Only README files may embed a draw.io SVG.** The root `README.md` of this repository, the README
   of any repository registered in [`repos.md`](../repos.md), and the organization's profile README may
   show an architecture image as a `*.drawio.svg`. Every other document keeps Mermaid (ADR-003).
2. **The image draws a view that a Mermaid document already owns.** For this repository's README that
   document is the current state of
   [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md). The Mermaid stays
   canonical: if the two disagree, the Mermaid is right and the image is fixed. Both change in the same
   pull request.
3. **Prose comes with it.** Next to the image, the README names the same components and connections in
   text ([ADR-006](ADR-006-writing-conventions.md)), so a reader who cannot see the image, or an agent,
   loses nothing.
4. **Current state only, and dated.** The image shows what is deployed, read from the code on a date the
   image states. A README never draws the target. The target stays in the Mermaid documents, apart from
   the current state ([ADR-023](ADR-023-system-architecture-overview.md)).
5. **Exported the same way every time.** The light theme on a white background, so it reads the same in
   GitHub's light and dark modes. Labels are plain SVG text, so the file stays small, its text can be
   searched, and no HTML fallback images are added. The diagram stays embedded, so draw.io can still
   edit the file.
6. **Stored next to the README.** The file lives in the repository's `.github/readme/` folder, which
   [`patterns/repository-readme.md`](../patterns/repository-readme.md) names for README assets.

## Alternatives Considered

### Alternative A: Mermaid only, as ADR-003 already says

- **Description:** Draw the README's view as a Mermaid flowchart with repositories as subgraphs and the
  AWS category colours, without icons.
- **Pros:** No exception; the diagram stays diffable text; nothing to install.
- **Cons:** Without icons, a deployment view on a portfolio's front page reads as generic boxes. The
  owner already keeps the icon version and asked for that one.
- **Rejected because:** The README is the one place where the picture is the point, and this ADR keeps
  the exception to that place.

### Alternative B: A PNG export

- **Description:** Export the draw.io diagram as a PNG, optionally with the diagram embedded.
- **Pros:** Renders anywhere.
- **Cons:** It blurs when zoomed, its text cannot be searched, and the diff is opaque bytes.
- **Rejected because:** An SVG does everything a PNG does here, scales, and keeps its text.

### Alternative C: Mermaid `architecture-beta` with AWS icon packs

- **Description:** Use Mermaid's architecture diagram type with an Iconify AWS pack.
- **Pros:** Text and icons together.
- **Cons:** GitHub does not register external icon packs, so the icons do not render where the README
  is read.
- **Rejected because:** It does not work on GitHub.

### Alternative D: draw.io images everywhere

- **Description:** Replace the Mermaid diagrams of the documents with draw.io images.
- **Pros:** One visual style everywhere.
- **Cons:** It loses what ADR-003 chose Mermaid for. A review cannot read the diff, and an agent reading
  the repository just-in-time ([ADR-007](ADR-007-ai-consumption-retrieval-strategy.md)) cannot read a
  picture.
- **Rejected because:** The documents are read by agents and reviewed as text; only the README is a
  front page.

## Consequences

### Positive

- The portfolio's front pages show the deployed system in the notation readers already know.
- The diagram the owner maintains becomes visible, from one file that is both the image and its source.
- Agents and reviewers keep reading Mermaid: the canonical view does not change format.

### Negative

- One view now has two drawings, so they can drift. The same-pull-request rule and the date on the image
  are the mitigation; no validator compares them.
- An SVG diff cannot be reviewed as text. A reviewer checks the rendered image instead.
- Exporting needs the draw.io desktop application. The editable diagram travels inside the file, so no
  other tool is required.

### Constraints Introduced

- Diagrams stay Mermaid everywhere except README files, which may embed an architecture image as a `*.drawio.svg` (a draw.io SVG with the diagram embedded).
- The image draws a view that a Mermaid document in this repository owns; the Mermaid stays canonical, and both change in the same pull request.
- The image is paired with prose that names the same components and connections.
- The image shows only the current state and states the date it was read from the code; a README never draws the target.
- The image is exported in the light theme, on a white background, with plain SVG text, and stored in the repository's `.github/readme/` folder.

## References

- [`methodology/ADR-003-c4-model.md`](ADR-003-c4-model.md) (Mermaid for every diagram; this ADR carves
  out README files only) · [`methodology/ADR-006-writing-conventions.md`](ADR-006-writing-conventions.md)
  (prose with every diagram)
- [`methodology/ADR-023-system-architecture-overview.md`](ADR-023-system-architecture-overview.md)
  (current and target never share a diagram) ·
  [`methodology/ADR-007-ai-consumption-retrieval-strategy.md`](ADR-007-ai-consumption-retrieval-strategy.md)
  (agents read the repository as text)
- [`business-decisions/BDR-006-public-repositories-one-organization-per-product.md`](../business-decisions/BDR-006-public-repositories-one-organization-per-product.md)
  (the repositories go public as a portfolio)
- [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md) (the canonical
  deployed view the root README's image draws) ·
  [`patterns/repository-readme.md`](../patterns/repository-readme.md) (the README standard)
