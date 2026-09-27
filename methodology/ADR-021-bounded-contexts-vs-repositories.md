---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    bounded-context,
    repository,
    glossary,
    context-md,
    ddd,
    c4,
    two-axes,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-002-arc42-structure.md,
    methodology/ADR-003-c4-model.md,
    repos/README.md,
    glossary/README.md,
  ]
---

# ADR-021: Bounded Contexts vs Repositories — The Two Axes of the Context Repository

**Status:** Proposed
**Date:** 2026-09-24

## Context

The repository is organised along two concerns that are easy to conflate: **what the system means and does** (the domain) and **how each codebase is built** (the repository). The confusion is acute at bootstrap when most of the domain lives in a single service — a modular monolith whose code **modules** happen to coincide one-to-one with the **bounded contexts** of the domain, as was the case in the repository this method was adopted from. That coincidence makes it look as if the glossary is organised "per module" or "per repository" — it is not.

As the system grows into many repositories — BFFs (backend-for-frontend, with frontend-specific presentation logic), gateways (routing/proxy), a workflow orchestrator (saga/journey orchestration), and others — a repository-centric organisation of the _domain_ would fragment the Ubiquitous Language: a single bounded context whose domain lives in the core service, whose presentation lives in a BFF, and whose exposure lives in the gateway would be torn across three places, and non-domain repositories (gateway, BFF) would pollute the domain vocabulary with terms that are not domain language. Domain-Driven Design is explicit that the Ubiquitous Language is defined **within a bounded context** (`methodology/ADR-005-glossary-ubiquitous-language.md`), and a bounded context is a _domain_ boundary, not a deployment or code-organisation boundary. This ADR records the relationship explicitly so the structure scales predictably.

## Decision

Organise the context repository along **two orthogonal axes**, and never collapse them into one:

- **Domain axis — the bounded context.** `glossary/`, `data-models/`, `decisions/` (ADRs) and `flows/` are organised by **bounded context** (DDD), the unit of domain meaning (`methodology/ADR-005-glossary-ubiquitous-language.md`, `methodology/ADR-002-arc42-structure.md`). A **glossary file is created per bounded context**, never per repository or per code module. Within this axis each arc42 section holds a **different slice** of a context and they must not be conflated: the **`glossary/` file holds only the Ubiquitous Language** (the §12 term/definition list, plus the named states/types that are themselves vocabulary); a context's **overview and domain model** live in `data-models/` (§5), and its **runtime behaviour and lifecycle** in `flows/` (§6). A glossary file is **not** a per-module dossier.
- **Repository axis — the codebase.** `repos/<repo>/CONTEXT.md` and `repos.md` are organised by **repository** (≈ a C4 container, `methodology/ADR-003-c4-model.md`), the unit of "how this code is built" (`methodology/ADR-009-context-md-agent-skills.md`). **Every repository gets a `repos/<repo>/CONTEXT.md`.**

The mapping between the axes is **many-to-many**: a bounded context may span several repositories, and a repository may host many bounded contexts or none. Concretely:

- A repository earns a **glossary file only when it introduces a genuinely new Ubiquitous Language** (e.g. a workflow orchestrator that coins _workflow / journey / saga / step / compensation_). It does **not** get one for being a separate deployable.
- **Presentation and infrastructure repositories** (BFF, gateway) are documented on the **repository axis** — their `CONTEXT.md` — plus `flows/`, `patterns/`, `integrations/` and `infrastructure/` as appropriate. They reuse existing domain terms and **do not create domain glossary files**; a BFF gets one only if it owns real presentation vocabulary (a "view/experience" context), which is the exception.
- **Behaviour that crosses repositories** (e.g. "create a subscription": frontend → gateway → BFF → core service → billing system) is documented as a **`flows/`** document; its cross-cutting mechanics, as a **`patterns/`** document. It is not a glossary entry.
- A core service whose modules coincide with bounded contexts is a **special case** (a DDD modulith holding the core domain — the "raw domain"), not the general rule.

## Alternatives Considered

### Alternative A: Organise the domain docs (glossary included) per repository

