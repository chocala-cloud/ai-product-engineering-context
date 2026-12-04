---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-12-04
status: proposed
tags:
  [
    writing-conventions,
    self-contained,
    front-loading,
    prose-first,
    atomic,
    frontmatter,
    registries,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-003-c4-model.md,
    methodology/ADR-001-docs-as-code.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
  ]
---

# ADR-006: Writing Conventions for Human + AI Consumption

**Status:** Proposed
**Date:** 2026-09-24

> Amended on 2026-12-04 by [ADR-028](ADR-028-diagrams-drawio-svg.md): a diagram is a draw.io SVG, no longer Mermaid; prose-first is unchanged.

## Context

The right structure (arc42) and the right decision format (ADRs) are not enough. Poorly written documents fail both audiences: humans skim and miss the point, and AI assistants — which frequently see one file at a time through progressive disclosure / just-in-time context loading — receive a fragment that makes no sense out of context. The _way_ documents are written determines whether the repository is actually usable.

Guidance from several sources converges on a small set of principles for documents meant to be read by both humans and agents: Anthropic's context-engineering guidance (front-loading and progressive disclosure), Kapa.ai's writing best practices (front-load context; self-contained documents), and general technical-writing practice (atomicity, answer-first).

One historical convention is deliberately dropped here: a fixed word-count or chunk-size limit per document. That limit was a premature optimization tied to one specific RAG chunking strategy (fixed-size embedding chunks). We remove the arbitrary numeric cap and let _atomicity_ (one subject per file) and _self-containment_ drive length instead. This reasoning is independent of how the repository is consumed: it holds for agentic file navigation (grep/read — the current default with tools like Claude Code and Cursor) and remains correct if a retrieval layer is added later for the parts that genuinely benefit, because modern retrieval does structure- and semantics-aware chunking and does not require us to pre-distort documents to a token budget. RAG did not disappear — it transformed into a component used selectively inside agentic systems (see the in-repo 2026 re-validation). The consumption and retrieval mechanism itself is a separate decision and is not fixed by these writing conventions.

## Decision

Adopt the following writing conventions for every document:

- **Self-contained.** Each document must make sense read in isolation. Never write "as mentioned above"; use explicit cross-references with full repo-relative paths. Repeat key context rather than assume the reader saw another file. A small amount of duplication beats a fragment that is meaningless alone.
- **Front-loaded.** The first paragraph states what the document covers and why it matters. Answer-first, not build-up — the reader (or agent loading the file) should know within the first lines whether this is the document they need.
- **Prose-first, diagrams-second.** Every diagram (a draw.io SVG, `methodology/ADR-028-diagrams-drawio-svg.md`) is accompanied by prose conveying the same information. Prose is primary because it is what both skimming humans and AI reliably parse; the diagram is a human aid (see `methodology/ADR-003-c4-model.md`).
- **Atomic.** One subject per file — one decision per ADR, one flow per flow document, one entity per data model. This improves findability, reuse, and freshness.
- **Registries vs atomic documents — the collection test.** Some content is a _collection of many small items_ (the glossary, the risk register, the repositories map). For these, apply one rule: **if each item needs its own owner, status, freshness date, or independent retrieval, make it a folder of atomic documents plus a thin index**; **if the collection is itself a single navigational artifact** (a map/index whose value is the whole, and whose detail already lives elsewhere), **a single index file is correct.** Concretely: risks → a `risks/` folder, one risk per file (each has an owner and lifecycle); the glossary → a `glossary/` folder split per bounded context (`methodology/ADR-005-glossary-ubiquitous-language.md`); the repositories map (`repos.md`) → a single index file pointing to each repo's `repos/<service>/CONTEXT.md`. This resolves the apparent tension between atomicity and "registry" documents: an index is one subject; a register of independently-owned items is not.
- **YAML frontmatter on every document.** Metadata (`type`, `scope`, `section_path`, `status`, `last_updated`, optional `last_reviewed`, `tags`, `related_docs`) powers navigation, filtering, and freshness, and lets a human see at a glance what they are reading. The `status` vocabulary depends on the document kind: current-state documents use `current | needs-review | deprecated | superseded-by:<id>`, and decision records (ADRs/BDRs) use `proposed | accepted | superseded-by:<id>` (`methodology/ADR-004-adrs-immutable.md`). The `needs-review` value and the optional `last_reviewed` date are the freshness trust signals defined in `methodology/ADR-016-freshness-review-gate.md`. Navigational `README.md` index files and the agent entry/pointer files (`AGENTS.md`, `CLAUDE.md`) are the exception — they orient rather than assert, and need not carry frontmatter.
- **No artificial length limit.** Write what the topic needs. Split a document only when it genuinely covers two subjects (atomicity), never to hit a word count.
- **Granularity — signal over noise.** Include the non-inferable, decision-relevant signal; reference or omit what is inferable, generic, or already declared elsewhere (the code, a spec, the running system). The test: _would a reader need this and be unable to infer it from the source?_ If yes, it is signal; if it is current config/data or otherwise inferable, reference the source rather than copying it (see `methodology/ADR-013-content-origin.md` and `methodology/ADR-015-authorship-human-owned-ai-assisted.md`). This is the answer to "how much detail per integration / per tenant before it becomes noise."

