---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    lifecycle,
    bdr-first,
    decisions-before-tasks,
    definition-of-done,
    update-enforcement,
    ci-gate,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-014-ownership.md,
    methodology/ADR-016-freshness-review-gate.md,
  ]
---

# ADR-017: Feature Lifecycle Anchored on the Context Repo (with Update Enforcement)

**Status:** Proposed
**Date:** 2026-09-24

## Context

Two failures sit at opposite ends of building a feature: starting work that contradicts agreed decisions (because no one checked the source of truth), and ending with a repository that has gone stale (because no one updated it). A defined lifecycle that routes every feature **through** the context repository — at entry and at exit — prevents both, and is what makes the repository unavoidably present in how work is done (its discoverability, `methodology/ADR-019-discoverability.md`, follows from this).

This organization's flow shapes the lifecycle: the business is discussed with its technical counterpart (which may reshape it) until it is closed; decisions precede tasks; technical tasks must respect what the repository mandates; and the repository is updated when the work completes.

This ADR defines both the **lifecycle (the policy)** and how its gates are **enforced (the mechanism)** — they were previously split but are the same loop. It ties together ownership (`methodology/ADR-014-ownership.md`), AI conformance review (`methodology/ADR-011-ai-mr-review-against-context.md`), and the freshness backstop (`methodology/ADR-016-freshness-review-gate.md`).

## Decision

### The lifecycle (policy)

Every feature follows this mandatory lifecycle, anchored on the context repository:

1. **Business decided → BDR (entry gate).** Before tasks are defined, the business is discussed with the technical counterpart (which may shape it) until closed; the decision is recorded as a **BDR merged to `main`**. Where a business decision is involved, there is no epic without its BDR.
2. **Architecture decided → ADRs.** The BDR drives the necessary ADRs (if any), merged before implementation. **Decisions precede tasks.**
3. **Tasks respect the repository (mandatory input).** Technical tasks (GitHub Issues) must respect what the repository dictates as mandatory — accepted ADRs, patterns, per-repo `CONTEXT.md`. Conformance is checked by the AI reviewer (`methodology/ADR-011-ai-mr-review-against-context.md`) and human review.
4. **Update at Definition of Done (exit gate).** At task/epic completion, the descriptions are updated. The epic is not done until the repository reflects the implemented design.

The repository is therefore the **start and the end** of every feature: an entry gate (BDR/ADR-first) and an exit gate (update-at-DoD). This is a lightweight amendment to the existing epic → tasks → done flow, not a new methodology.

### Enforcement (how the gates are made real)

Automation forces the _moment of decision_ (the update cannot be forgotten), not the _quality_ of the content (which stays with the accountable PO — `methodology/ADR-014-ownership.md`):

- **CI merge-gate (baseline, tier-agnostic).** Every code PR must link the corresponding context-repo PR or mark "N/A — no architectural/business change"; CI fails the check otherwise, blocking merge. Path heuristics (changes to API contracts, proto, schema, or a new service) **disallow N/A** so it cannot be rubber-stamped on high-impact changes. It may run as a warning during initial adoption, then switch to blocking.
- **Epic Definition-of-Done gate.** Each feature epic automatically gets an "update context repo" task assigned to the accountable cell; the epic cannot close until it is done.
- **Freshness backstop.** CI flags documents older than 90 days, surfaced to the POs for collective triage (`methodology/ADR-016-freshness-review-gate.md`) — catches whatever slipped past the merge-time gate.

A native hard block (cross-repository PR dependencies) is deliberately **not** used (see Alternative E).

## Alternatives Considered

### Alternative A: No defined lifecycle (ad-hoc)

- **Description:** Let features start and finish however the team improvises.
- **Pros:** Zero process.
- **Cons:** Tasks get built that contradict agreed decisions; the repository goes stale — both top risks.
- **Rejected because:** It permits exactly the two failures this ADR exists to prevent.

### Alternative B: Exit gate only (enforce updates, no entry gate)

