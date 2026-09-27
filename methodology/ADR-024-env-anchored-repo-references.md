---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    references,
    cross-repo,
    env,
    repository-registry,
    portability,
    discoverability,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-008-agents-md.md,
    methodology/ADR-013-content-origin.md,
    methodology/ADR-019-discoverability.md,
    repos.md,
  ]
---

# ADR-024: Cross-repository references via a required `$AVILA_REPOS_ROOT` env and a `repos.md`-registered repository-name convention

**Status:** Proposed
**Date:** 2026-09-24

## Context

This repository points at code in other repositories constantly (CONTEXT.md files, integrations, flows,
the architecture views). Written naively, those references are **relative paths that assume a
particular local layout** — e.g. a path beginning with a repository name such as `<repo>/…` resolves only
if the reader has opened the context repo with the code repos as siblings ([`methodology/ADR-019-discoverability.md`](ADR-019-discoverability.md),
`AGENTS.md`). That is fragile: it breaks when the context repo is opened standalone or the repos are laid
out differently, and a relative path is **not deterministically resolvable** by a human or an AI agent.

We need cross-repo references that are **unambiguous and portable** regardless of where the repos are
checked out, while keeping the context repo's own internal `.md` cross-links relative (those are the
repo's own structure and are validated by `_ci/check_links.py`).

## Decision

**1. A required environment variable anchors all repo references.** `AVILA_REPOS_ROOT` is the local
workspace root that contains the source repositories in a **flat layout — one directory per repository,
named exactly as the repository is named on GitHub** (`avila-labs-dev/<repo>` is checked out at
`${AVILA_REPOS_ROOT}/<repo>`). Consumers (humans and agents) must define it (there is **no default**):
committed non-private vars live in `dotenvs/*.env` and the required `AVILA_REPOS_ROOT` goes in
`dotenvs/local/local.env` (copy `dotenvs/local/example.env`), loaded by `.envrc` (direnv);
`make require-env` is the consumption-time gate.

**2. Every reference to a file inside a source repo is env-anchored.** It is written
`${AVILA_REPOS_ROOT}/<repo>/<path-in-repo>`, where `<repo>` is the repository's name as registered in
`repos.md` (for example the web frontend's CDK stack is
`${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`).
**Relative code paths are forbidden** — never a bare repository-prefixed path, never a bare in-repo path
that assumes a working directory.

**3. `repos.md` is the registry** of repositories. Every repository has a level-3 heading of the exact
form ``### `<repo>` `` — one inline-code span holding the repository name — and a repository is registered
there **before** any document references it. Each `repos/<repo>/CONTEXT.md` declares its repo root once
(`${AVILA_REPOS_ROOT}/<repo>`) so its body is read against an explicit, env-anchored base rather than an
assumed layout.

**4. Not path references.** Shell commands (`npm …`, `make …`) and HTTP endpoints (`GET /api/v1/…`) are
not file-location references and are written as-is. Context-repo-internal `.md` links stay repo-relative
([`methodology/ADR-006-writing-conventions.md`](ADR-006-writing-conventions.md)).

**5. Enforcement.** `_ci/validate_repo_refs.py` derives the set of recognised repository names from the
headings in `repos.md` and fails the build on any relative repository-prefixed code path (a registered
`<repo>` + a deeper segment not prefixed by the env); when `AVILA_REPOS_ROOT` is set it also **resolves**
every `${AVILA_REPOS_ROOT}/…` reference on disk. It is wired into `make check`.

## Alternatives Considered

### Alternative A: Keep relative paths assuming a sibling layout (the naive option)

- **Pros:** nothing to do; short paths.
- **Cons:** fragile and non-portable; not resolvable when the context repo is opened standalone or repos
  are laid out differently; agents cannot reliably resolve them.
- **Rejected because:** it is exactly the brittleness this ADR removes.

### Alternative B: One environment variable per repository (`$AVILA_CHOCALA_WEB_ROOT`, `$AVILA_WEB_SUBSCRIPTIONS_ROOT`, …)

- **Pros:** supports repositories living under different parents.
- **Cons:** one variable per repository to configure and to keep in step with `repos.md`; all repositories
  share one workspace root, so it is over-configuration.
- **Rejected because:** a single base env plus the registered repository name covers the real layout.

### Alternative C: A name→path resolver / manifest, referencing repos by canonical name only

- **Pros:** docs cite stable names, fully decoupled from layout.
- **Cons:** an extra indirection and resolver tool; the reference is no longer a path.
- **Partially adopted:** `repos.md` already **is** the registry of repository names; we keep paths
  (anchored on the env) rather than requiring a resolver to read any reference.

### Alternative D: Vendor the repos as Git submodules

- **Pros:** real, resolvable, link-checkable paths.
- **Cons:** pulls code into the context repo — contradicts [`methodology/ADR-013-content-origin.md`](ADR-013-content-origin.md)
  (reference, never copy); heavy; version churn.
- **Rejected because:** the context repo references, it does not vendor.

### Alternative E: Symlinks at the mirrored paths

- **Pros:** paths resolve locally.
- **Cons:** per-machine, fragile, not portable, awkward in Git.
- **Rejected because:** not a durable, shareable convention.

## Consequences

### Positive

- References resolve **identically for everyone** once `AVILA_REPOS_ROOT` is set, regardless of checkout
  layout; agents can resolve `${AVILA_REPOS_ROOT}/<repo>/…` mechanically.
- A single, registry-backed convention; CI enforces it, and the validator's list of repositories **is**
  the registry, so there is no second list to keep in step.

### Negative

- One more required env var, with no default (mitigated by `dotenvs/local/example.env` / `.envrc` / `make require-env`).
- Markdown shows the literal `${AVILA_REPOS_ROOT}/…` (the reader/agent expands it); the standard link
  checker does not validate cross-repo refs — `validate_repo_refs.py` does (when the env is set).
- A bare path into a repository that is **not yet registered** in `repos.md` is not detected; registering
  the repository first is what makes the check bite.

### Constraints Introduced

- No relative code paths in canonical docs; every repo-file reference is env-anchored on its registered repository name.
- `repos.md` remains the authoritative repository registry and is the validator's source of recognised repository names; a new repository is added there before any document references it.
- `AVILA_REPOS_ROOT` must be defined to resolve references; `make check` enforces the no-relative rule.

## References

- `AGENTS.md` and [`methodology/ADR-019-discoverability.md`](ADR-019-discoverability.md) (how the repo is consumed) · [`methodology/ADR-008-agents-md.md`](ADR-008-agents-md.md)
- [`methodology/ADR-013-content-origin.md`](ADR-013-content-origin.md) (reference, never copy) · `repos.md` (the registry)
