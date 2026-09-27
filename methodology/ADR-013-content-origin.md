---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    content-origin,
    reference,
    openapi,
    schema,
    single-source-of-truth,
    methodology,
    drift,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-017-feature-lifecycle.md,
  ]
---

# ADR-013: Content Origin — Authored Intent vs Referenced Specs

**Status:** Proposed
**Date:** 2026-09-24

## Context

Keeping the repository synchronized with the system has two separable concerns. This ADR covers **content origin** — what content is authored and lives in this repository, versus what is owned elsewhere and only referenced. The second concern, _how human updates are enforced when the system changes_, is `methodology/ADR-017-feature-lifecycle.md`.

The resolving distinction is the layer being documented:

- The **_why_** — intent, rationale, business rules, flows, decisions — has no machine source. It must be human-owned and lives here (AI may draft or assist the authoring — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md`). The research that LLM-generated context tends to _reduce_ agent performance applies to _un-curated_ generation, not to AI-assisted authoring under genuine human ownership.
- The **_what_** — mechanical, structural facts (API endpoints/fields, database schema, gRPC messages) — already has an authoritative source: the live spec (OpenAPI, protobuf, GraphQL schema). It must **not** be copied into this repository, because any copy drifts from that source.

## Decision

- **Authored intent layer — lives here.** Flows, patterns, decisions (ADRs/BDRs), data-model business meaning, and per-repo `CONTEXT.md` conventions/forbidden are owned and curated by people. AI may draft or orchestrate the authoring, but a named human owns and curates it — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md` for the bar. The rejected mode is _un-curated_ generation, not AI assistance.
- **Referenced spec layer — never copied here.** The authoritative spec (OpenAPI, protobuf, GraphQL schema, DB migrations) is the single source of truth and lives at the service — preferably exposed as a live URL (e.g., the sandbox Swagger/OpenAPI). This repository **references** it; it never holds a copy. A copy is rejected **even when generated in CI**, because it is only as fresh as the last regeneration and therefore drifts — reintroducing the duplication anti-pattern. See the "API contracts are referenced, never duplicated" convention in `repos.md`.

The separation is explicit so any reader — human or agent — can tell authored intent (here) from referenced fact (linked to its live source).

## Alternatives Considered

### Alternative A: Fully manual (transcribe specs by hand)

- **Description:** Write everything, including mechanical reference, by hand.
- **Pros:** Full control; all prose curated.
- **Cons:** Hand-written schemas and endpoint lists drift immediately and duplicate what the spec already declares — the single-source-of-truth anti-pattern.
- **Rejected because:** Drift-prone and wasteful for facts that have an authoritative source.

### Alternative B: Fully auto-generated (generate everything from code)

- **Description:** Generate all content, including intent, from code and specs.
- **Pros:** Always in sync; minimal authoring.
- **Cons:** Captures only the _what_; no rationale, business rules, or flows; low-signal as agent context (`methodology/ADR-009-context-md-agent-skills.md`).
- **Rejected because:** It loses the high-value _why_.

### Alternative C: LLM drafts merged with shallow/no curation (rubber-stamp)

- **Description:** An LLM generates the intent content; it is merged with only cosmetic review.
- **Pros:** Fastest; least human effort.
- **Cons:** Generic, plausible-but-wrong, loses the _why_ — the degradation the research identifies.
- **Rejected because:** It is un-curated generation. Note: AI drafting _with genuine human ownership and curation_ is **accepted** — that is the authorship bar in `methodology/ADR-015-authorship-human-owned-ai-assisted.md`. What is rejected is shallow curation, not AI assistance.

### Alternative D: Keep a copy of the spec in this repo (hand-written or CI-generated)

- **Description:** Hold the OpenAPI/proto/schema in the documentation — either transcribed or generated from the source into a "regenerable" area.
- **Pros:** Everything readable without leaving the repo; greppable in-repo.
- **Cons:** Two copies of one artifact guarantee drift. A generated copy is only as current as the last CI run, so it is stale between regenerations — it does not actually solve drift, it hides it. The spec already lives authoritatively at the service (and often a live sandbox URL), which is always current.
- **Rejected because:** This is the canonical single-source-of-truth anti-pattern. Reference the live source; do not hold a copy, generated or otherwise.

## Consequences

### Positive

- Mechanical facts are always correct because they are read from the live source, not from a copy that can lag.
- The _why_ stays human-curated and high-signal.
- Clear provenance: authored intent (here) versus referenced fact (linked).
- Consistent with the single-source-of-truth principle and `methodology/ADR-009-context-md-agent-skills.md`.

### Negative

- Requires discipline to keep the "reference, never copy" boundary.
- The referenced sources (e.g., sandbox Swagger URLs, spec files) must stay reachable for humans and agents; a broken or unpublished spec link is the failure mode to watch.

### Constraints Introduced

- The intent layer is human-owned; AI may draft/assist, but a named human owns and curates it (rejected: _un-curated_ generation) — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md`.
- The spec layer is **referenced**, never copied — hand-written and CI-generated copies are both excluded. Link the authoritative live source (see `repos.md`).
- How updates are _enforced_ at change time is `methodology/ADR-017-feature-lifecycle.md`.

## References

- `methodology/ADR-009-context-md-agent-skills.md` (human-curated over generated context)
- `methodology/ADR-017-feature-lifecycle.md` (the enforcement counterpart)
- [OpenAPI — Best Practices (single source of truth)](https://learn.openapis.org/best-practices.html)
- [Evaluating AGENTS.md (Gloaguen et al., arXiv 2602.11988)](https://arxiv.org/abs/2602.11988) — primary source for the "LLM-generated/un-curated context reduces agent performance" finding referenced above
