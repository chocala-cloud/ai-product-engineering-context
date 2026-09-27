---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    ai-review,
    ci-review-agent,
    agentic-search,
    grep,
    mcp,
    github-mcp,
    compliance,
    advisory,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
    methodology/ADR-014-ownership.md,
    methodology/ADR-017-feature-lifecycle.md,
    methodology/ADR-015-authorship-human-owned-ai-assisted.md,
  ]
---

# ADR-011: AI PR Review Against the Context Repository (Agentic, Advisory)

**Status:** Proposed
**Date:** 2026-09-24

## Context

The organization does not yet run an automated AI reviewer on its repositories. When one is adopted, evaluating each PR's diff on its own is not enough: a PR can pass review while silently contradicting an accepted ADR (for example, introducing REST between services where an ADR mandates gRPC) or ignoring a documented pattern. This ADR fixes, ahead of adoption, how such a reviewer must obtain the **architectural and business decisions** captured in this context repository — so the tool is chosen against this requirement, not the requirement bent to fit a tool.

This is a distinct concern from keeping the repository in sync. `methodology/ADR-017-feature-lifecycle.md` is the _docs ← code_ direction (when code changes, the docs get updated). This ADR is the inverse: _code → conforms to docs_ — using the source of truth to govern code changes. It is the automated-reviewer counterpart of the agentic consumption decided in `methodology/ADR-007-ai-consumption-retrieval-strategy.md`.

The real design question is **how the reviewer obtains the relevant decisions for a given diff.** Three retrieval models exist, each with a failure mode:

