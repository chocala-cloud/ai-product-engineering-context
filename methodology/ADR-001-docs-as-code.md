---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    docs-as-code,
    documentation,
    git,
    version-control,
    methodology,
    knowledge-base,
    drift,
  ]
related_docs: [methodology/README.md, AGENTS.md]
---

# ADR-001: Manage Documentation as Code (Docs-as-Code)

**Status:** Proposed
**Date:** 2026-09-24

## Context

This repository is a single source of truth for architectural and business context, consumed by two audiences at once: human engineers and AI coding assistants (Claude Code, Cursor) opened directly in the repository. For that to work, the documentation must be (a) trustworthy and (b) reachable with the same tools engineers and agents already use for code.

The dominant failure mode of documentation is **drift**: documentation that lives in wikis, Confluence, or Notion sits _outside_ the development workflow, so it silently falls out of sync with the system it describes. For a context repository this is worse than for ordinary docs — both humans and AI agents trust it, often blindly. A document that lies is worse than no document, because it actively produces wrong work.

Docs-as-code is the practice — described and championed by the Write the Docs community and echoed by the arc42 community — of managing documentation with the same tools and rigor as source code: plain-text files in Git, changes through reviewed Pull Requests, and a fully auditable history.

## Decision

Manage all canonical documentation as code:

- **Format.** All source-of-truth documentation lives as Markdown files in this Git repository. Plain text diffs cleanly and is readable by both humans and AI file tools.
- **Change process.** Every change goes through a Pull Request with review — the same gate as code. The diff is the unit of review.
- **History is the audit trail.** Every documentation change is attributable, reversible, and linked to a reason (commit message / PR). Decision history is preserved, not overwritten.
- **Consumed via standard tooling, mechanism-agnostic.** Contributors open AI assistants (today Claude Code, Cursor) directly in the repository; the assistant navigates files with native tools (read, grep, glob). A key benefit of docs-as-code is that no extra infrastructure is required for an AI to _start_ using these docs — agentic file navigation is the current default. This does not preclude adding a retrieval layer (RAG) later for the parts that genuinely benefit; RAG has transformed into a component used selectively inside agentic systems, not disappeared. The specific consumption and retrieval strategy is intentionally left to a separate decision and is not fixed here (see `methodology/README.md` and the in-repo 2026 re-validation).
- **Freshness by process.** A review cadence flags documents older than an agreed threshold (e.g., 90 days) for re-validation, so staleness is surfaced rather than discovered after it causes harm.

## Alternatives Considered

### Alternative A: Enterprise wiki (Confluence / Notion)

- **Description:** Keep canonical architecture and product context in a hosted wiki, where organizations typically already hold most of their documentation.
- **Pros:** Often already adopted and paid for, so low migration cost; rich WYSIWYG editing accessible to non-technical contributors (PMs, ops, support); built-in search, granular permissions, comments, and page hierarchy; mature org-wide discoverability.
- **Cons:** Lives outside the code lifecycle, so it drifts — nothing ties a page update to the code change that invalidated it; changes are not diff-reviewed alongside code; AI coding assistants (Claude Code, Cursor) cannot read or grep it from within a repository without a separate connector/MCP integration, so the "open the AI in the repo and it just sees the context" workflow does not hold; page history is weaker than Git's commit-linked, reviewable history.
- **Rejected because:** For a source of truth meant to be consumed in-repo by coding agents and kept honest against the code, the wiki's strengths (editing UX, org reach) do not outweigh drift and the lack of native in-repo agent access. This is the most realistic competing option, not a strawman — most orgs already run Confluence; an existing wiki is not wasted (see Constraints: it can link to the Git source as a discovery surface, never duplicate it).

### Alternative B: Per-repo READMEs and inline docs only (no central context repo)

- **Description:** Document everything next to the code it describes; rely on per-repository READMEs and code comments, with no dedicated context repository.
- **Pros:** Maximum proximity to code; updated in the same PR as the code; no new repository to own; familiar to every engineer.
- **Cons:** No cross-cutting, system-level view; cross-repo flows, business rules, and architecture decisions have no home; knowledge fragments across N repositories and gets re-explained per repo — the exact duplication and re-contextualization cost this effort exists to remove; an AI working in one repo cannot see the system it is part of.
- **Rejected because:** It cannot provide a single coherent system map. (This decision _complements_ READMEs and inline docs — it does not replace them.)

