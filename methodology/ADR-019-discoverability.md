---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    discoverability,
    second-brain,
    adoption,
    add-dir,
    mcp,
    onboarding,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-017-feature-lifecycle.md,
    methodology/ADR-011-ai-mr-review-against-context.md,
  ]
---

# ADR-019: Discoverability — The Context Repo as the Company's Second Brain

**Status:** Proposed
**Date:** 2026-09-24

## Context

A source of truth no one references is worthless; the risk is that "engineers ignore it and keep duplicating context." Discoverability has two modes:

- **Mandatory** — the feature lifecycle (`methodology/ADR-017-feature-lifecycle.md`) routes every feature through the repository at entry (BDR/ADR-first) and exit (update-at-DoD).
- **Voluntary / ad-hoc** — anyone, or their AI assistant, consulting the repository at any time to validate an idea/task/feature against what is already decided. The lifecycle gates do not cover this, because they fire only at epic boundaries.

This ADR covers the voluntary "second brain" usage and the access mechanisms for humans and AI. The mandatory routing lives in `methodology/ADR-017-feature-lifecycle.md`.

## Decision

Position and operate the context repository as the company's **second brain**: the authoritative place to validate any idea, task, or feature against existing decisions and design — reachable by humans and AI, used both through the lifecycle (mandatory) and ad-hoc (voluntary, any time).

- **Second-brain usage (the purpose that drives discovery).** Before proposing or committing to any idea/feature/task, a person or their AI consults the repository: _Is this already decided (an ADR/BDR)? Does it conflict with our mandatory architecture/patterns? Is there precedent?_ This is voluntary and any-time, beyond the lifecycle gates.
- **Humans reach it via** the lifecycle gates (`methodology/ADR-017-feature-lifecycle.md`) for mandatory use, plus onboarding, plus a PR-template **soft nudge** — explicitly not a guarantee; like a test checklist it gets skipped, and the hard update control is `methodology/ADR-017-feature-lifecycle.md`.
- **Interactive AI (Claude Code, Cursor) reach it via** real local access — `--add-dir` / `/add-dir`, or a multi-root workspace, over the developer's clone. Zero infrastructure; the clone exists anyway because updating the repo needs it. The **GitHub MCP is deferred** — for local developers `/add-dir` is sufficient; adopt MCP only when a non-local read-only/remote consumer appears.
- **The CI review agent reaches it via** its own path (`methodology/ADR-011-ai-mr-review-against-context.md`), not these mechanisms.
- **A rendered human surface** (portal or generated site) is deferred until human browse/search is an actual requirement (see Alternative E).

## Alternatives Considered

### Alternative A: A text pointer (or per-developer manual config) as the mechanism

- **Description:** Each code repo's `AGENTS.md` says "context lives over there," and/or each developer manually wires their assistant to it.
- **Pros:** Trivial; no central infrastructure.
- **Cons:** A pointer is a breadcrumb, not access; manual per-repo/per-developer config drifts.
- **Rejected because (as the mechanism):** It is the weak thing we mistook for a solution; it remains only as the breadcrumb that explains the real access (`--add-dir`).

### Alternative B: Git submodule / subtree

- **Description:** Embed the context repo in each code repo.
- **Pros:** Present on clone; version-pinned; greppable.
- **Cons:** Pinned (can lag) plus submodule friction; poor fit for rarely-touched content.
- **Rejected because (as default):** Friction outweighs benefit; retained as a point option.

### Alternative C: GitHub MCP as the default access for developers

- **Description:** Stand up / configure the GitHub MCP and have every developer's assistant query it.
- **Pros:** Central, always-live, no local clone.
- **Cons:** For developers who already hold a clone (needed to update the repo), `/add-dir` gives the same read access with zero extra setup; MCP's clone-free advantage only matters for non-local consumers.
- **Rejected because (as default, for now):** No current consumer requires it; deferred until a read-only/remote consumer appears.

### Alternative D: Rely only on the mandatory lifecycle (no second-brain positioning)

- **Description:** Assume the repo is used because the lifecycle gates force it, and do nothing for ad-hoc use.
- **Pros:** Nothing extra to state.
- **Cons:** Ideas, spikes, and validations happen outside epics; the gates fire only at epic boundaries and miss all of that.
- **Rejected because:** The voluntary "second brain" use is exactly what the gates do not cover and is where much value is.

### Alternative E: A rendered human-facing surface (portal or generated site)

- **Description:** Give humans a browse + search UI — a portal you populate (e.g., Backstage) or a site generated from the markdown.
- **Pros:** Strong human browse/search.
- **Cons:** Infrastructure to stand up and maintain; for now, humans read the markdown in GitHub and via their AI assistant.
- **Rejected because (for now):** Not a requirement yet — **deferred**. If it becomes one, generate the site from the canonical markdown (do not feed a separate portal), consistent with `methodology/ADR-001-docs-as-code.md`.

### Alternative F: PR checklist as the reliability guarantee

- **Description:** Rely on a PR-template checkbox to ensure the repo is consulted/updated.
- **Pros:** Cheap; in-workflow.
- **Cons:** Skippable, like every checklist item.
- **Rejected because (as a guarantee):** It is a nudge, not a control. The control is the CI gate (`methodology/ADR-017-feature-lifecycle.md`); mandatory use is the lifecycle (`methodology/ADR-017-feature-lifecycle.md`).

## Consequences

### Positive

- The repository is reached both mandatorily (the lifecycle) and voluntarily (the second brain), so discoverability is structural and cultural, not reminder-based.
- Zero infrastructure for local developers (`/add-dir`); a clear, triggered upgrade path to MCP when a non-local consumer appears.
- Consistent with not building infrastructure for non-requirements.

### Negative

- Voluntary second-brain use depends on culture — people actually consulting it (mitigated by the lifecycle's mandatory floor and by AI access making it cheap).
- `/add-dir` is per-developer local setup, and clones can go stale (mitigated by onboarding and the MCP upgrade when warranted).
- The PR nudge is soft by design.

### Constraints Introduced

- AI access is via real mechanisms (`--add-dir` / MCP-when-triggered / the CI review agent via `methodology/ADR-011-ai-mr-review-against-context.md`), never a text pointer alone.
- The second-brain positioning is the stated purpose of voluntary use.
- Mandatory routing lives in `methodology/ADR-017-feature-lifecycle.md`; the PR template is a nudge, not the update control (`methodology/ADR-017-feature-lifecycle.md`).

## References

- `methodology/ADR-017-feature-lifecycle.md` (mandatory routing + the hard update control) · `methodology/ADR-011-ai-mr-review-against-context.md` (CI reviewer path) · `methodology/ADR-007-ai-consumption-retrieval-strategy.md` (agentic access)
- [GitHub MCP server](https://github.com/github/github-mcp-server) (the deferred remote-access path) · [Connecting docs to Claude Code via MCP (Biel.ai)](https://biel.ai/blog/connect-docs-claude-code-mcp-server) (vendor blog — illustrative only, not authoritative)
