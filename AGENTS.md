# AGENTS.md — AI Agent Entry Point

This is the canonical entry point for any AI assistant working in this repository (Claude Code, Cursor, the CI review agent, and future tools). It is the tool-agnostic "README for agents" ([`methodology/ADR-008-agents-md.md`](methodology/ADR-008-agents-md.md)). Any tool-specific file (e.g. `CLAUDE.md`) must be a thin pointer to this file, never a forked copy.

## What this repository is

The company's single source of truth for **engineering and product context** — the agreed design and how the system works today, plus the decisions (the _why_) behind it. You read it to design, review, or explain changes so they stay consistent with what has already been decided.

## How to consume it

Read **just-in-time**: navigate the tree and load only the documents a task needs, using native tools (read, grep, glob). Do **not** assume a vector index — there is none by default; the repository is read live ([`methodology/ADR-007-ai-consumption-retrieval-strategy.md`](methodology/ADR-007-ai-consumption-retrieval-strategy.md)). Start here, then follow the map below and the `related_docs` frontmatter to reach what you need.

## How to work in it (the four procedures)

Reading this repository is one thing; _doing_ something with it is another. Four canonical procedures cover the work, and [`skills/README.md`](skills/README.md) is the router that picks between them ([ADR-025](methodology/ADR-025-operating-framework.md)):

| Intent                                        | Procedure          |
| --------------------------------------------- | ------------------ |
| Understand how something works                | `ctx-understand`   |
| Check an idea against what is already decided | `ctx-understand`   |
| Plan a feature across repositories            | `ctx-plan-feature` |
| Write, edit or curate a document here         | `ctx-document`     |
| Update this repo after shipping a ticket      | `ctx-backfill`     |

They are published as Agent Skills (`SKILL.md`, [ADR-009](methodology/ADR-009-context-md-agent-skills.md)), so any assistant supporting that standard picks them up. All four are implemented. Note that `ctx-plan-feature` opens with a gate: where a feature needs a business or architectural decision it does not have, its output is that decision — drafted, and merged before planning resumes — not a plan.

## How to navigate (arc42 mapping)

| Path                  | What's inside                                                    | arc42 |
| --------------------- | ---------------------------------------------------------------- | ----- |
| `methodology/`        | How this repo is built & maintained                              | —     |
| `skills/`             | How this repo is operated — the four procedures                  | —     |
| `decisions/`          | Architecture Decision Records (ADRs)                             | §9    |
| `business-decisions/` | Business Decision Records (BDRs)                                 | §1/§2 |
| `architecture/`       | System landscape — C4 Context + Container ("what talks to what") | §3/§5 |
| `flows/`              | End-to-end runtime flows                                         | §6    |
| `data-models/`        | Core domain entities                                             | §5    |
| `patterns/`           | Cross-cutting patterns                                           | §8    |
| `infrastructure/`     | Deployment & environments                                        | §7    |
| `integrations/`       | External integrations                                            | §3    |
| `tenants/`            | Per-tenant customizations                                        | §8    |
| `repos/`              | Per-repository `CONTEXT.md`                                      | §1/§5 |
| `engineering-corpus/` | General engineering principles                                   | §8    |
| `repos.md`            | Map of services and repositories                                 | §1/§5 |
| `glossary/`           | Domain terms (ubiquitous language), split per bounded context    | §12   |
| `risks/`              | Risks and technical debt (one risk per file)                     | §11   |

## Referenced source repositories (read them live, locally)

This repository is the **map and the _why_**, not a copy of the code ([ADR-013](methodology/ADR-013-content-origin.md)). It references files in the source repos by an **env-anchored path** — `${AVILA_REPOS_ROOT}/<repo>/…` ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)) — e.g. `${AVILA_REPOS_ROOT}/web-subscriptions`, or a file inside it such as `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`. **Relative code paths are never used.** To resolve them, define **`AVILA_REPOS_ROOT`** — the local folder holding the organization's repositories side by side, one directory per repository named exactly as on GitHub (the layout is **flat**: GitHub has no nested groups); see `dotenvs/local/example.env`, `.envrc`, and `make require-env`. The repos are then read **live from the local filesystem** — **no clone, pull, online fetch or MCP is needed** at consumption time. Canonical remotes (setup only): `git@github.com:chocala-cloud/<repo>.git`. The repositories registered today are **`web-subscriptions`**, **`cdk-platform-infra`**, **`cdk-bff-subscriptions`** and **`cdk-modulith-core`**; the per-repository map — and the registry the validator reads repository names from — is [`repos.md`](repos.md); the landscape belongs in [`architecture/`](architecture/README.md).

