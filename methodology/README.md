# Methodology Decisions

This folder holds **methodology ADRs** — decisions about _how this repository itself is built and maintained_: the documentation method.

They are deliberately separate from `decisions/`, which holds **product/system ADRs** describing this organization's system (its services, protocols, and architecture).

## Provenance

This corpus was adopted on 2026-09-24 from the methodology of a previous organization, lifted wholesale as that method intends (see _Portability_ below). Every ADR therefore lands here as `status: proposed`, with its substance intact and only organization-specific names replaced. Ratification is per ADR: the team reads it, and the pull request that flips it to `status: accepted` is the approval record, and `make constraints` then regenerates the always-loaded digest (ADR-027). Until an ADR is accepted, its constraints are the proposed method, not yet the binding one.

## Why a separate folder

- **Cohesion of scope.** Each ADR folder is most useful when every entry answers the same kind of question for the same audience. `decisions/` answers "how is the _system_ built?"; `methodology/` answers "how do we _document and run this knowledge repo_?"
- **Portability.** This folder is designed to be lifted wholesale to bootstrap a new Engineering Context Repository at another org. The product ADRs in `decisions/` are system-specific and must **not** travel.
- **Independent supersede chains.** Product decisions evolve with the product; methodology decisions evolve with industry practice. Keeping them apart keeps each history clean.
- **Independent ownership.** Methodology and the cross-cutting commons are owned by Platform (the custodian — `ADR-014`); product decisions are owned by the squads. Folder boundary = `CODEOWNERS` boundary.

## Conventions

Nygard format + MADR YAML frontmatter, **immutable once accepted** — supersede with a new ADR, never edit.

Methodology ADRs use the **lean core**: Context · Decision · Alternatives Considered · Consequences (incl. Constraints Introduced) · References. Start a new one from [`_template.md`](_template.md). The richer _operational_ sections in `decisions/_template.md` (Risk Assessment/ITsec, Rollback, Testing, Monitoring, Impact, Next Steps) are for **architecture** ADRs and are not used here. A few methodology ADRs add a focused _Future Considerations_ or _Rollout_ note where a decision depends on later ratification or adoption.

The `### Constraints Introduced` section is mandatory in every methodology ADR: it is what `_ci/gen_constraints.py` copies into the always-loaded digest (ADR-027), and generation fails without it.

## Index

ADRs are numbered in four contiguous family blocks: Foundations (001–006), AI
consumption (007–011), Governance (012–016), Lifecycle (017–020). The number
encodes the family for this initial corpus; future ADRs are appended in creation
order (the number is an append-only identifier — see ADR-004).

**Foundations — how we write and structure**

- [ADR-001: Docs-as-Code](ADR-001-docs-as-code.md)
- [ADR-002: arc42 as the documentation structure](ADR-002-arc42-structure.md)
- [ADR-003: C4 model as the altitude hierarchy](ADR-003-c4-model.md)
- [ADR-004: ADRs (Nygard + MADR), immutable](ADR-004-adrs-immutable.md)
- [ADR-005: Glossary / ubiquitous language](ADR-005-glossary-ubiquitous-language.md)
- [ADR-006: Writing conventions for human + AI consumption](ADR-006-writing-conventions.md)

**AI consumption — how an agent reads and uses the repo**

- [ADR-007: AI consumption & retrieval strategy (just-in-time, hybrid)](ADR-007-ai-consumption-retrieval-strategy.md)
- [ADR-008: AGENTS.md as the AI agent entry point](ADR-008-agents-md.md)
- [ADR-009: CONTEXT.md per repo, evolving to the Agent Skills standard](ADR-009-context-md-agent-skills.md)
- [ADR-010: Prompts versioned in Git + commit-SHA audit](ADR-010-prompts-versioned-git.md)
- [ADR-011: AI PR review against the context repo (agentic, advisory)](ADR-011-ai-mr-review-against-context.md)

**Governance — who owns it and why to trust it**

- [ADR-012: Organizing decision records — Architecture (ADR) and Business (BDR)](ADR-012-decision-records-architecture-and-business.md)
- [ADR-013: Content origin — authored intent vs referenced specs](ADR-013-content-origin.md)
- [ADR-014: Ownership — change-driven + domain accountability + Platform custodian](ADR-014-ownership.md)
- [ADR-015: Authorship — human-owned, AI-assisted](ADR-015-authorship-human-owned-ai-assisted.md)
- [ADR-016: Freshness — review gate and staleness signals](ADR-016-freshness-review-gate.md)

**Lifecycle — how it lives and stays fresh**

- [ADR-017: Feature lifecycle anchored on the context repo (with update enforcement)](ADR-017-feature-lifecycle.md)
- [ADR-018: Versioning — `main` is the source of truth for the agreed design](ADR-018-versioning-main-source-of-truth.md)
- [ADR-019: Discoverability — the context repo as the company's second brain](ADR-019-discoverability.md)
- [ADR-020: Documenting per-tenant customizations](ADR-020-tenant-customizations.md)

**Appended after the initial corpus** (creation order — the number is an append-only identifier, ADR-004)

- [ADR-021: Bounded contexts vs repositories — the two axes of the context repo](ADR-021-bounded-contexts-vs-repositories.md)
- [ADR-022: Documentation placement and granularity (arc42 section per concern; repo-specific patterns on the repo axis)](ADR-022-documentation-placement-and-granularity.md)
- [ADR-023: System architecture overview home (arc42 §3/§5 — system context + container landscape)](ADR-023-system-architecture-overview.md)
- [ADR-024: Cross-repository references via a required `$AVILA_REPOS_ROOT` env and a `repos.md`-registered repository-name convention](ADR-024-env-anchored-repo-references.md)
- [ADR-025: Operating framework — five verbs, four skills, one router](ADR-025-operating-framework.md)
- [ADR-026: Per-repository architecture view (arc42 §5 Component level)](ADR-026-per-repo-architecture-view.md)
- [ADR-027: The methodology's binding constraints are generated into an always-loaded digest](ADR-027-always-loaded-constraints-digest.md)
- [ADR-028: A README may show its architecture as a draw.io SVG with the diagram embedded](ADR-028-readme-architecture-image-drawio-svg.md)
