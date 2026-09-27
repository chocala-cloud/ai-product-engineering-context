# Product & Engineering Context Repository

This repository is the company's **single source of truth for engineering and product context** — the _why_ behind the system. It is built to be consumed by two audiences at once:

1. **Human engineers** — onboarding, decision history, and cross-service understanding.
2. **AI assistants** — Claude Code / Cursor opened directly on the repository, and the CI review agent (vendor not yet selected), which read it with native tools (read, grep, glob).

How the repository is built and maintained is itself documented, as **methodology ADRs** in [`methodology/`](methodology/README.md). Read those for the _why_ behind every convention below; this README is the practical map.

## What this repository is (and is not)

- **It is:** authored _intent_ — decisions (ADRs/BDRs), end-to-end flows, data models, cross-cutting patterns, per-tenant customizations, per-repo context, and the glossary. The **agreed design** and **how the system works today**.
- **It is not:** a copy of code, API specs, or live configuration. Those have an authoritative source and are **referenced, never duplicated** ([`methodology/ADR-013-content-origin.md`](methodology/ADR-013-content-origin.md)).

## Structure (arc42 mapping)

| Path                                                  | What's inside                                                    | arc42 |
| ----------------------------------------------------- | ---------------------------------------------------------------- | ----- |
| [`methodology/`](methodology/README.md)               | How this repo is built & maintained (the portable method)        | —     |
| [`skills/`](skills/README.md)                         | How this repo is operated — the four procedures                  | —     |
| [`decisions/`](decisions/README.md)                   | Architecture Decision Records (ADRs)                             | §9    |
| [`business-decisions/`](business-decisions/README.md) | Business Decision Records (BDRs)                                 | §1/§2 |
| [`architecture/`](architecture/README.md)             | System landscape — C4 Context + Container ("what talks to what") | §3/§5 |
| [`flows/`](flows/README.md)                           | End-to-end runtime flows across services                         | §6    |
| [`data-models/`](data-models/README.md)               | Core domain entities and relationships                           | §5    |
| [`patterns/`](patterns/README.md)                     | Cross-cutting patterns (protocols, security, auth)               | §8    |
| [`infrastructure/`](infrastructure/README.md)         | Deployment, environments, runtime services                       | §7    |
| [`integrations/`](integrations/README.md)             | External system integrations                                     | §3    |
| [`tenants/`](tenants/README.md)                       | Per-tenant customizations                                        | §8    |
| [`repos/`](repos/README.md)                           | Per-repository `CONTEXT.md` (implementation-level guidance)      | §1/§5 |
| [`engineering-corpus/`](engineering-corpus/README.md) | General engineering principles (system-agnostic)                 | §8    |
| [`prompts/`](prompts/README.md)                       | Versioned agent system prompts (if you run agents)               | —     |
| `repos.md`                                            | Map of all services and repositories                             | §1/§5 |
| [`glossary/`](glossary/README.md)                     | Domain terms (ubiquitous language), split per bounded context    | §12   |
| [`risks/`](risks/README.md)                           | Known risks and technical debt (one risk per file)               | §11   |
| `AGENTS.md`                                           | The AI agent entry point                                         | —     |
| [`CONTRIBUTING.md`](CONTRIBUTING.md)                  | Branch and commit conventions; the pre-PR gate                   | —     |

`docs/` is a **local-only, momentary** working space (analysis, implementation guides): it is **git-ignored and not part of the canonical repository** — nothing there is a source of truth, and it is never pushed.

## Local setup (direnv + dotenvs)

References to source-repo files are written `${AVILA_REPOS_ROOT}/<repo>/…` ([ADR-024](methodology/ADR-024-env-anchored-repo-references.md)) — a **flat** layout, one directory per repository named exactly as on GitHub, because GitHub has no nested groups. To make them resolve — and to load env vars automatically when you `cd` into the repo — set up **direnv** plus the **dotenvs** convention (committed non-private vars in `dotenvs/*.env`; private / per-environment overrides in `dotenvs/local/*.env`, git-ignored):

1. **Install direnv and hook it into your shell** (once per machine; dotenv loading is built into direnv — nothing else to install):
   - macOS: `brew install direnv` · Debian/Ubuntu: `sudo apt install direnv` (or see direnv.net).
   - Add the hook and restart the shell — zsh: `echo 'eval "$(direnv hook zsh)"' >> ~/.zshrc` · bash: `echo 'eval "$(direnv hook bash)"' >> ~/.bashrc`.