## Alternatives Considered

### Alternative A: Free-form / no conventions

- **Description:** Let each author write however they prefer.
- **Pros:** Zero overhead; no rules to learn.
- **Cons:** Inconsistent quality and structure; documents that don't stand alone break AI progressive disclosure; readers cannot predict where the point is; the corpus degrades as it grows and as more authors contribute.
- **Rejected because:** Consistency is precisely what makes a multi-author corpus trustworthy and usable.

### Alternative B: Diátaxis content types as the writing standard

- **Description:** Enforce the Diátaxis taxonomy (tutorial / how-to / reference / explanation) as the discipline for writing.
- **Pros:** Proven for product and user documentation; clear content separation.
- **Cons:** It organizes by _learning need_, not by the self-contained / front-loaded / atomic properties that determine whether architecture docs are usable by agents; it overlaps with our structure decision (arc42) and does not directly address front-loading or self-containment.
- **Rejected because (as the writing standard):** It solves a different problem. (It remains useful for onboarding and how-to material.)

### Alternative C: Diagram-first / model-first (e.g., Structurizr DSL as source of truth)

- **Description:** Model the architecture formally and generate documents and diagrams from the model.
- **Pros:** A single source for diagrams; strong consistency; excellent human visuals.
- **Cons:** The model captures the _what/structure_, not the _why/rationale_; AI reads generated prose worse than authored prose; it adds tooling overhead; and the high-value reasoning still has to be written by a human.
- **Rejected because:** Prose-first serves agents better; diagrams remain a complement, not the source (`methodology/ADR-003-c4-model.md`).

### Alternative D: Lint-only enforcement (Vale, markdownlint) without authoring principles

- **Description:** Rely on automated style/format linters instead of human writing principles.
- **Pros:** Automatable, objective, enforceable in CI.
- **Cons:** Linters catch surface style (passive voice, heading levels, trailing whitespace) but cannot enforce _self-containment_, _front-loading_, or _atomicity_ — the properties that actually determine agent usability.
- **Rejected because (as a substitute):** Linters complement these conventions — they can enforce frontmatter presence and catch broken links — but they cannot replace the principles.

### Alternative E: Long-form handbook / narrative style

- **Description:** Write the architecture as a flowing, book-like narrative meant to be read front-to-back.
- **Pros:** Pleasant for a human reading cover-to-cover; good for storytelling and onboarding.
- **Cons:** It assumes sequential reading; sections are not self-contained, so any fragment an agent loads is meaningless without the rest; it is poor for targeted lookup and hard to keep current section by section.
- **Rejected because:** It is the opposite of self-contained and atomic, and it fails progressive-disclosure consumption.

## Consequences

### Positive

- Documents are usable in isolation by agents and by skimming humans.
- Predictable structure across the whole corpus; front-loading maximizes signal.
- Atomicity aids reuse and makes freshness easier to manage.
- Frontmatter powers navigation and freshness checks.
- Dropping the arbitrary word-count rule removes a premature optimization; document length is governed by atomicity, which serves every consumption mode (agentic file navigation today, selective retrieval later).

### Negative

- Authors must internalize the conventions (mitigated by templates, PR review, and optional linters for the mechanical parts).
- Some context is duplicated across files (accepted — a little duplication beats an unusable fragment).
- Prose-first means diagrams require an accompanying written description.

### Constraints Introduced

- Every document has YAML frontmatter and a front-loaded opening, except navigational `README.md` indexes and the agent entry/pointer files (`AGENTS.md`, `CLAUDE.md`).
- Diagrams require accompanying prose.
- One subject per file; cross-references use full repo-relative paths.
- Collections of independently-owned items (risks, glossary terms) are folders of atomic documents plus an index, not single flat files; a pure navigational map/index may stay a single file (the collection test above).
- No word/length cap is imposed — split only for atomicity.
- Linters may enforce the mechanical subset (frontmatter presence, link validity) but do not replace the authoring principles.

## References

- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Kapa.ai — Writing best practices](https://docs.kapa.ai/improving/writing-best-practices)
- [Diátaxis documentation framework](https://diataxis.fr/)
- [Vale](https://vale.sh/) and [markdownlint](https://github.com/DavidAnson/markdownlint)
- `methodology/ADR-003-c4-model.md`, `methodology/ADR-001-docs-as-code.md`
