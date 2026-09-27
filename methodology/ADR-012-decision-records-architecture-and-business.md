---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    adr,
    bdr,
    decision-records,
    business-decisions,
    scope,
    organization,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-004-adrs-immutable.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-007-ai-consumption-retrieval-strategy.md,
  ]
---

# ADR-012: Organizing Decision Records — Architecture (ADR) and Business (BDR)

**Status:** Proposed
**Date:** 2026-09-24

## Context

This repository captures both _technical_ and _product/business_ context. It will therefore accumulate two kinds of decisions: architectural ("we use gRPC between services") and business ("we sell per-seat, one market first"). A decision is needed on how these coexist without violating the **cohesion-of-scope** principle this methodology already established when it separated `methodology/` from `decisions/` (see `methodology/README.md` and `methodology/ADR-004-adrs-immutable.md`): an ADR folder is most useful when every entry answers the same kind of question, for the same audience, with the same owner and the same change cadence.

Two facts constrain the choice:

1. **"ADR" already means "Architecture Decision Record" in this organization.** The term is established and in use. Although MADR v3 generalized the acronym to "Any Decision Record" (v4 has since reverted it to "Architectural"), reinterpreting it here would create exactly the term ambiguity that `methodology/ADR-005-glossary-ubiquitous-language.md` forbids (one term, one meaning).

2. **Business is upstream of architecture (business-first).** Architecture exists to serve business goals and constraints. arc42 orders goals (§1) and constraints (§2) _before_ architecture decisions (§9), and an ADR's Context section captures business forces as the _motivation_ for the technical decision. So a business decision typically _drives_ one or more architecture decisions, not the reverse — even when a technical constraint informs a business choice, the business is what decides what to do about it.

**Scope of this decision (current):** everything placed in this repository is **visible to the whole company** (all employees with repository access). We deliberately do **not** implement a restricted/private tier now. Sensitive business decisions (per-customer pricing, partner agreements, tenant-specific config) are simply **not placed here** for now; the mechanism for a future restricted tier is documented under Future Considerations rather than built.

## Decision

Maintain two kinds of decision records, using the **same MADR template** but kept in **separate folders** within this company-wide repository:

- **ADR — Architecture Decision Record** in `decisions/` — technical/architectural decisions. (Existing; unchanged.)
- **BDR — Business Decision Record** in `business-decisions/` — product/business decisions, using the same structure (Context, Decision, Alternatives, Consequences, frontmatter).

Rules:

- **Reuse the template, not the acronym.** The MADR structure is shared; the acronym `ADR` stays reserved for _Architecture_. Business decisions are `BDR`. We do not reinterpret `ADR` as "Any Decision Record."
- **Cross-link direction is ADR → BDR.** Because business is upstream, an architecture decision references the business decision(s) that motivate it ("this exists because of `business-decisions/BDR-007`"); a BDR may point forward to the ADRs that realize it. The chain is navigable in both directions.
- **Distinguish by `scope` frontmatter** (`scope: business` vs technical/system scopes) for machine filtering, on top of the folder separation.
- **Dual decisions are split by layer.** A decision that is both business and architectural becomes a BDR (the business framing) plus one or more ADRs (the technical realization) that reference it — not a single hybrid record.
- **Only company-wide-visible content goes here.** No sensitive/restricted content is placed in this repository (see Future Considerations).

## Alternatives Considered

### Alternative A: A single unified decision log (one folder/series for everything)

- **Description:** Keep all decisions — architectural and business — in one folder and numbering.
- **Pros:** Simplest; one chronological timeline of "how we decided things"; MADR's "Any Decision Record" generalization technically permits it.
- **Cons:** Violates the cohesion-of-scope rationale this methodology already adopted (`methodology/README.md`, `methodology/ADR-004`): it mixes audiences (engineers/agents vs product/stakeholders), owners, and change cadences; it forces reinterpreting the established `ADR` acronym (a `methodology/ADR-005` clash); and it creates retrieval noise (`methodology/ADR-007`) — an agent designing a technical change should not wade through pricing decisions.
- **Rejected because:** It is inconsistent with our own cohesion principle and with the established meaning of `ADR`.

### Alternative B: Reinterpret ADR as "Any Decision Record" and tag by type

- **Description:** Keep one `decisions/` folder, broaden `ADR` to "Any Decision Record" (MADR v3), and use a `type`/`scope` tag to mark business vs technical.
- **Pros:** One acronym and one folder; type is still queryable via frontmatter.
- **Cons:** `ADR` already means Architecture here, so the reinterpretation creates ambiguity (`methodology/ADR-005`); a frontmatter tag is a weaker boundary than a folder for cohesion, ownership (CODEOWNERS), and navigation.
- **Rejected because:** It sacrifices an unambiguous, established term for marginal simplicity.

