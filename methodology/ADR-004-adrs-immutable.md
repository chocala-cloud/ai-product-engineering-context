---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [adr, decisions, nygard, madr, immutability, methodology, decision-records]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-002-arc42-structure.md,
    decisions/_template.md,
  ]
---

# ADR-004: Record Decisions as Immutable ADRs (Nygard + MADR)

**Status:** Proposed
**Date:** 2026-09-24

## Context

Architectural decisions are the highest-value, lowest-durability knowledge in any system: they are the _why_ behind it. In practice that "why" evaporates — into Slack threads, meeting memories, and individual engineers' heads. Once it is gone, new engineers and AI assistants confidently propose changes that contradict settled decisions, because the rationale that would have stopped them is invisible. The system then erodes one well-intentioned, context-free change at a time.

An Architecture Decision Record (ADR) — introduced by Michael Nygard in 2011 — captures one decision with its Context, the Decision itself, the Alternatives considered, and the Consequences. Its load-bearing principle is **immutability**: an accepted ADR is never edited. If a decision changes, a new ADR _supersedes_ the old one, and the old one is marked superseded with a pointer to its successor. This preserves the full decision history. MADR (Markdown Architectural Decision Records, v4) adds YAML frontmatter to the Nygard structure so the records carry machine-readable metadata. (The MADR acronym has shifted over time — v3 generalized it to "Any Decision Records"; v4 reverted to "Architectural" — but in this repository "ADR" always means _Architecture_, see `methodology/ADR-012-decision-records-architecture-and-business.md`.)

These are not fringe practices in 2026: the ADR community site (adr.github.io) is active, arc42's §9 explicitly recommends ADRs in the Nygard format, and major enterprise guidance such as the Azure Well-Architected Framework features ADRs. Immutability matters doubly for AI: an agent must never retrieve a document that contradicts itself, and a clear `superseded-by` status lets it ignore decisions that no longer hold.

## Decision

Record architectural decisions as ADRs in the Nygard format with MADR YAML frontmatter, stored in this repository (docs-as-code) and reviewed via PR. Rules:

- **One decision per ADR.** Atomic records keep retrieval and reference precise.
- **Immutable once accepted.** Never edit an accepted ADR. To change a decision, write a new ADR that supersedes it; mark the old one `status: superseded-by:<id>`.
- **Standard sections:** Context, Decision, Alternatives Considered, Consequences (including Constraints Introduced), References.
- **Two series in this repo:** product/system ADRs in `decisions/`; methodology ADRs in `methodology/` (this file is one of the latter).

## Alternatives Considered

### Alternative A: RFC / design-doc process (e.g., Google-style design docs)

- **Description:** Long-form proposal documents written and reviewed before building.
- **Pros:** Rich and thorough; excellent for forward-looking proposals; fosters a strong review culture.
- **Cons:** A design doc captures a _proposal at a point in time_, not a durable, queryable decision log. They sprawl across many pages, bury the actual decision, and rot after the project ships; they have no immutability or supersede discipline; and it is hard for an agent to extract "what did we decide, and is it still true?"
- **Rejected because:** RFCs and ADRs are complementary — an RFC can _precede_ an ADR — but the durable record of _what was decided_ needs the atomic, immutable ADR form.

### Alternative B: Mutable decision log in a wiki (e.g., a Confluence "Decisions" page)

- **Description:** A running page or table of decisions, edited over time.
- **Pros:** Easy to maintain in a wiki tool; centralized and familiar.
- **Cons:** Editing in place destroys history — you can no longer see what the decision _was_ or why it changed; it lives outside the Git/code lifecycle and drifts; there is no per-decision review; and an agent may read a half-edited or internally contradictory entry.
- **Rejected because:** Mutability plus drift defeat the entire purpose; immutability is the core value we are buying.

### Alternative C: Decisions captured only in commit messages / PR descriptions

- **Description:** Rely on Git history and PR threads to hold the rationale.
- **Pros:** Zero extra artifacts; rationale is tightly coupled to the change that introduced it.
- **Cons:** Rationale ends up scattered, unstructured, and effectively unsearchable at the architecture level; PR threads mix many concerns; there is no single "here are our decisions" surface; and agents cannot reliably find or trust them.
- **Rejected because:** Not discoverable or curatable as a decision corpus. (Commits and PRs still _link to_ ADRs.)

### Alternative D: Y-statements (lightweight one-line decisions)

- **Description:** The Y-statement format — "In the context of …, facing …, we decided …, to achieve …, accepting …" — as a minimal decision record.
- **Pros:** Extremely concise; very low overhead; good for minor decisions.
- **Cons:** Too terse to capture alternatives, consequences, and the constraints a decision introduces — exactly the context an agent needs to avoid contradicting it. There is no room for the _why-not_.
- **Rejected because (as the primary format):** Insufficient context. Y-statements may be used inline for trivial decisions, but significant decisions get a full ADR.

### Alternative E: MADR format but mutable (drop immutability)

- **Description:** Keep the ADR structure but allow editing accepted records as understanding evolves.
- **Pros:** One record per topic, always "current"; fewer files over time.
- **Cons:** Loses decision history; neither an engineer nor an agent can tell what changed or why; reintroduces the "single document that contradicts its own past" risk; supersede chains are clearer for auditing.
- **Rejected because:** Immutability is the load-bearing property. The small cost of more files is worth the preserved, auditable history.

## Consequences

### Positive

- A durable, queryable record of the _why_ behind the system.
- Agents and engineers can check a proposal for consistency against settled decisions before acting.
- History is preserved through supersession rather than overwritten.
- One-decision-per-file enables precise cross-reference.
- A recognized, portable format.

### Negative

- Discipline is required to actually write ADRs at decision time.
- The file count grows over time (acceptable; the `superseded-by` status keeps the current state unambiguous).
- Judgment is needed on what is "ADR-worthy" (guideline: significant, hard-to-reverse, or cross-cutting decisions).

### Constraints Introduced

- Accepted ADRs are never edited — supersede only.
- Every significant architectural or methodology decision gets an ADR.
- A superseded ADR must point to its successor via the `status` field.
- Product and methodology ADRs live in separate series (`decisions/` vs `methodology/`).

## References

- [Michael Nygard — Documenting Architecture Decisions (2011)](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
- [adr.github.io — Architectural Decision Records](https://adr.github.io/)
- [MADR — Markdown Architectural Decision Records](https://adr.github.io/madr/)
- [Azure Well-Architected Framework — Maintain an architecture decision record](https://learn.microsoft.com/azure/well-architected/architect-role/architecture-decision-record) ("The ADR serves as an append-only log. Don't go back and edit accepted records… write a new record that supersedes the original")
- [arc42 §9 — Architecture decisions](https://docs.arc42.org/section-9/)
- `decisions/_template.md`, `methodology/README.md`
