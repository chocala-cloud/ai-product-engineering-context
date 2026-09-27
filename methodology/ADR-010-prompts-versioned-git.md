---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [prompts, prompt-versioning, git, audit, sha, methodology, reproducibility]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-001-docs-as-code.md,
    methodology/ADR-004-adrs-immutable.md,
  ]
---

# ADR-010: Version Prompts in Git with a Commit-SHA Audit Trail

**Status:** Proposed
**Date:** 2026-09-24

## Context

When AI agents or agentic workflows are part of how the team builds software, their system prompts are _production behavior_ — they shape every output the agent produces. If those prompts are untracked (hardcoded and edited inline, or changed in a vendor console), the team cannot tell which prompt produced a given output, cannot review a change before it ships, cannot roll back a regression, and cannot reproduce past behavior. Prompts deserve the same rigor as code.

The target pattern is simple: agent prompts live as Markdown files under `prompts/<agent>/system.md` in this repository (docs-as-code), are fetched at runtime, and the Git commit SHA of the fetched prompt is logged on use — creating an auditable trail that links every agent output to the exact prompt version that produced it. This ADR records that pattern as a methodology decision so it is portable to any context repository, independent of any specific pipeline.

This decision applies only where the organization actually runs prompt-driven agents/workflows; it does not mandate prompts where none exist.

## Decision

Version prompts as Markdown files in this repository (docs-as-code, per `methodology/ADR-001-docs-as-code.md`), reviewed via PR like code. Every agent output must be traceable to the exact prompt version that produced it by logging the prompt file's Git commit SHA at the time of use. Prompt changes are therefore diffable, reviewable, reversible, and reproducible. The approach is tool-agnostic.

## Alternatives Considered

### Alternative A: Hardcode prompts in application code

- **Description:** Embed prompt strings directly in the service/agent source.
- **Pros:** Simple; co-located with the logic that uses them.
- **Cons:** Changing a prompt requires a code deploy; large prompt strings make code diffs noisy; non-engineers cannot contribute; prompts are buried rather than first-class, reviewable, reusable artifacts.
- **Rejected because:** It couples prompt iteration to code deploys and gives a poor authoring/review experience. (Prompts in code are technically in Git, but not as dedicated, reviewable artifacts.)

### Alternative B: Prompt-management SaaS (LangSmith, Langfuse, PromptLayer, Maxim)

- **Description:** Manage prompts in a dedicated platform with versioning, A/B testing, evals, and observability.
- **Pros:** Rich versioning, experimentation, and observability out of the box; a UI for non-engineers.
- **Cons:** A vendor dependency and another system with its own auth; prompts then live outside the repository, so they drift from the code and context documents that reference them; lock-in; cost.
- **Rejected because (for now):** Heavyweight, and it separates prompts from the context they depend on. (An eval/observability layer can be added later, reading prompts from Git as the source of truth.)

### Alternative C: Database / CMS

- **Description:** Store prompts in a database or CMS edited through an admin UI.
- **Pros:** Editable at runtime; friendly to non-engineers.
- **Cons:** No PR review; weak diff and history; editable in place, which loses the audit/reproducibility benefit; drifts from code and docs.
- **Rejected because:** It lacks review and audit discipline — the core value we are after.

### Alternative D: Provider console prompt library

- **Description:** Author and store prompts in the model vendor's own prompt console/library.
- **Pros:** Native to the provider; quick to start.
- **Cons:** Vendor lock-in; prompts live outside the repository; weak team review; not portable across tools or providers.
- **Rejected because:** Lock-in plus an out-of-repo source of truth.

### Alternative E: No versioning (latest only)

- **Description:** Keep only the current prompt, with no history.
- **Pros:** Zero process.
- **Cons:** No traceability, no rollback, no reproducibility; an output cannot be linked to the prompt that produced it; a regression is undiagnosable.
- **Rejected because:** Unacceptable for production behavior.

## Consequences

### Positive

- Prompts are versioned, reviewable, reversible, and co-located with the context they depend on.
- Every output is traceable to an exact prompt version via the logged commit SHA — auditable and reproducible.
- Tool-agnostic; no dependency on a prompt-management vendor.

### Negative

- Requires the runtime to fetch prompts from Git (or a mirror) and log the SHA.
- Lacks the built-in experimentation/eval UI of a dedicated platform (can be layered later on top of Git).

### Constraints Introduced

- Prompts are Markdown files in this repository, changed via PR.
- The consuming runtime must log the prompt's commit SHA on use, for the audit trail.
- Prompts are not edited in place in a console/DB as the source of truth — Git is canonical.

## References

- [Prompt versioning — best-practices overview (2025)](https://www.getmaxim.ai/articles/prompt-versioning-and-its-best-practices-2025/) — vendor overview, cited only for the _general_ practice (versioning, audit trail, rollback). The git-native, docs-as-code application decided here follows from `methodology/ADR-001-docs-as-code.md`, deliberately **not** from a prompt-management platform (see Alternative B).
- `methodology/ADR-001-docs-as-code.md`, `methodology/ADR-004-adrs-immutable.md`
- This repository's `prompts/` directory — `prompts/README.md` and `prompts/_template.md` (the home for this pattern)
