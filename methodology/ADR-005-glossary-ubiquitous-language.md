---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    glossary,
    ubiquitous-language,
    ddd,
    bounded-context,
    disambiguation,
    domain,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    glossary/README.md,
    methodology/ADR-002-arc42-structure.md,
    methodology/ADR-006-writing-conventions.md,
  ]
---

# ADR-005: A Glossary Enforcing Ubiquitous Language

**Status:** Proposed
**Date:** 2026-09-24

## Context

The same word routinely means different things in a software organization. "Property" can be a rental unit or a Java/Kotlin object attribute; "tenant" can be a customer organization or a database multi-tenancy mechanism; "booking," "account," and "member" carry different meanings to product, finance, and engineering. Without a shared, authoritative vocabulary, humans miscommunicate and AI assistants conflate distinct concepts — producing ambiguous or outright wrong designs. Disambiguation is one of the most frequently needed kinds of context, for both people and agents.

This is the problem Domain-Driven Design's **Ubiquitous Language** addresses (Eric Evans, 2003/2004; described by Martin Fowler): the entire team — and, in our case, the AI assistants — use exactly the same terms to mean exactly the same things, and a glossary is the mechanism that enforces it. arc42 reserves section §12 for exactly this purpose.

A second DDD principle is decisive for _how the glossary is structured_: the Ubiquitous Language is defined **within a bounded context**, not globally. Evans's _DDD Reference_ defines it as "a language… used by all team members **within a bounded context**," and Fowler's canonical write-up shows the same term legitimately meaning different things in different contexts ("polysemes [that] could be smoothed over in conversation but **not in the precise world of computers**"), with Evans noting that "total unification of the domain model for a large system **will not be feasible or cost-effective**." arc42 §12 reinforces this — its goal is "no synonyms and homonyms" — but, importantly, arc42 §12 prescribes a glossary _section_ in term/definition table form; it does **not** prescribe a single file. For a multi-domain company, a single monolithic glossary structurally forces one definition per term and so cannot represent the legitimate per-context homonyms DDD describes.

## Decision

Maintain the glossary (arc42 §12) **split per bounded context**, under a `glossary/` folder rather than a single file:

- **One glossary file per bounded context** (`glossary/<context>.md`), each an arc42 §12 term/definition table. This _is_ the Ubiquitous Language, scoped where DDD says it lives.
- **A small `glossary/shared-kernel.md`** for terms that are genuinely identical across **all** contexts (e.g. decision-record vocabulary). Kept deliberately small; ambiguous terms are not promoted here.
- **An index / Context Map** ([`glossary/README.md`](../glossary/README.md)) that lists the contexts and is the single place that records **homonyms** — the same word meaning different things in different contexts — linking to each definition. This satisfies §12's "no homonym confusion" goal without forcing a lossy merge.

Each entry is concise (one or two sentences) and disambiguates collisions explicitly (for example, "property" as a domain entity versus a code attribute, or "tenant" as a customer organization versus a database multi-tenancy mechanism). Business terms are defined with domain experts, not invented by engineers alone. All other documents use these terms consistently; when a term is ambiguous, documents link to its glossary entry. If a single rendered "§12 Glossary" view is ever wanted, a build step concatenates the per-context files — physical split, logical section.

A single flat `glossary.md` remains acceptable only at small scale — one team, one bounded context, a short term list — which is not the multi-domain case this repository targets.

## Alternatives Considered

### Alternative A: No glossary — rely on context

- **Description:** Let readers and agents infer term meaning from surrounding context.
- **Pros:** Zero maintenance.
- **Cons:** Ambiguity persists; agents conflate distinct concepts; new engineers misread domain terms; the same word is used inconsistently across documents.
- **Rejected because:** Disambiguation is high-value and cheap to provide; its absence is a leading cause of wrong AI output.

### Alternative B: Data dictionary (database/schema-level definitions)

- **Description:** Define terms through database tables and columns.
- **Pros:** Precise; close to the persisted data.
- **Cons:** Captures storage, not business meaning; misses non-persisted concepts, roles, and states; reads as schema, not domain language; inaccessible to non-technical stakeholders.
- **Rejected because:** It documents the wrong layer — the column, not what the term _means_ in the domain.