### Alternative C: Separate repositories (an architecture repo and a business repo)

- **Description:** Put architecture decisions in this repo and business decisions in a different repository.
- **Pros:** Hard isolation; independent access control.
- **Cons:** Breaks the ADR↔BDR cross-link chain across repository boundaries; doubles maintenance; an engineer or agent loses the unified context that this repository exists to provide — all of it is company-wide visible anyway, so the isolation buys nothing now.
- **Rejected because (for now):** Overkill when both kinds are company-wide visible. A separate (restricted) repository is justified only for the future sensitive tier — see Future Considerations.

### Alternative D: Capture business decisions only as Context inside ADRs (no BDRs)

- **Description:** Do not create business records; rely on each ADR's Context section to record the business rationale.
- **Pros:** No new artifact; the ADR Context already invites business forces.
- **Cons:** Business decisions then have no first-class, owned, supersedable home; the same business rationale gets duplicated across every ADR that depends on it and drifts; product/PM owners cannot curate it; the business "why" is not independently navigable (you can only reach it _through_ a technical decision, which inverts the business-first reality).
- **Rejected because:** Business decisions are upstream and deserve first-class records, not fragments embedded downstream.

### Alternative E: Business decisions only in an enterprise wiki (Confluence or similar)

- **Description:** Keep technical ADRs here and business decisions in an enterprise wiki.
- **Pros:** Business stakeholders often already work in a wiki; it has real per-space access control.
- **Cons:** Splits the decision chain across two systems; reintroduces drift and loss of in-repo grep-ability for the business "why"; an AI assistant working in the repo cannot navigate to it natively.
- **Rejected because (as the default):** It breaks the co-located, navigable chain. (A wiki remains a valid home for the _future restricted_ tier — see Future Considerations.)

## Consequences

### Positive

- Architecture and business decisions coexist coherently without violating cohesion of scope.
- Ubiquitous language is preserved: `ADR` = Architecture, `BDR` = Business, each unambiguous (`methodology/ADR-005`).
- The business-first chain is navigable both ways (engineers/agents go up from _how_ to _why_; product goes down from _why_ to _how_).
- The shared MADR template means no extra format to learn.
- Everything is company-wide visible, so no access-control machinery is needed now — maximum simplicity.

### Negative

- Two folders to maintain and a cross-link discipline to uphold (mitigate with a CI link check so references do not rot).
- A genuinely sensitive business decision currently has no home in this repository and must be handled out-of-band until the restricted tier (below) is built.

### Constraints Introduced

- The `ADR` acronym is reserved for Architecture Decision Records and is never reinterpreted as "Any Decision Record."
- `BDR`s use the same MADR template as ADRs.
- Cross-link direction is `ADR → BDR` (business upstream).
- Only company-wide-visible content goes in this repository — no sensitive/restricted content is placed here, inline or otherwise.
- Decisions that are both business and architectural are split by layer (a BDR plus the ADRs that realize it).

## Future Considerations (restricted business decisions)

When sensitive business decisions need a home (per-customer pricing, partner agreements, tenant-specific config), the proposed mechanism — to be ratified in its own future ADR, not built now — is:

- **A separate, access-controlled GitHub repository** holds the sensitive detail. GitHub does not support per-directory read access within a single repository; read access is granted per repository, so a separate private repository in the organization is the real boundary. Source: [GitHub Docs — Repository roles for an organization](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization).
- **A non-sensitive stub stays in this repository** (`business-decisions/BDR-NNN.md`) — public ID, one-line non-sensitive summary, and a pointer to the restricted location — so the `ADR → BDR` chain stays navigable for everyone, and an unauthorized reader knows a decision exists and where to request access, without leaking content.
- **Optionally, the restricted repository can be mounted as a git submodule** to appear as a folder for authorized users; the access boundary remains the separate repository, not the path. Source: [Pro Git — Submodules](https://git-scm.com/book/en/v2/Git-Tools-Submodules).
- **Hard rule for that future tier:** the stub in this repository must never contain the sensitive detail inline.

## References

- `methodology/ADR-004-adrs-immutable.md` (ADR format and immutability)
- `methodology/ADR-005-glossary-ubiquitous-language.md` (ubiquitous language — one term, one meaning)
- `methodology/ADR-007-ai-consumption-retrieval-strategy.md` (retrieval relevance / cohesion for agents)
- [MADR — Markdown Any Decision Records](https://adr.github.io/madr/) and [ADR = Any Decision Record? (Zimmermann)](https://ozimmer.ch/practices/2021/04/23/AnyDecisionRecords.html)
- [arc42 §9 — Architecture decisions](https://docs.arc42.org/section-9/) (goals/constraints precede decisions)
