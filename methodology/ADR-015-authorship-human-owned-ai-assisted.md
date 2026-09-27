---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [authorship, human-owned, ai-assisted, curation, accountability, methodology]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-013-content-origin.md,
  ]
---

# ADR-015: Authorship — Human-Owned, AI-Assisted

**Status:** Proposed
**Date:** 2026-09-24

## Context

Early framing in this methodology — `methodology/ADR-009-context-md-agent-skills.md` and `methodology/ADR-013-content-origin.md` — said source-of-truth content must be "human-written, not LLM-generated," citing research that LLM-generated context files reduce agent performance. That framing conflates two different things: _whether AI was used_ and _whether a human owns the result_.

In practice — including the authoring of these very ADRs — content is AI-drafted and human-orchestrated, then curated and refined by a person. Product will use AI to draft BDRs; engineers will use AI to draft new ADRs. The research's finding holds for one specific mode — auto-generated, _un-curated_ content — not for AI-assisted authoring under genuine human ownership. The variable that determines quality is **human ownership and curation**, not the amount of AI involved. This ADR defines that bar once, so other ADRs and all authored content reference a single canonical definition instead of restating "never LLM-generated."

## Decision

**The amount of AI used is not the criterion. Human ownership is.** AI may draft, assist, or orchestrate authoring. Source-of-truth content counts as **human-owned and curated** — acceptable regardless of AI involvement — when a named owner (the accountable PO/cell, per `methodology/ADR-014-ownership.md`) stands behind it _as if they wrote it_:

- **(a) The owner supplied the non-inferable substance** — the _why_, the constraints, the trade-offs actually weighed, the project-specific facts an AI cannot know from generic training. _This scales with how project-specific the content is:_ for ADRs, BDRs, flows, data models, and `CONTEXT.md` (high _why_), non-inferable substance is essential; for general-principle content (engineering corpus, glossary), the owner's contribution is the **selection and framing to our domain/stack**, not novel substance.
- **(b) The owner verified the output against reality** — caught and corrected plausible-but-wrong statements.
- **The review test:** can the owner defend every claim without deferring to the AI?

**Rejected mode — un-curated generation:** AI output merged with only cosmetic edits, generic enough to fit any company, that the owner cannot defend. There, AI was the author of record, not a tool.

**Process anchor:** the accountable owner's PR approval (`methodology/ADR-017-feature-lifecycle.md`) _is_ the act of taking ownership. Approving AI output you cannot defend is the anti-pattern.

### Curation checklist (for review / the PR template)

- [ ] **Substance** — Did I supply the non-inferable _why_ / project-specific facts (or, for general-principle docs, the selection and framing to our domain)?
- [ ] **Verification** — Did I check the output against reality and correct plausible-but-wrong statements?
- [ ] **Defensibility** — Can I defend every claim in review without saying "the AI wrote that"?

If any answer is "no," it is not yet owned — curate before merging.

## Alternatives Considered

### Alternative A: "No AI" absolute (the original framing)

- **Description:** Forbid LLM-generated content entirely; require everything typed by a human.
- **Pros:** Loophole-proof; simple to state.
- **Cons:** Unrealistic — everyone uses AI to draft, including the authoring of this very repository; it bans its own method and becomes ignored fiction. A rule everyone violates is worse than none.
- **Rejected because:** It measures the wrong variable (AI use, not ownership).

### Alternative B: "AI is fine" (no bar)

- **Description:** Allow any AI-generated content with no ownership requirement.
- **Pros:** Realistic; frictionless.
- **Cons:** Invites un-curated generation — exactly the quality degradation the research identified; no teeth.
- **Rejected because:** It removes the accountability that keeps the repository trustworthy.

### Alternative C: Mechanical detection / CI enforcement

- **Description:** Detect and gate "AI-generated" content automatically (a detector or a generated-by-AI flag).
- **Pros:** Automatable.
- **Cons:** AI detection is unreliable, and it measures AI-use rather than ownership — it would penalize good AI-assisted authoring and miss un-curated work that was lightly hand-edited.
- **Rejected because:** It enforces the wrong variable. Ownership is a judgment attested by the accountable owner, not a CI check — consistent with `methodology/ADR-014-ownership.md` ("automation forces the moment, not the quality").

### Alternative D: "Disclose AI use" labelling

- **Description:** Require documents to be labelled when AI-assisted.
- **Pros:** Transparency.
- **Cons:** Disclosure is not quality; it does not address curation; it adds bureaucracy without teeth.
- **Rejected because (as the mechanism):** It answers a different question than "is this owned and correct."

## Consequences

### Positive

- Matches how the team actually works (AI-assisted, human-curated), so the rule is followed rather than ignored.
- Targets the real quality variable (ownership/curation), not tooling.
- Future-proof: as AI improves, "AI-assisted" becomes the default and the principle still holds.
- Ties cleanly to `methodology/ADR-014-ownership.md` (the accountable owner is the curator) and the PR-approval moment.

### Negative

- It is a judgment, not a mechanical check — it relies on review culture and the accountable owner's integrity; a residual "fig-leaf approval" risk remains (mitigated by the defend-it test, not by text).
- The line between genuine and shallow curation is a spectrum, not a crisp threshold.

### Constraints Introduced

- Source-of-truth content must be human-owned per the bar above; AI may draft, assist, or orchestrate.
- Un-curated generation is rejected; the curation checklist applies at review.
- This is the canonical authorship bar; `methodology/ADR-009-context-md-agent-skills.md` and `methodology/ADR-013-content-origin.md` reference it rather than restating "never LLM-generated."

## References

- `methodology/ADR-009-context-md-agent-skills.md` and `methodology/ADR-013-content-origin.md` (reference this bar)
- `methodology/ADR-014-ownership.md` (the accountable owner is the curator)
- `methodology/ADR-017-feature-lifecycle.md` (PR approval = taking ownership)
- [Evaluating AGENTS.md (Gloaguen et al., ETH Zurich — arXiv 2602.11988)](https://arxiv.org/abs/2602.11988) — the primary research behind "un-curated LLM-generated context reduces agent performance"
