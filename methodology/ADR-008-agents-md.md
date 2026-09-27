---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [agents-md, entry-point, ai-agents, standard, methodology, discoverability]
related_docs:
  [
    methodology/README.md,
    AGENTS.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
  ]
---

# ADR-008: AGENTS.md as the AI Agent Entry Point

**Status:** Proposed
**Date:** 2026-09-24

## Context

When an AI assistant opens this repository, it needs a known entry point: what this repository is, how it is organized, the conventions to follow, and where to look for each kind of information. Without a standard entry file, every tool falls back on its own proprietary convention, and contributors must duplicate the same orientation instructions across several tool-specific files — which then drift apart.

`AGENTS.md` is an open, tool-agnostic format — effectively a "README for agents." Since its introduction in August 2025 it has been adopted by 60,000+ projects and by the major assistants and agent frameworks (Cursor, OpenAI Codex, Devin, Factory, Gemini CLI, GitHub Copilot, Jules, VS Code). On 9 December 2025 it was contributed to the Linux Foundation's Agentic AI Foundation (AAIF) alongside the Model Context Protocol and goose; the AAIF then grew to over 170 member organizations within four months. It is therefore no longer a single vendor's idea but a vendor-neutral, governed standard — which is exactly what a tool-agnostic context repository needs.

## Decision

Use a single `AGENTS.md` at the repository root as the canonical entry point for AI assistants. It states what the repository is, how it is organized (the arc42 mapping), the conventions, where to find what, and how to contribute. It also serves as the index of lightweight identifiers (paths) for the consumption strategy in `methodology/ADR-007-ai-consumption-retrieval-strategy.md`.

The file is tool-agnostic. If a specific tool requires its own file (for example a `CLAUDE.md`), that file must be a thin pointer to `AGENTS.md`, never a forked copy of the content.

## Alternatives Considered

### Alternative A: A single tool-specific file (CLAUDE.md, .cursorrules, or copilot-instructions.md)

- **Description:** Adopt one assistant's native context file as the canonical entry point.
- **Pros:** First-class support and best UX inside that one tool; well documented.
- **Cons:** Tool lock-in — it is not read by the other assistants the team uses, so a Cursor user gets nothing from a `CLAUDE.md`; it forces duplication the moment a second tool appears.
- **Rejected because:** A context repository meant to serve BE and FE engineers on different assistants must be tool-agnostic. (Most of these tools already read `AGENTS.md`; a tool-specific file can be a thin pointer to it.)

### Alternative B: Maintain multiple tool-specific files in parallel

- **Description:** Keep `CLAUDE.md` + `.cursorrules` + `.github/copilot-instructions.md` all at once.
- **Pros:** Best-possible native experience in every supported tool.
- **Cons:** N copies of the same orientation content drift apart immediately; every update must be made in several places; there is no single source of truth for "how agents use this repo."
- **Rejected because:** Guaranteed drift — the opposite of what this repository is for.

### Alternative C: llms.txt as the entry/index file

- **Description:** Use the proposed `llms.txt` machine-readable index as the agent-facing entry point.
- **Pros:** Simple, structured link index; easy to generate.
- **Cons:** Adoption remains low and is not gaining traction; AI crawlers and agents overwhelmingly ignore it, and no major AI vendor has committed to reading it. It targets _discovery by web crawlers_, not _in-repo agent orientation_, and it is redundant with `AGENTS.md` — maintaining both invites drift.
- **Rejected because:** Weak, uncertain adoption and redundancy with the actual standard. This repository does not maintain a separate `llms.txt`.

### Alternative D: README.md as the entry point

- **Description:** Rely on the human `README.md` to also orient AI assistants.
- **Pros:** No new file; humans already read it.
- **Cons:** The README targets humans (installation, contributing, badges) and mixes concerns; agents benefit from a file scoped to _their_ navigation needs; the standard exists precisely to separate the two audiences.
- **Rejected because:** A purpose-built, standard agent entry file outperforms overloading the README. (Both coexist; they serve different readers.)

### Alternative E: No entry file — let the agent auto-discover

- **Description:** Provide no entry point and let the assistant explore the tree on its own.
- **Pros:** Nothing to maintain.
- **Cons:** Wastes tokens and turns on rediscovery every session; behavior is inconsistent across tasks and tools; the agent may never find key conventions or the arc42 mapping.
- **Rejected because:** A small, stable index dramatically improves and stabilizes agentic navigation (it is the "external organization and indexing system" of `methodology/ADR-007`).

## Consequences

### Positive

- One tool-agnostic entry point serves every current and future assistant.
- Backed by a vendor-neutral standard (Linux Foundation AAIF), so it is durable and widely recognized.
- Doubles as the index of identifiers for just-in-time agentic navigation.
- Eliminates duplicated, drifting tool-specific orientation files.

### Negative

- A tool with no `AGENTS.md` support needs a thin pointer file (low cost).
- `AGENTS.md` must be kept current as the structure evolves (it is the first thing agents read, so staleness is high-impact).

### Constraints Introduced

- There is exactly one canonical agent entry point: `AGENTS.md` at the repo root.
- Any tool-specific context file must be a thin pointer to `AGENTS.md`, not a copy.
- No separate `llms.txt` is maintained.

## References

- [agents.md — the AGENTS.md format](https://agents.md/)
- [Linux Foundation — Formation of the Agentic AI Foundation (MCP, goose, AGENTS.md)](https://www.linuxfoundation.org/press/linux-foundation-announces-the-formation-of-the-agentic-ai-foundation) (founded 9 Dec 2025)
- [Linux Foundation — Agentic AI Foundation welcomes 97 new members](https://www.linuxfoundation.org/press/agentic-ai-foundation-welcomes-97-new-members) (membership grew to 170+ within four months of founding)
- [OpenAI — Agentic AI Foundation](https://openai.com/index/agentic-ai-foundation/) (AGENTS.md "since its release in August 2025… adopted by more than 60,000 open-source projects")
- [The state of llms.txt in 2026](https://www.aeo.press/ai/the-state-of-llms-txt-in-2026) and [llms.txt zero-usage analysis](https://aeoengine.ai/blog/llms-txt-zero-usage-ai-bots-ignore) (AI-engine commentary: AI crawlers/agents largely ignore llms.txt)
- `methodology/ADR-007-ai-consumption-retrieval-strategy.md`, `AGENTS.md`