### Alternative C: Inline definitions scattered across documents

- **Description:** Define each term ad hoc where it first appears, with no authoritative home.
- **Pros:** Definitions sit in context.
- **Cons:** No single source of truth; definitions drift and contradict each other across files; an agent cannot find "the" definition; it violates self-containment (a reader of one document does not see the definition in another).
- **Rejected because:** There is no authoritative source to disambiguate against. _(Note: this is distinct from the chosen split-per-bounded-context approach — that gives each term one authoritative home in its context's glossary file, indexed by the Context Map; "scattered inline" has no authoritative home at all.)_

### Alternative F: A single monolithic `glossary.md` for the whole company

- **Description:** One flat alphabetical file holding every term across every domain (the earlier version of this decision).
- **Pros:** One place to look; trivially simple; fine for a single team / single context.
- **Cons:** Contradicts DDD's core teaching that the Ubiquitous Language is per bounded context — a single file structurally forces one meaning per term, so a legitimate homonym ("Booking" in Reservations vs Billing) must either pick a wrong winner or hack context inline. It also becomes a merge/ownership hotspot edited by every squad, hurts findability and AI retrieval, and contradicts this methodology's own atomicity rule (`methodology/ADR-006-writing-conventions.md`).
- **Rejected because:** It misrepresents a multi-domain domain and works against ownership, freshness, retrieval, and the framework (DDD) the company has adopted. Acceptable only below the multi-context threshold.

### Alternative D: Formal ontology / taxonomy tool (OWL/SKOS or a taxonomy manager)

- **Description:** Model the domain formally with a knowledge-representation tool.
- **Pros:** Rich relationships; supports machine reasoning.
- **Cons:** Heavy; steep learning curve; overkill for the goal; not how engineers or coding agents consume context; a significant ongoing maintenance burden.
- **Rejected because:** Disproportionate to the need. A concise Markdown glossary delivers the disambiguation value at a fraction of the cost.

### Alternative E: Glossary embedded in code (enums, types, the domain model)

- **Description:** Let the code's types and enums be the canonical vocabulary.
- **Pros:** Always in sync with the code; a single source for engineers.
- **Cons:** Invisible to non-technical contributors (PMs, ops, support); captures the _what_ but not the nuance or _why_; not every term is a code type; definitions fragment across repositories.
- **Rejected because:** It excludes business stakeholders and cross-cutting terms. (The code and the glossary should agree, but the human- and agent-facing source of truth is the glossary.)

## Consequences

### Positive

- A single authoritative vocabulary for humans and AI assistants.
- Frequently retrieved/read context that prevents concept conflation.
- Cheap to maintain (short entries); high impact on output quality and onboarding.

### Negative

- Requires upkeep as the domain evolves and new terms appear.
- Needs domain-expert input for business terms, not only engineering input.

### Constraints Introduced

- The glossary is the authoritative source of terminology (arc42 §12), split **per bounded context** under `glossary/`, with a small `shared-kernel.md` and an index that serves as the Context Map for homonyms.
- A term lives in its bounded context's file; only context-invariant terms go in the shared kernel; cross-context homonyms are recorded in the Context Map.
- Documents use glossary terms consistently and link to entries when a term is ambiguous.
- Business terms are defined with domain experts.

## References

- [Martin Fowler — Ubiquitous Language](https://martinfowler.com/bliki/UbiquitousLanguage.html)
- [Martin Fowler — Bounded Context](https://martinfowler.com/bliki/BoundedContext.html) (the same term means different things across contexts; total unification is not cost-effective)
- [Domain-Driven Design Reference (Eric Evans)](https://www.domainlanguage.com/ddd/reference/) (Ubiquitous Language is defined _within a bounded context_)
- [arc42 §12 — Glossary](https://docs.arc42.org/section-12/) (a glossary _section_ in table form; no single-file requirement)
- `glossary/README.md`, `methodology/ADR-002-arc42-structure.md`, `methodology/ADR-006-writing-conventions.md`