- **Description:** One glossary/domain grouping per repository.
- **Pros:** A 1:1 map to the code; a simple mental model while there is one domain repo.
- **Cons:** Fragments the Ubiquitous Language the moment a context spans repos (domain in the core service, presentation in a BFF, exposure in the gateway); forces non-domain repos into the domain vocabulary; contradicts DDD and `methodology/ADR-005-glossary-ubiquitous-language.md`.
- **Rejected because:** It conflates a deployment boundary with a domain boundary — the exact error this ADR prevents.

### Alternative B: Organise the glossary per code module

- **Description:** Mirror the core service's code modules as the glossary structure.
- **Pros:** Matches a bootstrap reality where modules and contexts coincide.
- **Cons:** A module is an implementation detail of one repository; the scheme does not generalise to a polyrepo system; it bakes a coincidence into a rule.
- **Rejected because:** Wrong granularity — the glossary follows the domain (bounded context), and module≈context here is incidental, not the principle.

### Alternative C: A single combined axis (one grouping that mixes repos and contexts)

- **Description:** One folder/grouping per "thing", blurring repository and context.
- **Pros:** Fewer concepts to explain.
- **Cons:** Forces a false choice whenever a context spans repos or a repo spans contexts; "what does it mean?" and "how is it built?" are genuinely different questions with different audiences.
- **Rejected because:** It collapses two orthogonal concerns and breaks down precisely where the system is most interesting (the seams).

### Alternative D: A glossary file for every repository, including BFF/gateway

- **Description:** Uniformly create a glossary per repo regardless of whether it has domain language.
- **Pros:** Mechanically uniform; no judgement call.
- **Cons:** Most repos own no domain language, producing empty, duplicative, or presentation-noise files that dilute the glossary's disambiguation value.
- **Rejected because:** The glossary exists for domain Ubiquitous Language, not for every codebase; `repos/<repo>/CONTEXT.md` is the right home for per-repo specifics.

## Consequences

### Positive

- The Ubiquitous Language stays whole no matter how the code is split across repositories.
- New repositories slot in predictably: always a `CONTEXT.md` and contributions to `flows/`/`patterns/`; a glossary file only when they bring new domain language.
- A clear, single home for cross-repository behaviour (`flows/`) and cross-cutting mechanics (`patterns/`).
- Consistent with C4 (repository ≈ container, `methodology/ADR-003-c4-model.md`) and arc42 (`methodology/ADR-002-arc42-structure.md`).

### Negative

- Requires judgement on whether a repository introduces a genuinely new bounded context.
- The many-to-many mapping must stay navigable — handled by the glossary Context Map (`glossary/README.md`), `repos.md`, and `related_docs` cross-references.
- Contributors must internalise that "module/repository ≠ bounded context."

### Constraints Introduced

- Glossary files are **per bounded context**, never per repository or per code module, and hold **only** the §12 Ubiquitous Language (term/definition, plus the named states/types that are themselves vocabulary); a context's overview and domain model belong in `data-models/` (§5) and its behaviour/lifecycle in `flows/` (§6) — never in the glossary.
- Every repository has a `repos/<repo>/CONTEXT.md`; a repository gets a glossary file **only** if it owns a distinct Ubiquitous Language.
- Non-domain repositories (BFF, gateway, infrastructure) are documented on the repository axis plus `flows/`/`patterns/`/`integrations/`/`infrastructure/`; they do not create domain glossary files.
- Cross-repository behaviour is captured in `flows/` (mechanics in `patterns/`), not in the glossary.
- A bounded context may span repositories and a repository may host several contexts; cross-references keep the mapping navigable.

## References

- [Martin Fowler — Bounded Context](https://martinfowler.com/bliki/BoundedContext.html) (a context is a domain boundary, independent of deployment)
- [Sam Newman — Backends for Frontends](https://samnewman.io/patterns/architectural/bff/) (the BFF as a presentation/aggregation layer, not a new domain)
- `methodology/ADR-005-glossary-ubiquitous-language.md` (glossary per bounded context) · `methodology/ADR-009-context-md-agent-skills.md` (CONTEXT.md per repo)
- `methodology/ADR-002-arc42-structure.md` · `methodology/ADR-003-c4-model.md` (repository ≈ C4 container)
- `repos/README.md`, `glossary/README.md`
