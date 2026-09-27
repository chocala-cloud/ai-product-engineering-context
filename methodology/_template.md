---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: YYYY-MM-DD
status: proposed
tags: [methodology]
related_docs: [methodology/README.md]
---

# ADR-NNN: [Title]

**Status:** Proposed | Accepted | Superseded by ADR-NNN
**Date:** YYYY-MM-DD

> This template is for **methodology ADRs** (`methodology/`) — decisions about how this
> repository itself is built and maintained. It is the **lean core**: Context · Decision ·
> Alternatives Considered · Consequences · References. The operational sections in
> `decisions/_template.md` (ITsec, Rollback, Testing, Monitoring) are for architecture ADRs
> and are not used here. Immutable once accepted: supersede, never edit (ADR-004). The pull
> request that merges this ADR is the canonical review/approval record.

## Context

What is the situation this decision responds to? State the problem, the forces at play, and
enough background that a reader (human or agent) with no prior context understands why a
decision was needed. Self-contained: summarize what other documents say inline rather than
assuming the reader has them open.

## Decision

What was decided, and how it works in this repository. Be specific and concrete — enough
that an agent can tell whether a new proposal is consistent with or contradicts this decision.

## Alternatives Considered

List the real options that genuinely challenge the decision — not strawmen.

### Alternative A: [Name]

- **Description:** What it is
- **Pros:** Why it could have worked
- **Cons:** Why it falls short
- **Rejected because:** The deciding reason

### Alternative B: [Name]

- **Description:** What it is
- **Pros:** Why it could have worked
- **Cons:** Why it falls short
- **Rejected because:** The deciding reason

## Consequences

### Positive

- What improves as a result of this decision.

### Negative

- What tradeoffs were accepted; what becomes harder or more constrained.

### Constraints Introduced

- The binding rules this decision adds, written as clear, enforceable statements. **This
  section is mandatory**: `_ci/gen_constraints.py` copies it verbatim into the always-loaded
  digest (ADR-027), and generation fails if it is missing.

## References

- Related methodology ADRs (repo-relative paths), external sources, or discussions.