## Document conventions ([ADR-006](methodology/ADR-006-writing-conventions.md))

Every document begins with YAML frontmatter:

```yaml
---
type: adr | bdr | flow | data-model | pattern | integration | infrastructure | tenant | corpus | reference
scope: system-wide | repo:<service-name> | tenant:<code> | business | methodology # tenant code always lowercase
section_path: arc42/§N-name
last_updated: YYYY-MM-DD
last_reviewed: YYYY-MM-DD # optional — reviewed-but-unchanged date; freshness signal (ADR-016)
status: current | needs-review | deprecated | superseded-by:ADR-NNN # ADRs: proposed | accepted | superseded-by:<id>
tags: [relevant, search, terms]
related_docs: [path/to/related.md]
---
```

Key rules:

- **Self-contained** — a document must make sense read in isolation; use explicit repo-relative cross-references, never "as mentioned above".
- **Front-loaded** — the first paragraph states what the document covers and why.
- **Prose-first** — every diagram is accompanied by prose conveying the same information. A diagram is a draw.io SVG with the diagram embedded, next to its document ([ADR-028](methodology/ADR-028-diagrams-drawio-svg.md)).
- **Atomic** — one subject per file. No word-count limit; split only for atomicity.
- **Reference, never copy** specs/config — link the authoritative live source ([ADR-013](methodology/ADR-013-content-origin.md)).
- **Cross-repo references are env-anchored _and_ deterministic** — cite files in other repos as `${AVILA_REPOS_ROOT}/<repo>/…` (never a bare relative or local-absolute path), and use a **concrete path that resolves on disk: no globs (`*`), no `{placeholders}`, no brace-expansion**. This applies inside inline code spans and Markdown link targets; fenced code blocks (command examples) are exempt ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)).
- **ADRs are immutable** once accepted — supersede, never edit ([ADR-004](methodology/ADR-004-adrs-immutable.md)).

## Authoring with AI ([ADR-015](methodology/ADR-015-authorship-human-owned-ai-assisted.md))

AI may draft, assist, or orchestrate authoring. Content counts as acceptable when a **named human owns and curates it**: they supplied the non-inferable substance, verified it against reality, and can defend every claim. Un-curated generation is rejected.

## How to add or change content

1. Use the `_template.md` in the target folder.
2. Fill all frontmatter fields; write prose first, diagrams second.
3. One decision per ADR / one flow per flow doc / one entity per data model.
4. Open a PR. The CI reviewer checks conformance against this repo ([ADR-011](methodology/ADR-011-ai-mr-review-against-context.md)); a code PR must link its context-repo PR or justify N/A ([ADR-017](methodology/ADR-017-feature-lifecycle.md)).
5. Follow the branch and commit conventions in [`CONTRIBUTING.md`](CONTRIBUTING.md), and run `make check` before opening the PR.

## The feature lifecycle (the loop you participate in)

Consult → **BDR** (business) → **ADRs** (architecture) → tasks respect the repo → implement → **update at Definition of Done** (the implemented flow lands in `flows/`). Decisions lead and are immutable; descriptions follow implementation. See [`methodology/ADR-017-feature-lifecycle.md`](methodology/ADR-017-feature-lifecycle.md).

## Per-repo guidance

`repos/<service>/CONTEXT.md` holds implementation-level guidance for each service (Commands, Conventions, Forbidden, Non-standard tooling), kept short and non-inferable, evolving toward the Agent Skills standard ([ADR-009](methodology/ADR-009-context-md-agent-skills.md)).