- **Description:** Require updating the repo at DoD but not BDR/ADR-first.
- **Pros:** Lighter; one gate.
- **Cons:** Work begins without grounding in agreed decisions, so you may build the wrong thing and document it afterward.
- **Rejected because:** Documenting after the fact does not stop misaligned work; decisions must precede tasks.

### Alternative C: Decisions captured in epics/tickets, not as BDRs/ADRs in the repo

- **Description:** Record the business/architecture rationale inside GitHub issues.
- **Pros:** No separate repository step.
- **Cons:** Decisions scatter across tickets, are not in the source of truth, are not consultable or immutable, and cannot be validated against.
- **Rejected because:** It defeats the purpose of a single source of truth for decisions.

### Alternative D: A heavyweight stage-gate process (formal approvals per phase)

- **Description:** Add formal phase approvals and sign-offs throughout.
- **Pros:** Maximum rigor.
- **Cons:** Bureaucratic; slows delivery; resented.
- **Rejected because:** Two lightweight gates (entry/exit) deliver grounding and freshness without the ceremony.

### Alternative E: Native hard block via PR dependencies

- **Description:** Mark each code PR as dependent on its context-repo PR so the hosting platform blocks the code merge until the docs merge.
- **Pros:** The strongest possible guarantee.
- **Cons:** Too much friction — every change blocked on a second PR; slows delivery; GitHub has no native cross-repository PR dependency, so it needs a third-party app or a bespoke status check.
- **Rejected because:** The friction outweighs the marginal guarantee over the CI gate plus the epic DoD gate.

### Alternative F: No enforcement (rely on goodwill / Definition of Done alone)

- **Description:** State the lifecycle and trust people to follow it, with no automated gate.
- **Pros:** Zero tooling.
- **Cons:** Under delivery pressure, documentation is dropped first; a goodwill-only DoD is exactly how repositories go stale.
- **Rejected because:** The lifecycle needs a forcing function to be real.

## Consequences

### Positive

- Tasks are grounded in agreed decisions (the entry gate prevents building against the architecture).
- The repository stays current (the exit gate, enforced).
- The repository is structurally the start and end of work, which is what makes it discoverable (`methodology/ADR-019-discoverability.md`).
- Decisions live in the source of truth, not scattered across tickets.
- "Forgot to update" becomes "could not merge without addressing it."

### Negative

- It is a process change requiring organizational buy-in — **adoption is the primary risk** (see Rollout).
- It adds two gates (lightweight, but real) and requires CI tooling plus GitHub issue/project automation.
- The N/A escape can be abused on trivial-looking but significant changes (mitigated by path heuristics plus PO review).
- The gate forces the _moment_, not the _quality_ — quality stays with the accountable PO.
- Judgment is needed on when a BDR is warranted — not every trivial change is a business decision.

### Constraints Introduced

- Where a business or architectural decision is involved, there is no epic without its BDR/ADR merged.
- Technical tasks must respect the repository's mandatory dictates.
- An epic is not done until the repository is updated; code PRs must link a context update or a justified N/A (CI-gated; N/A disallowed on high-impact paths).
- Decisions live as BDRs/ADRs in the repository, not only in tickets.
- Native PR-dependency hard blocking is not used.

## Rollout (dependency, not a decision)

This lifecycle only works if the organization adopts it: communicate the change, secure leadership/squad buy-in, and wire the gates into the epic template + Definition of Done + CI. Adoption — not tooling — is the primary risk, consistent with the widely observed pattern that documentation initiatives fail on adoption, not technology.

## References

- `methodology/ADR-012-decision-records-architecture-and-business.md` (BDR vs ADR)
- `methodology/ADR-014-ownership.md` (who maintains it) · `methodology/ADR-011-ai-mr-review-against-context.md` (conformance review) · `methodology/ADR-016-freshness-review-gate.md` (the freshness backstop)
- `methodology/ADR-019-discoverability.md` (discoverability follows from this lifecycle)
- [GitHub — About protected branches and required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) (where the CI merge-gate is enforced; a native PR-dependency hard block was considered and rejected) · [Scrum Guide — Definition of Done (the Increment's commitment)](https://scrumguides.org/scrum-guide.html#the-increment)