### Alternative C: Developer portal / software catalog (Backstage TechDocs)

- **Description:** Adopt an internal developer portal (e.g., Backstage) with a software catalog and TechDocs as the primary home for architecture documentation.
- **Pros:** Strong human discovery (catalog, ownership metadata, search, dependency graphs); production-proven at scale; integrates docs with service metadata.
- **Cons:** TechDocs is itself docs-as-code underneath (Markdown in Git), so the portal is a _presentation layer on top of this decision_, not a replacement for it; running Backstage is a heavyweight platform commitment (hosting, plugins, upgrades) that is disproportionate when the immediate goal is authored context for AI assistants and onboarding; the rendered HTML is a worse input for coding agents than the raw Markdown they can grep in-repo.
- **Rejected because (for now):** It is a layer that can be added later over the same Markdown source without changing this decision; adopting it now adds platform cost without changing where the truth lives.

### Alternative D: Connect-don't-migrate — expose existing systems to AI via MCP

- **Description:** Instead of authoring a new Git repository, leave documentation where it is (wikis, issue trackers, code hosts) and connect AI assistants to those systems through Model Context Protocol servers / connectors, retrieving context from existing sources on demand.
- **Pros:** No migration and no new repository to maintain; the AI can reach the organization's full existing knowledge; leverages tools the company already runs; avoids creating yet another place that can go stale.
- **Cons:** It surfaces the existing content's problems rather than fixing them — if the wiki pages are stale, contradictory, or unstructured, the AI faithfully consumes that; there is no curation and no single coherent system map, only federated access to scattered sources; "self-contained, decision-first" writing quality cannot be enforced across third-party systems; connector auth is fragile in headless/CI agents.
- **Rejected because:** The core problem is not _access_ to documentation — it is the absence of a curated, structured, trustworthy source. Connecting AI to un-curated sources scales the inconsistency. (MCP connectors remain valuable as a _complement_, for reaching live data such as tickets and dashboards.)

### Alternative E: Auto-generate documentation from code and specs

- **Description:** Generate context automatically from machine-readable sources — OpenAPI specs, database schemas, gRPC/proto contracts, KDoc/JSDoc — rather than authoring prose.
- **Pros:** Always in sync with the code by construction; low ongoing authoring effort; no drift for the parts it covers.
- **Cons:** Generation captures the _what_ (endpoints, fields, types) but not the _why_ (rationale, business rules, trade-offs, decision history) — exactly the high-value context AI assistants and new engineers lack; generated reference is verbose and low-signal as agent context; it cannot express cross-cutting flows or domain intent.
- **Rejected because:** The valuable context is the human reasoning that cannot be generated. (Generation is complementary for reference material — see content origin, `methodology/ADR-013-content-origin.md` — but it is not the source of truth for architecture and product intent.)

## Consequences

### Positive

- Documentation is versioned, reviewable, and reversible — the same guarantees as code.
- It is co-located with the engineering workflow, so updates can ship in the same PR as the change that motivated them.
- It is directly readable by AI assistants via native file tools, with no extra infrastructure.
- Drift becomes visible in diffs and PR review instead of accumulating invisibly.
- Decision history is preserved.

### Negative

- Requires contributor discipline: a PR and review cadence, and someone owning freshness.
- Markdown constrains rich or interactive diagrams (mitigated by prose-first writing plus text-based Mermaid — see the planned writing-conventions ADR).
- Non-technical contributors need basic Git literacy (mitigated by web-based editors and PR templates).

### Constraints Introduced

- Canonical content must be Markdown in this repository via PR. No source-of-truth content may live in external wikis.
- Where an enterprise wiki (e.g., Confluence) already exists, it may link to this repository as a discovery surface but must not duplicate its content — duplication reintroduces drift.
- Any rendered documentation portal (Backstage, MkDocs, Docusaurus) must treat this repository as the source — never the reverse.
- Machine-generated reference (OpenAPI, schema, KDoc) may complement these docs but is not a substitute for authored rationale.
- All other methodology ADRs assume a Git-native, PR-reviewed workflow.

## References

- [Write the Docs — Docs as Code](https://www.writethedocs.org/guide/docs-as-code/)
- [arc42 — After the 12 chapters: keep your docs alive (2026)](https://blog.hompus.nl/2026/02/25/arc42-after-the-12-chapters/)
- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- `methodology/README.md`, `AGENTS.md`
