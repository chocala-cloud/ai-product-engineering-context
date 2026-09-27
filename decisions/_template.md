---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: YYYY-MM-DD
status: proposed
authors: []
tags: []
related_docs: []
---

# ADR-NNN: [Title]

**Status:** Proposed | Accepted | Deprecated | Superseded by ADR-NNN
**Date:** YYYY-MM-DD
**Authors:** [name(s)]
**Supersedes:** ADR-NNN (if applicable)

> This template is for **Architecture Decision Records** (`decisions/`). The
> operational sections marked _(optional)_ are filled in only when relevant —
> omit them or mark them N/A otherwise; do not pad a trivial ADR. Approvals are
> not recorded in the document: **the PR that merges this ADR is the canonical
> review/approval record.**

## Overview

One short, front-loaded paragraph: what this decision is and why it matters.
A reader (human or agent) should know within the first sentences whether this is
the document they need.

## Motivation / Context

What is the situation? List the current problems and limitations, and the
problem you are trying to solve. Include enough background that a reader with no
prior context understands why this decision was necessary. Self-contained — do
not reference external documents without summarizing the key point inline.

## Decision

What was decided and how it works. Be specific and concrete — enough detail that
an agent can determine whether a new proposal is consistent with or contradicts
this decision.

### Monitoring (optional)

How the result of this decision is observed (metrics, logs, alerts, dashboards).

### Feature toggle (optional)

If the change ships behind a flag: the toggle name, default, and rollout plan.

## Alternatives Considered

List the real options that genuinely challenge the decision — not strawmen.

### Alternative A: [Name]

- **Description:** What it is
- **Pros:** Why it could have worked
- **Cons:** Why it was rejected

### Alternative B: [Name]

- **Description:** What it is
- **Pros:** Why it could have worked
- **Cons:** Why it was rejected

## Risk Assessment — ITsec (optional)

Fill in when the decision touches security or data; otherwise mark N/A.

- **Information impacted:** Which data and information assets are affected
  (databases, reporting, PII, credentials, etc.).
- **Trust principles at risk:** Security · Availability · Processing integrity ·
  Confidentiality · Privacy — note which apply.
- **Risk rating:** LOW | MEDIUM | HIGH | EXTREME (likelihood × severity).
- **Mitigation:** What reduces the risk.

## Consequences

### Positive

- What improves as a result of this decision.

### Negative

- What tradeoffs were accepted; what becomes harder or more constrained.

### Constraints Introduced

- What future decisions are now constrained by this one; what patterns must be
  followed as a result.

## Impact (optional)

Systems, data, or teams affected by this change.

## Testing (optional)

What testing the change requires.

## Rollback Plan (optional)

How to revert if the decision proves wrong.

## Next Steps (optional)

Implementation follow-ups.

## References

- Links to related ADRs/BDRs, external docs, or discussions.
