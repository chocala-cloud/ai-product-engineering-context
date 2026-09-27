---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    freshness,
    staleness,
    review,
    ci,
    last-updated,
    slack,
    governance,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-014-ownership.md,
    methodology/ADR-017-feature-lifecycle.md,
  ]
---

# ADR-016: Freshness — A Review Gate and Staleness Signals

**Status:** Proposed
**Date:** 2026-09-24

## Context

The existential risk for a trusted context repository is staleness: a confidently wrong document is worse than no document, because both humans and AI agents act on it. The top risk identified for this initiative is "the repo goes stale and becomes misleading," and the target metric is "no document older than 90 days without a review flag." Freshness therefore has to be a process with teeth, not goodwill — but a naive time-only rule is a blunt instrument, since a document can be wrong on day one or still accurate on day 100.

## Decision

Adopt a freshness mechanism that **backstops** the change-time enforcement in `methodology/ADR-017-feature-lifecycle.md`. Where ADR-017's gates force an update _when a change merges_, this mechanism catches what slips past them — slow drift with no triggering code change:

- **CI staleness check (the backstop).** A CI job flags any document whose `last_updated` (or `last_reviewed`) exceeds 90 days, producing a review flag (the target metric). It **warns** rather than blocks, so it never blocks unrelated work; the flag is surfaced for collective triage (below).
- **Frontmatter trust signal.** A `status` (`current` / `needs-review` / `deprecated`) and a `last_reviewed` date are surfaced to human readers and AI agents, so trust in a document is explicit rather than assumed.
- **Surfaced to the POs for collective triage.** The flag is posted to a shared Slack channel (**`#engineering`**), where the Product Owners review it together, **decide who updates what** (drawing on domain accountability, `methodology/ADR-014-ownership.md`), and **prioritize the work in their sprints**. There is no per-document auto-routing to a single owner — the POs assign it collectively.

The change-time / event-based update itself is ADR-017's gate, not this mechanism; this is the time-based safety net for what that gate misses.

**Implementation is deferred** — the scheduled CI job, the Slack post to `#engineering`, and any ticketing are built later. This ADR fixes the decision: the 90-day signal, the `status` / `last_reviewed` trust field, the channel, and collective PO triage.

## Alternatives Considered

### Alternative A: Time-based SLA only (the 90-day flag)

- **Description:** Flag documents purely by age.
- **Pros:** Simple and measurable; matches the stated metric.
- **Cons:** Age is a proxy — it does not know whether content is actually wrong; it misses code-driven drift that happens well within 90 days.
- **Rejected because (as the sole mechanism):** Too blunt on its own.

### Alternative B: Event-based only (update on related code change)

- **Description:** Rely solely on updating docs when related code changes.
- **Pros:** Catches real drift at its source.
- **Cons:** Depends on authors linking docs to code changes; misses slow drift that has no triggering code change.
- **Rejected because (as the sole mechanism):** Incomplete coverage.

### Alternative C: Manual periodic audit (e.g., quarterly)

- **Description:** A human reviews everything on a schedule.
- **Pros:** Human judgment; thorough.
- **Cons:** Laborious; easily skipped under delivery pressure; introduces lag.
- **Rejected because (as the sole mechanism):** Unreliable alone. (It remains a useful periodic backstop.)

### Alternative D: Trust-decay metadata only (status field, no CI)

- **Description:** Express trust via a `status` field, with no automated check.
- **Pros:** An explicit trust signal for readers and agents.
- **Cons:** No enforcement; relies entirely on people remembering to update the field.
- **Rejected because (as the sole mechanism):** No teeth.

### Alternative E: No freshness process

- **Description:** Do nothing systematic.
- **Pros:** Zero overhead.
- **Cons:** Guarantees the initiative's number-one risk.
- **Rejected because:** It is the failure mode we exist to prevent.

## Consequences

### Positive

- Staleness is surfaced automatically (the timer backstop) and explicitly (the trust signal), complementing the change-time enforcement of `methodology/ADR-017-feature-lifecycle.md`.
- Trust in any document is legible to both humans and agents.
- The POs get a shared, concrete worklist they triage and prioritize in their sprints.

### Negative

- Requires CI tooling plus frontmatter discipline.
- Risk of flag fatigue if the threshold is wrong — tune it; warn rather than block.

### Constraints Introduced

- Every document carries `last_updated` (and may carry `last_reviewed`) and a `status`.
- CI flags documents older than 90 days; flags are posted to `#engineering` for the POs to triage and prioritize collectively (assignment per `methodology/ADR-014-ownership.md`).
- This mechanism is the time-based backstop to the change-time gate in `methodology/ADR-017-feature-lifecycle.md`.
- Implementation (the scheduled CI job, the Slack post, any ticketing) is deferred; this ADR fixes the decision, not the implementation.

## References

- `methodology/ADR-014-ownership.md` (domain accountability — informs who updates what)
- `methodology/ADR-017-feature-lifecycle.md` (the change-time enforcement this backstops)
- `methodology/ADR-006-writing-conventions.md` (frontmatter: `status` / `last_reviewed`)
