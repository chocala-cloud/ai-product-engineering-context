---
type: reference
scope: repo:<service-name>
section_path: arc42/§1-§5
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# CONTEXT.md — <service-name>

Implementation-level guidance for working in this repository. Human-owned (AI may
draft; a named human curates — ADR-015). Keep it short (~150 lines) and
**non-inferable**: do not repeat what is obvious from the codebase (ADR-009).

> `status` starts at `needs-review` deliberately. Raise it to `current` only once a
> named human has verified every claim here against the live code and can defend each
> one (ADR-015, ADR-016) — that has to be a deliberate act, not the default you
> inherited from this template.

## Commands

The exact build, test, run, and lint commands — especially the ones that are _not_
obvious from the repo.

## Conventions

Conventions specific to this repo that override language/framework defaults.

## Forbidden

Hard "never do X here" constraints (e.g., "never call service Y over REST — use gRPC";
"never persist a token in the browser").

## Non-standard Tooling

Anything unusual in the toolchain a newcomer (human or agent) would not expect.
