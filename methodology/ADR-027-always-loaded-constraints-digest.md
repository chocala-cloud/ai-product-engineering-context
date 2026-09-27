---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    ai-consumption,
    context-engineering,
    always-loaded,
    generated,
    constraints,
    enforcement,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-025-operating-framework.md,
  ]
---

# ADR-027: The methodology's binding constraints are generated into an always-loaded digest

**Status:** Proposed
**Date:** 2026-09-24

## Context

[ADR-007](ADR-007-ai-consumption-retrieval-strategy.md) makes agentic, just-in-time navigation the default: an assistant loads only the documents a task needs. That is right, and this ADR does not change it. But it leaves one thing unhandled — **an agent cannot decide to load a rule it does not know exists.** Just-in-time retrieval answers "fetch what this task needs"; it says nothing about the rules that bind every task regardless of what the agent thought to fetch.

The failure is observable, not hypothetical. In a single session implementing [ADR-025](ADR-025-operating-framework.md)'s framework in the repository this method was adopted from, three separate rules were broken by an agent that had read the ADRs it considered relevant:

1. A `SKILL.md` moved from a validator-exempt directory into the canonical tree and failed [ADR-006](ADR-006-writing-conventions.md)'s frontmatter requirement — a rule nobody had loaded, because the file had never been subject to it before.
2. The very document that teaches [ADR-024](ADR-024-env-anchored-repo-references.md) violated ADR-024, in the examples it used to teach it.
3. Eight mechanical style violations landed in two new files, latent because their previous location was excluded from the linter.

Each was caught by CI, which is the point of CI. But each was written by an agent that had the method available and did not consult the part that applied. Adding more citations to more skills does not fix this: it fails whenever the applicable rule is one nobody thought to cite.

There is also a governance asymmetry worth naming. Frontmatter, link integrity and cross-repo paths have validators. Reference-never-copy, arc42 placement, atomicity and prose-first have none — no script can detect them. For those, an agent's awareness _is_ the only mechanism, and awareness cannot be left to whether the agent chose to open the right file.

The obvious response — load `methodology/` in full on every session — is roughly 43,000 tokens, and ADR-007 already considered and rejected it as _Alternative C: Full long-context dump_, on grounds that hold: cost scales with the corpus, signal is diluted in a large prompt, and it is wasteful for narrow tasks. [ADR-009](ADR-009-context-md-agent-skills.md)'s cited research points the same way, finding that context files raise inference cost by over 20% and can reduce task success.

But that rejection was of loading **everything**. Each methodology ADR already separates what it _binds_ from why it decided so: the `Constraints Introduced` subsection. All twenty-six have one. Concatenated, they are roughly 3,000 tokens — about 7% of the full corpus, and 100% of what the corpus obliges.

## Decision

Generate an **always-loaded constraints digest** and treat it as part of every session's context.

1. **Content: every methodology ADR's `Constraints Introduced` section, verbatim.** Nothing is summarised, paraphrased or abridged, so the digest cannot assert something its source ADR does not. Rationale, alternatives and consequences are deliberately excluded — they are what you read when _deciding_, not when _complying_, and they stay in the ADRs.
2. **Generated, never authored.** `_ci/gen_constraints.py` produces it from `methodology/`; the output carries a do-not-edit banner naming the generator.
3. **Staleness is a blocking CI failure.** A `--check` mode regenerates and compares; the `constraints-digest` job fails if an ADR's constraints changed without the digest being regenerated. `make constraints` regenerates it and `make check` verifies it, so the drift cannot reach `main`.
4. **A superseded ADR is excluded.** Its successor carries the constraint; a superseded ADR no longer binds.
5. **An ADR with no `Constraints Introduced` section is a generation error**, not a silent omission. The generator fails rather than emitting a digest with a hole in it — so the digest's coverage is total by construction.
6. **This completes ADR-007, it does not supersede it.** Just-in-time navigation remains the default for everything else: the digest holds lightweight, binding statements and the ADR titles that own them, and the _why_ is fetched on demand from the named ADR. That is precisely the "lightweight identifiers plus dynamic loading" model ADR-007 adopted, applied to the one class of content that cannot wait to be discovered.
7. **A generated artifact under a tool-specific directory is not a forked copy.** ADR-025 requires that anything under `.claude/` be a thin pointer or a pure mechanism, precisely to prevent divergent copies. A mechanically generated, CI-verified artifact is a third category: it cannot diverge, because divergence is a pipeline failure. This ADR admits that category, for generated content only, and only where a blocking check enforces it.

## Alternatives Considered

### Alternative A: Load `methodology/` in full on every session

- **Description:** Inject all twenty-six ADRs, complete, into every session's context.
- **Pros:** Nothing can be unknown, including every rationale; no generator, no staleness check.
- **Cons:** Roughly 43,000 tokens per session, paid on trivial questions as much as on authoring work — an 87-fold increase over the current always-loaded surface. ADR-007 rejected exactly this as Alternative C, and its stated reasons apply unchanged: signal dilution, cost scaling with the corpus, waste on narrow tasks. ADR-009's cited research adds that a large always-loaded surface can _reduce_ success.
- **Rejected because:** It buys the rationale — which nobody needs in order to comply — at 14 times the cost of the constraints, and it would require superseding ADR-007 while accepting the downsides that ADR documented.