2. **Allow this repo's `.envrc`** (once, from the repo root): `direnv allow`.
3. **Set `AVILA_REPOS_ROOT` (required — no default):** `cp dotenvs/local/example.env dotenvs/local/local.env` and set `AVILA_REPOS_ROOT` to the folder that holds the organization's repositories side by side (the parent of `web-subscriptions/`, `cdk-platform-infra/`, …). `dotenvs/local/local.env` is the single private file `.envrc` loads (git-ignored; the example is committed); shared non-private defaults go in `dotenvs/default.env`.
4. **Done.** Entering the folder now auto-loads `.envrc`, which sources `dotenvs/default.env` then `dotenvs/local/local.env`. There is **no default** for `AVILA_REPOS_ROOT` — if it is unset, `.envrc` errors and the `${AVILA_REPOS_ROOT}/…` references cannot be resolved.

Verify it loaded with `make require-env` (prints `AVILA_REPOS_ROOT=…`). Without direnv, `export AVILA_REPOS_ROOT=/path/to/repos-folder` before using the repo.

## Conventions (the short version — full rationale in `methodology/`)

- **Self-contained, front-loaded, prose-first, atomic, YAML frontmatter** on every document. No word-count limit — split only for atomicity. ([ADR-006](methodology/ADR-006-writing-conventions.md))
- **ADRs are immutable** once accepted — supersede with a new ADR, never edit. ([ADR-004](methodology/ADR-004-adrs-immutable.md))
- **Decisions are split by kind:** Architecture → **ADR** in `decisions/`; Business → **BDR** in `business-decisions/`. ([ADR-012](methodology/ADR-012-decision-records-architecture-and-business.md))
- **AI reads the repo live** (agentic, just-in-time) — no RAG required, no `llms.txt`. ([ADR-007](methodology/ADR-007-ai-consumption-retrieval-strategy.md), [ADR-008](methodology/ADR-008-agents-md.md))
- **Reference, never copy** specs/config — link the authoritative live source. ([ADR-013](methodology/ADR-013-content-origin.md))

## How to start a new feature

The mandatory lifecycle ([ADR-017](methodology/ADR-017-feature-lifecycle.md)):

1. **Consult** the repo first (is it already decided? what constrains it?) — the "second brain" ([ADR-019](methodology/ADR-019-discoverability.md)).
2. **Business decided → BDR** (`business-decisions/`), merged to `main`. _No epic without its BDR._
3. **Architecture decided → ADRs** (`decisions/`), merged before implementation. _Decisions precede tasks._
4. **Tasks respect the repo** — accepted ADRs, patterns, the target repo's `CONTEXT.md`.
5. **Implement** — the CI gates fire: conformance review ([ADR-011](methodology/ADR-011-ai-mr-review-against-context.md)) + link-or-N/A merge-gate ([ADR-017](methodology/ADR-017-feature-lifecycle.md)).
6. **Update at Definition of Done** — the implemented **flow** lands in `flows/`, data model in `data-models/`, etc. The epic is not done until the repo reflects reality.

> Decisions (ADRs/BDRs) are immutable and _lead_; descriptions (flows, data models) are _current-state_ and follow implementation ([ADR-018](methodology/ADR-018-versioning-main-source-of-truth.md)).

## How to consume it with AI

- **Interactive:** open Claude Code / Cursor with `/add-dir` over your local clone ([ADR-019](methodology/ADR-019-discoverability.md)).
- **CI reviewer:** the CI review agent (vendor not yet selected) validates each PR against this repo, agentically ([ADR-011](methodology/ADR-011-ai-mr-review-against-context.md)).
- **Entry point for any agent:** [`AGENTS.md`](AGENTS.md).

## Ownership

Platform is the **custodian** of the method, templates, structure, and the cross-cutting commons; each squad owns its domain content. Updating the repo is part of every feature's Definition of Done. ([ADR-014](methodology/ADR-014-ownership.md))

## Bootstrapping this repository

This repository was **adopted as a skeleton on 2026-09-24**: the method (`methodology/`), the four procedures (`skills/`), the validators (`_ci/`, `.github/workflows/validate.yml`) and every folder's `_template.md` are in place; the content is not. What remains, in order:

1. Read [`methodology/README.md`](methodology/README.md) — the _why_ behind everything.
2. **Register every repository** in `repos.md` (the two existing ones are registered with their entries still to be documented) — the validator learns repository names from it.
3. **Draw the landscape** in `architecture/` — `system-context.md` and `system-landscape.md` from `architecture/_template.md`.
4. **Seed** `decisions/`, `business-decisions/`, `flows/`, `data-models/`, `patterns/`, `glossary/` (one file per bounded context) and `risks/` (one file per risk) using each folder's `_template.md`.
5. **Write a `CONTEXT.md` per repository** under `repos/` from `repos/_CONTEXT_template.md`.
6. **Ratify the method**: the methodology ADRs were adopted at `status: proposed`; flip each to `accepted` once the team ratifies it, then run `make constraints` to regenerate the always-loaded digest.
7. Fill the placeholders that need a real name: the GitHub teams in `CODEOWNERS`, and the CI review agent ([ADR-011](methodology/ADR-011-ai-mr-review-against-context.md)) once a vendor is chosen.
