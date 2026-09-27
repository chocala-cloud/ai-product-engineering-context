---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    ai-consumption,
    retrieval,
    agentic-search,
    just-in-time,
    rag,
    context-engineering,
    progressive-disclosure,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-001-docs-as-code.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-011-ai-mr-review-against-context.md,
  ]
---

# ADR-007: AI Consumption & Retrieval Strategy — Just-in-Time and Hybrid (per Anthropic Context Engineering)

**Status:** Proposed
**Date:** 2026-09-24

## Context

This repository exists to feed architectural and business context to AI coding assistants. A separate, explicit decision is therefore required: _how_ should an AI consume it? This decision is deliberately decoupled from how documents are written (`methodology/ADR-006-writing-conventions.md`) and from the fact that they live in Git (`methodology/ADR-001-docs-as-code.md`) — content and consumption mechanism are independent concerns, and conflating them is a mistake.

We base this decision on Anthropic's published guidance on context engineering for agents, not on a general preference. Anthropic's central recommendation is **just-in-time context loading**: rather than pre-processing and loading all relevant data up front, agents "maintain lightweight identifiers (file paths, stored queries, web links, etc.) and use these references to dynamically load data into context at runtime using tools." Anthropic frames this as matching how people work: "we generally don't memorize entire corpuses of information, but rather introduce external organization and indexing systems like file systems, inboxes, and bookmarks to retrieve relevant information on demand."

Crucially, Anthropic does **not** declare pre-computed retrieval (RAG) obsolete. It recommends a _hybrid_: "the most effective agents might employ a hybrid strategy, retrieving some data up front for speed, and pursuing further autonomous exploration at its discretion," and notes that the hybrid "might be better suited for contexts with less dynamic content, such as legal or finance work." It names the trade-off explicitly — "runtime exploration is slower than retrieving pre-computed data" — but observes that it enables "progressive disclosure … [allowing agents to] incrementally discover relevant context through exploration." It concludes that "the decision boundary for the 'right' level of autonomy depends on the task."

In short: RAG did not die — it became one _selectively applied_ component inside an agentic, just-in-time strategy. This is consistent with how Anthropic's own Claude Code consumes codebases (agentic search via filesystem tools such as glob, grep, and file reads, rather than a pre-built vector index) and with Anthropic's Agent Skills standard, whose progressive-disclosure model loads only a skill's name and description until a task matches, then loads the full instructions and referenced files on demand.

## Decision

Adopt Anthropic's just-in-time, hybrid context-engineering model as this repository's consumption strategy:

- **Agentic file navigation is the default.** AI assistants (today Claude Code, Cursor; tomorrow others) open the repository and retrieve context on demand using native tools (read, grep, glob), navigating the arc42-structured tree.
- **The repository is the "external organization and indexing system."** `AGENTS.md` is the entry-point index of lightweight identifiers (paths) that lets an agent find the right document without loading everything — the file-system analogy Anthropic describes.
- **Pre-computed retrieval (RAG) is added selectively, not by default.** Following Anthropic's hybrid guidance, a retrieval layer is introduced only where it genuinely pays off — large or relatively static sub-corpora, semantic/fuzzy queries that exact search misses, or latency-sensitive use — never as a blanket mechanism over a small, frequently changing corpus.
- **Tool- and mechanism-agnostic.** Content is authored independently of the consumer (`methodology/ADR-006-writing-conventions.md`), so the same documents serve Claude Code, Cursor, future tools, and future agentic workflows.
- **Revisit as the corpus grows.** Per Anthropic, the right level of pre-retrieval depends on the task and scale; this decision is reviewed (and superseded if needed) as the repository or its consumers change.

## Alternatives Considered

### Alternative A: Pre-indexed RAG / vector database as the primary mechanism

- **Description:** Embed all documents into a vector store and retrieve top-k chunks for every query — an approach an earlier context repository originally took.
- **Pros:** Fast, pre-computed retrieval; semantic matching; works for remote/headless agents that have no filesystem access.
- **Cons:** For a small, frequently-changing corpus this is the worst case — index build/sync/freshness is "another system to maintain," and a stale index silently serves outdated truth; Anthropic positions pre-retrieval as one _part_ of a hybrid, not the default.
- **Rejected because:** It inverts Anthropic's guidance (pre-computing everything up front) and pays maintenance cost precisely where it amortizes least. Retained only as the _selective_ leg of the hybrid.