- **Distilled summary** — hand-write a condensed `best_practices` file. Lossy by construction: a fixed file (review tools typically cap such files at a few hundred lines, since the model processes long documents poorly) cannot hold every essential constraint as the ADR/BDR corpus grows, so it silently drops some.
- **Semantic RAG** — index the corpus and retrieve by embedding similarity (a vendor's codebase-indexing tier). Scales, but retrieval is probabilistic — it can miss the one relevant ADR — and it is typically an enterprise / self-hosted tier.
- **Agentic, live retrieval** — the reviewer is an agent that _reads the repository at review time_: it reads the (terse) machine-enforceable rules in full and greps for the decisions relevant to the changed paths. Deterministic matches, complete coverage of the small rule set, no embeddings, no second copy.

The third model is what `methodology/ADR-007-ai-consumption-retrieval-strategy.md` already adopts for interactive tools, and current review products support it natively: a CI-run review agent with filesystem / git / shell / MCP tools that dynamically decides what to query and when to stop, rather than a fixed retriever.

A key enabler: every ADR/BDR in this repository carries an explicit **`Constraints Introduced`** section — the human-authored, enforceable projection of that decision. The reviewer reads those sections directly; nothing is re-authored or generated for it.

## Decision

Adopt an AI reviewer that validates PRs against this context repository as an **advisory** check, using **agentic, live retrieval** — not a distilled copy, and not semantic RAG as the primary path:

- **The reviewer reads the repository live.** The CI review agent, running in CI on the code PR, has the context repository available (checked out in the job, or reached via MCP) and, for each diff:
  1. **reads every `Constraints Introduced` section** across `methodology/` and `decisions/` — these are terse, so the full set fits, giving complete coverage of the machine-enforceable rules with no retrieval gamble; and
  2. **greps the repository** for the ADRs, BDRs, and flows that touch the diff's paths, pulling the deeper context it needs.
     It then comments on any contradiction. Because it reads the source of truth directly, there is **no distilled summary, no generated index, and no second copy to drift** — constraints are defined once by the ADR's author (`methodology/ADR-015-authorship-human-owned-ai-assisted.md`) and read in place.
- **Implemented on the selected CI review agent's engine — not a reviewer built from scratch.** A CI-run agent with filesystem / git / MCP tools, configured through a versioned definition (its prompt plus tool configuration) held in Git. **Vendor selection is a follow-up decision, not fixed here**; any candidate must be able to run this agentic, live-reading strategy.
- **Repository access: local checkout preferred, remote GitHub access as the transport fallback.** Checking out the context repo into the CI job gives true filesystem grep (cheap — it is documentation, and developers already keep local clones, `methodology/ADR-019-discoverability.md`). Where a local checkout is undesirable, the agent reaches the repo remotely via the **GitHub MCP server** or the **GitHub REST code search**. Reading a file by path and searching text are different capabilities; the full read of every `Constraints Introduced` section needs the former, so verify the selected agent can drive it before relying on the remote transport.
- **A small compliance checklist for the few hard rules.** The handful of must-not-violate constraints (the ones that may justify a block) are also expressed as a short, versioned compliance checklist; these are few and deterministic and do not need search.
- **Advisory, not a hard block.** The reviewer comments and flags; it may block only on a high-confidence contradiction of an accepted ADR. The accountable PO and the human reviewer remain the authority — an LLM reviewer is non-deterministic and produces both false positives and false negatives.
- **Maintained by Platform (the custodian).** Platform owns the review agent's _strategy_ — its versioned definition, its prompt, and the compliance checklist — not the content of the rules, which lives in each ADR (`methodology/ADR-014-ownership.md`). The strategy is small and stable; there is no per-rule summary to keep aligned.
- **Vendor semantic RAG is a scale escape hatch only.** If the rule set ever outgrows what an agent can read directly per PR, add the vendor's semantic-RAG tier as a complement — not before.

In effect the repository holds the decisions and the reviewer reads them live; the source of truth governs the code without a distilled intermediary.

## Alternatives Considered

### Alternative A: Distilled, hand-written best-practices summary

- **Description:** Maintain a condensed `best_practices.md` distilled from the ADRs/BDRs (the earlier version of this decision).
- **Pros:** Simple; deterministic; works on any review-tool tier; bounded cost.
- **Cons:** Lossy by construction — a fixed ≤ ~800-line file cannot hold every essential constraint as the corpus grows, so it silently drops some; and it is a second copy that must be kept aligned with the ADRs (drift risk).
- **Rejected because:** A summary cannot guarantee coverage; live reading of the source can.

### Alternative B: Semantic RAG as the primary retrieval (vendor semantic RAG)

- **Description:** Index the whole context repo and retrieve relevant chunks per PR by embedding similarity.
- **Pros:** Scales to a large corpus; retrieves only what is relevant; native to several review products.
- **Cons:** Retrieval is probabilistic — it can miss the one ADR that matters; the index must be reindexed to stay fresh; it is typically an enterprise / self-hosted tier.
- **Rejected because (as the primary):** Recall is not guaranteed. Kept as a scale escape hatch if agentic reading ever stops fitting.

### Alternative C: Static full-corpus ingest (feed all decisions every PR)

- **Description:** Concatenate all ADRs/BDRs — or, mechanically, all `Constraints Introduced` sections — into one artifact fed to the reviewer on every PR.
- **Pros:** No retrieval gamble; complete; the constraints-only variant is terse enough to fit for a long time.
- **Cons:** Bounded by the context window — full prose degrades/truncates as the corpus grows; and the constraints-only artifact is a generated copy that must be regenerated and mapped into the reviewer.
- **Rejected because:** Agentic live reading achieves the same completeness (it reads the constraints in full) without a generated artifact to maintain or a context ceiling.

### Alternative D: Mechanical CI gate only (no AI conformance check)

- **Description:** Rely solely on the link-or-N/A merge gate (`methodology/ADR-017-feature-lifecycle.md`).
- **Pros:** Deterministic; cheap; already decided.
- **Cons:** It only checks _whether_ docs were updated, not _whether the code conforms_ to documented decisions; a contradicting change passes.
- **Rejected because:** It does not validate conformance. (It stays in place; this AI review complements it.)

### Alternative E: Hard block on any AI-flagged violation

- **Description:** Make the AI review a required, blocking check.
- **Pros:** Strongest enforcement.
- **Cons:** An LLM reviewer is non-deterministic — false positives would block correct PRs and erode trust; resented; slows delivery.
- **Rejected because:** Advisory (with optional blocking only on a high-confidence ADR contradiction) is the right balance.

### Alternative F: Build a bespoke reviewer agent from scratch

- **Description:** Build a custom Claude-based PR reviewer instead of adopting a review product's engine.
- **Pros:** Full control.
- **Cons:** Reinvents what review products already provide (agentic review, MCP tools, cross-repo context, GitHub/CI integration); adds a maintenance burden.
- **Rejected because:** Adopt a product's engine and configure it; do not rebuild it.

### Alternative G: Auto-generated best practices (no curation)

- **Description:** Let the review tool learn/auto-generate the standards from past PRs (an auto-best-practices ability several products offer).
- **Pros:** Low setup effort.
- **Cons:** Auto-generated standards reflect past behavior, not intended architecture, and are not grounded in our actual ADRs/BDRs; this contradicts `methodology/ADR-015-authorship-human-owned-ai-assisted.md` (human-owned beats generated for context).
- **Rejected because:** The rules must derive from our decisions, human-authored. (Auto-generation may _suggest_ candidates for a human to curate.)

## Consequences

### Positive

- Code changes are checked for conformance with documented decisions and patterns — not just "did you update the docs."
- The reviewer reads the **source of truth live**: no distilled summary, no generated index, no second copy to drift; constraints are defined once and read in place.
- Complete coverage of the machine-enforceable rules (it reads them all) plus relevant deep context (it greps for the diff's paths) — without embeddings or a context ceiling.
- Reuses a review product's native agentic / MCP capabilities instead of building a reviewer.
- Advisory preserves trust and delivery speed; the human/PO remains the authority.
- Aligns the reviewer with the agentic retrieval strategy of `methodology/ADR-007-ai-consumption-retrieval-strategy.md` instead of diverging into RAG/ingest.

### Negative

- Agentic retrieval is **agent-quality-bounded**: the agent chooses what to grep and can miss something. Mitigated by reading every `Constraints Introduced` in full (completeness on the rules) and grepping only for the deeper context.
- Higher token cost / latency per PR than a single RAG lookup — mitigated by scoping to significant paths.
- Platform maintains the agent's strategy (its versioned definition, prompt, and compliance checklist) and the CI wiring (checkout or MCP) — small and stable, but real.
- The vendor is not yet chosen; until it is, this ADR binds the selection criteria but nothing runs.
- Non-deterministic: false positives and negatives are expected; hence advisory.
- The review's value still depends on the `Constraints Introduced` sections being written as clear, enforceable rules (a `methodology/ADR-006-writing-conventions.md` discipline).

### Constraints Introduced

- The reviewer reads the context repository live (agentic grep + full read of `Constraints Introduced`); it does not consume a distilled summary or a generated index as the primary source.
- It runs on the selected CI review agent's engine, not a bespoke reviewer; the vendor is chosen in a follow-up decision and must support this strategy.
- Repository access is by local checkout in CI, or remote GitHub access as the transport fallback (the GitHub MCP server or the GitHub REST code search).
- The reviewer is advisory; it blocks only on high-confidence ADR contradictions.
- Platform maintains the review agent's strategy and the small hard-rule compliance checklist; the rule content stays in each ADR/BDR.
- Vendor semantic RAG is used only as a scale escape hatch, not as the primary path.

## References

- `methodology/ADR-007-ai-consumption-retrieval-strategy.md` (agentic, just-in-time retrieval — this is its automated-reviewer counterpart)
- `methodology/ADR-017-feature-lifecycle.md` (the inverse direction: docs ← code)
- `methodology/ADR-014-ownership.md` (Platform as custodian) · `methodology/ADR-015-authorship-human-owned-ai-assisted.md` (constraints are human-authored)
- [GitHub MCP server](https://github.com/github/github-mcp-server) · [GitHub REST API — Search code](https://docs.github.com/en/rest/search/search#search-code) (the two remote transports)
