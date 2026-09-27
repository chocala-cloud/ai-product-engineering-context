---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    context-md,
    agent-skills,
    skill-md,
    progressive-disclosure,
    per-repo,
    methodology,
    human-owned,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-008-agents-md.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
    methodology/ADR-015-authorship-human-owned-ai-assisted.md,
  ]
---

# ADR-009: Per-Repo CONTEXT.md, Human-Owned, Evolving to the Agent Skills Standard

**Status:** Proposed
**Date:** 2026-09-24

## Context

The cross-cutting context repository describes the system as a whole, but each individual service repository has implementation-level specifics that an AI assistant needs _before_ it changes code there: the exact build and test commands, conventions that override language/framework defaults, hard "never do X" constraints, and non-standard tooling. This information is per-repo and largely non-inferable from a quick scan — it is the knowledge a senior engineer on that repo carries in their head.

Two findings shape how to capture it. First, empirical research on AI context files indicates that LLM-generated context files tend to _reduce_ agent performance relative to human-curated ones, and that generic architectural overviews add token cost without measurable benefit — the sections that actually help are concrete and directly applicable (Commands, Conventions, Forbidden, Non-standard tooling). The primary source is the ETH Zurich study _Evaluating AGENTS.md_ (Gloaguen et al., arXiv 2602.11988); note its broader, more skeptical result — context files of _either_ origin tend to reduce success versus no context and raise inference cost by over 20%, with human-authored files faring better than generated ones. The practical implication reinforces this decision: keep the per-repo file **minimal, high-signal, and human-owned**, not a generated overview. Second, the industry has converged on a standard for packaging on-demand procedural knowledge: Anthropic's **Agent Skills** (the `SKILL.md` open standard, released 18 December 2025 and since adopted by OpenAI Codex, Gemini CLI, and GitHub Copilot). Agent Skills formalize **progressive disclosure** in three stages — discovery (the agent loads only a skill's name and description), activation (when a task matches, it loads the full `SKILL.md`), and execution (it loads bundled files or code only as needed). A per-repo `CONTEXT.md` is, in effect, a proto-skill, so aligning with the standard is the natural evolution.

## Decision

Maintain a per-repo `CONTEXT.md`, **human-owned** (AI may draft or assist; a named human owns and curates it — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md`), kept short (≈150 lines), containing only high-signal, non-inferable content under the sections **Commands**, **Conventions**, **Forbidden**, and **Non-standard tooling**. Evolve these toward the Agent Skills (`SKILL.md`) standard and its progressive-disclosure model as tooling adoption matures: a short, discoverable description up front; full instructions loaded on activation; referenced files loaded on demand. This is tool-agnostic and is the per-repo complement to the central context, consistent with the just-in-time/progressive-disclosure strategy in `methodology/ADR-007-ai-consumption-retrieval-strategy.md`.

## Alternatives Considered

### Alternative A: A per-repo AGENTS.md only (no separate CONTEXT/skill)

- **Description:** Put per-repo implementation guidance into a per-repo `AGENTS.md` and nothing else.
- **Pros:** A single file and a single standard per repo.
- **Cons:** `AGENTS.md` is the entry/navigation file; folding deep, conditional implementation constraints into it bloats it and mixes "how to navigate this repo" with "how to build correctly here." The Agent Skills model separates a short discoverable description from deep content precisely to keep the always-loaded surface small.
- **Rejected because:** Separation of concerns and progressive disclosure. (For a very small repo, merging is acceptable; a per-repo `AGENTS.md` can simply point to the skill/CONTEXT.)

### Alternative B: CLAUDE.md per repo

- **Description:** Use Claude Code's native per-repo file.
- **Pros:** First-class in Claude Code.
- **Cons:** Tool lock-in — the same objection as `methodology/ADR-008-agents-md.md`; other assistants and future workflows do not read it.
- **Rejected because:** It is not tool-agnostic; `AGENTS.md`/Agent Skills are the cross-tool standards.

### Alternative C: LLM-generated context files (un-curated)

- **Description:** Auto-generate each repo's context file from the codebase and merge it with little or no curation.
- **Pros:** Low authoring effort; scales across many repos.
- **Cons:** Research shows _un-curated_ LLM-generated context files reduce agent performance versus human-curated ones; generic overviews are low-signal; generation with no owner misses the non-inferable constraints (the "never do X", the non-obvious command) that are the whole point.
- **Rejected because:** _Un-curated_ auto-generation produces generic, low-signal files. AI drafting _with genuine human ownership and curation_ is accepted — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md`; what is rejected is generation with no owner who curates it.

### Alternative D: RAG over the repository instead of a curated context file

- **Description:** Embed each repository and retrieve chunks instead of authoring a context file.
- **Pros:** No file to author or maintain.
- **Cons:** Per `methodology/ADR-007-ai-consumption-retrieval-strategy.md`, pre-indexing a frequently-changing code repo is the worst case for an index; assistants already grep code effectively; the missing piece is curated _constraints and conventions_, which RAG over code does not surface.
- **Rejected because:** It does not address the actual gap — non-inferable, curated guidance.

### Alternative E: A single global context file (no per-repo files)

- **Description:** Keep all per-repo specifics in the central repository, with nothing in each repo.
- **Pros:** One place to look.
- **Cons:** Commands, forbidden patterns, and tooling are inherently repo-local; a global file becomes large and mostly irrelevant to any single task; it violates atomicity and undercuts progressive disclosure.
- **Rejected because:** Wrong granularity — per-repo specifics belong with (or indexed against) their repo.

## Consequences

### Positive

- High-signal, non-inferable per-repo guidance that measurably helps agents and onboarding.
- Human-owned, curated content avoids the performance penalty of _un-curated_ generation.
- Progressive-disclosure alignment keeps the always-loaded surface small and loads depth on demand.
- Tool-agnostic and forward-compatible with the Agent Skills standard.

### Negative

- Requires human authoring and upkeep per repository (mitigated by the ≈150-line cap and the fixed, concrete sections).
- The `SKILL.md` ecosystem is still maturing; the evolution is incremental, not a one-time migration.

### Constraints Introduced

- Per-repo context is human-owned (AI may draft/assist); un-curated auto-generation is rejected — see `methodology/ADR-015-authorship-human-owned-ai-assisted.md`.
- Content is limited to non-inferable, high-signal sections (Commands, Conventions, Forbidden, Non-standard tooling) and kept short.
- The format evolves toward the Agent Skills (`SKILL.md`) standard and progressive disclosure; it remains tool-agnostic.

## References

- [Anthropic — Agent Skills overview (progressive disclosure)](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
- [Agent Skills: progressive disclosure as a system design pattern (SwirlAI)](https://www.newsletter.swirlai.com/p/agent-skills-progressive-disclosure)
- [Evaluating AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents? (Gloaguen et al., ETH Zurich — arXiv 2602.11988)](https://arxiv.org/abs/2602.11988) — primary source for the context-file performance finding
- [How to build your AGENTS.md / CONTEXT.md (Augment Code)](https://www.augmentcode.com/guides/how-to-build-agents-md) — secondary guide relaying the same finding
- `methodology/ADR-008-agents-md.md`, `methodology/ADR-007-ai-consumption-retrieval-strategy.md`