### Alternative B: Pure agentic search only — RAG never

- **Description:** Mandate agentic file navigation and forbid any pre-computed retrieval.
- **Pros:** Maximum simplicity; zero retrieval infrastructure; always reads live truth.
- **Cons:** Forecloses the cases Anthropic explicitly reserves for pre-retrieval (speed; less-dynamic or large content; semantic/fuzzy queries); it over-corrects in the opposite direction.
- **Rejected because:** Anthropic recommends a hybrid, not an absolute. Banning RAG outright is as dogmatic as mandating it.

### Alternative C: Full long-context dump

- **Description:** Load the entire repository into the model's context window on every session.
- **Pros:** No retrieval logic at all; the model "sees everything."
- **Cons:** Cost scales with corpus size; relevant signal is diluted in a large prompt, so accuracy degrades; it does not scale as the repo grows; wasteful for narrow tasks.
- **Rejected because:** It contradicts just-in-time loading and progressive disclosure, and degrades as the corpus grows.

### Alternative D: MCP / connectors federating external systems

- **Description:** Reach context through Model Context Protocol servers over existing systems (wikis, issue trackers, code hosts) instead of treating this repository as the consumable source.
- **Pros:** Access to live, broad organizational data (tickets, dashboards, wikis).
- **Cons:** Surfaces un-curated sources' problems; provides no single curated, structured truth; connector auth is fragile in headless/CI agents.
- **Rejected because (as the primary mechanism):** The value is the curated repository; MCP remains a _complement_ for live data, not the home of architectural truth.

### Alternative E: Tool-locked proprietary indexing

- **Description:** Rely on a single IDE/assistant's built-in indexing as the consumption path.
- **Pros:** Zero setup within that tool; optimized UX there.
- **Cons:** Vendor lock-in; breaks the moment another tool or a custom agentic workflow is introduced; opaque freshness and behavior.
- **Rejected because:** This repository must be tool-agnostic to serve BE and FE engineers using different assistants, and future agentic workflows.

## Consequences

### Positive

- Grounded in Anthropic's published context-engineering guidance, not in preference.
- No retrieval infrastructure is required to start; agents read the live repository, so freshness is inherent — there is no index to go stale.
- Progressive disclosure: agents pull only what a task needs, via the `AGENTS.md` index of identifiers.
- Future-proof and tool-agnostic; the door stays open to selective RAG where it earns its place.

### Negative

- Anthropic's named trade-off applies: "runtime exploration is slower than retrieving pre-computed data." For latency-sensitive or large-corpus cases this may justify adding the selective retrieval leg.
- Effectiveness depends on disciplined structure and a good `AGENTS.md` index (the "lightweight identifiers"); poor structure degrades agentic navigation.
- As the corpus grows or new consumers appear, the hybrid balance must be revisited.

### Constraints Introduced

- Content is authored mechanism-agnostically (`methodology/ADR-006-writing-conventions.md`); no document is shaped for one retrieval mechanism.
- `AGENTS.md` must be maintained as the entry-point index of paths/identifiers.
- Any added retrieval/RAG layer is additive, scoped to where it pays off, and must be recorded in its own ADR (which may supersede this one).
- The repository remains tool-agnostic — no consumption path may assume a single vendor's indexing.

## References

- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) — source of "just-in-time context loading," the human file-system/indexing analogy, the hybrid strategy ("retrieving some data up front for speed, and pursuing further autonomous exploration at its discretion"), the less-dynamic-content example (legal/finance), the speed-vs-progressive-disclosure trade-off, and "the decision boundary for the 'right' level of autonomy depends on the task."
- [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- [Anthropic — Agent Skills overview (progressive disclosure)](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- `methodology/ADR-001-docs-as-code.md`, `methodology/ADR-006-writing-conventions.md`, and the in-repo 2026 re-validation
- `methodology/ADR-011-ai-mr-review-against-context.md` (the automated CI reviewer that applies this agentic strategy)