### Alternative B: Rely on each skill reading the relevant ADRs as its first step

- **Description:** No change to session loading; every procedure in `skills/` opens with a mandatory step naming the methodology ADRs relevant to its verb.
- **Pros:** Zero always-loaded cost; pure just-in-time; needs no new decision at all.
- **Cons:** It only binds an agent that invoked a skill. All three failures described above happened during work where the method was available, and two of them in edits that no skill mediated. It also hard-codes a verb-to-ADR mapping that is wrong the moment a new ADR lands.
- **Rejected because:** It leaves uncovered the exact path by which the observed failures occurred. Retained as a complement: skills still cite the ADRs they lean on.

### Alternative C: Hand-write a short digest of the rules

- **Description:** Maintain a concise, human-authored summary of the method as an always-loaded rule file.
- **Pros:** Smallest possible surface; readable; no generator.
- **Cons:** This was tried in the repository this method was adopted from. A hand-written authoring-conventions rule under `.claude/rules/` was exactly that, and it became a third statement of rules owned by ADR-006, ADR-013 and ADR-024 and restated in `AGENTS.md` — drifting by construction, and deleted for that reason when ADR-025 landed. A hand-written digest also silently omits whatever its author did not think of.
- **Rejected because:** That repository already paid for this lesson. Generation is what makes a digest trustworthy.

### Alternative D: Add the constraints to `AGENTS.md`

- **Description:** Extend the existing agent entry point with the binding rules.
- **Pros:** One file; already the canonical orientation surface; tool-agnostic by default.
- **Cons:** `AGENTS.md` is an index — its job is to tell an agent what exists and where, and [ADR-008](ADR-008-agents-md.md) keeps it that way. Pasting 3,000 tokens of constraints into it both bloats the index and makes it a hand-maintained copy, which is Alternative C with extra steps.
- **Rejected because:** It conflates the index with the rulebook and reintroduces the drift Alternative C failed on.

## Consequences

### Positive

- Every binding rule of the method is present before anything is read, analysed or changed, without any agent having to know to fetch it.
- The rules that no validator can check — reference-never-copy, placement, atomicity, prose-first — finally have a mechanism, which is awareness that does not depend on choice.
- The digest cannot drift, cannot be edited into disagreement with its sources, and cannot silently omit an ADR: all three are blocking CI failures.
- The always-loaded cost is roughly 3,000 tokens rather than 43,000, so ADR-007's concerns about dilution and scaling are addressed rather than accepted.
- Adding a methodology ADR extends the digest automatically. There is nothing to remember.

### Negative

- The always-loaded surface grows roughly six-fold over its previous size, and is paid on every session including those that never touch a document.
- The digest carries constraints without their reasons, so an agent reading only the digest can comply with a rule while misunderstanding its purpose — and a constraint stated without its rationale is easier to apply too literally.
- One more generated artifact to keep in the pipeline, and one more way for a contributor to be surprised by a red build (mitigated: the failure message names `make constraints`).
- It depends on ADRs writing their `Constraints Introduced` section well. A constraint omitted there is invisible to the digest even though generation succeeds — the generator can detect a missing _section_, not a missing _sentence_.
- The mechanism is a Claude Code convention today. Other assistants read `methodology/` directly and get no always-loaded guarantee.

### Constraints Introduced

- Every methodology ADR **must** carry a `### Constraints Introduced` section. Generation fails otherwise, so this is enforced rather than requested.
- The digest at `.claude/rules/methodology-constraints.md` is **generated and never hand-edited**; it is regenerated with `make constraints` and verified by the blocking `constraints-digest` CI job.
- Changing a constraint means superseding the ADR that owns it (ADR-004), then regenerating. The digest is never the place a rule changes.
- The digest contains constraints only. Rationale, alternatives and consequences stay in the ADRs and are loaded on demand.
- A generated, CI-verified artifact is an admitted third category under a tool-specific directory, alongside ADR-025's thin pointer and pure mechanism — **for generated content only**, and only where a blocking check enforces currency.
- ADR-007's just-in-time model remains the default for all other content; this ADR completes it and does not supersede it.

## References

- [`methodology/ADR-007-ai-consumption-retrieval-strategy.md`](ADR-007-ai-consumption-retrieval-strategy.md) (the just-in-time model this completes, and the full-dump alternative it rejected) · [`methodology/ADR-009-context-md-agent-skills.md`](ADR-009-context-md-agent-skills.md) (the cost of an always-loaded surface, and progressive disclosure)
- [`methodology/ADR-025-operating-framework.md`](ADR-025-operating-framework.md) (the `.claude/` pointer rule this adds a third category to; the framework whose implementation exposed the failures in Context) · [`methodology/ADR-008-agents-md.md`](ADR-008-agents-md.md) (why the index is not the rulebook)
- [`methodology/ADR-004-adrs-immutable.md`](ADR-004-adrs-immutable.md) (why a constraint changes by supersession, never in the digest) · [`methodology/ADR-006-writing-conventions.md`](ADR-006-writing-conventions.md), [`methodology/ADR-013-content-origin.md`](ADR-013-content-origin.md), [`methodology/ADR-024-env-anchored-repo-references.md`](ADR-024-env-anchored-repo-references.md) (the rules broken in the observed failures)
- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) (the source of the just-in-time and lightweight-identifier model ADR-007 adopted)
