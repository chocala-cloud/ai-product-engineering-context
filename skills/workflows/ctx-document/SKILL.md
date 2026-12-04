---
name: ctx-document
description: >
  Write, edit, or curate any document in this context repository so it conforms on the first pass —
  an ADR, BDR, flow, pattern, data-model, integration, infrastructure, tenant, glossary term, risk,
  corpus entry, or a repo CONTEXT.md. Use whenever asked to add, write, update, or document anything
  here, when materializing a gap or a draft handed over by another skill, or when curating an existing
  doc to `current`. Encodes frontmatter, reference-never-copy, deterministic env-anchored paths,
  arc42 placement, verification against live code, and the mandatory `make check` gate.
---

# ctx-document — write, edit, or curate a context document

The ordered procedure for producing a document here that conforms on the first pass. This file is the
**single procedural source** for the writing rules — the other three skills delegate to it and never
restate them. The router that picks between the four is [`skills/README.md`](../../README.md), decided in
[ADR-025](../../../methodology/ADR-025-operating-framework.md). The rationale behind every rule stays in
[`methodology/`](../../../methodology/README.md); this is how the rules get applied.

## When this fires

- Someone asks to add, write, update, or document anything canonical here.
- `ctx-understand` found a gap and you are filling it.
- `ctx-plan-feature`'s foundations check closed and you are drafting the BDR or ADR it demands.
- `ctx-backfill` classified a delta and you are materializing the draft.
- You are curating an existing document from `needs-review` to `current`.

Not for `docs/` — that space is scratch, non-canonical, and git-ignored. Nothing there is a source of
truth, so none of this applies.

## Red flags — these thoughts mean stop

| Thought                                         | Reality                                                                             |
| ----------------------------------------------- | ----------------------------------------------------------------------------------- |
| "This path is obviously fine"                   | Run `make repo-refs`. This is the single most-missed rule in the repository.        |
| "A glob or a `{tenant}` placeholder is clearer" | ADR-024 forbids both. Cite one concrete path that exists, then generalise in prose. |
| "I'll paste the spec so the reader has it"      | ADR-013: reference, never copy. Link the authoritative live source.                 |
| "The diagram explains it, prose is redundant"   | ADR-006 is prose-first. Every diagram is paired with prose saying the same.         |
| "This belongs in `patterns/`"                   | Only if every repository must follow it. Otherwise the repo axis.                   |
| "As mentioned above…"                           | Documents must be self-contained. Use an explicit repo-relative reference.          |
| "I'll set `current`, it looks right"            | Only after verifying every claim against live code. Looking right is not verifying. |
| "It's a small edit, `make check` is overkill"   | The gate is the gate. Run it.                                                       |
| "This ADR just needs a small fix"               | ADRs are immutable (ADR-004). Supersede it with a new one.                          |

## Step by step

### 1 — Orient before writing

Read [`AGENTS.md`](../../../AGENTS.md) (the map) and the target folder's `README.md` if it has one.
Confirm **placement** — [ADR-022](../../../methodology/ADR-022-documentation-placement-and-granularity.md)
gives each concern exactly one home:

| Concern                                   | Home                                                |
| ----------------------------------------- | --------------------------------------------------- |
| Ubiquitous language, one context per file | `glossary/` (§12) — vocabulary only, no behaviour   |
| A domain entity or aggregate              | `data-models/` (§5) — one entity per file           |
| Runtime behaviour, one flow per file      | `flows/` (§6) — intra-context or cross-repo journey |
| One external system                       | `integrations/` (§3)                                |
| A rule **every** repository must follow   | `patterns/` (§8) — system-wide only                 |
| A mechanism specific to one repository    | `repos/<service>/patterns/` — the repo axis         |
| An architecture or business decision      | `decisions/` (§9) or `business-decisions/` (§1/§2)  |

If a suitable document already exists, edit it rather than adding a near-duplicate.

### 2 — Start from the template

Every folder ships a `_template.md`:

```bash
cp <folder>/_template.md <folder>/<your-doc>.md
```

Fill **all** frontmatter fields — `type`, `scope`, `section_path`, `last_updated`, `status`, `tags`,
`related_docs` ([ADR-006](../../../methodology/ADR-006-writing-conventions.md)). Dates are absolute
`YYYY-MM-DD`, never relative; bump `last_updated` whenever you touch the document. `related_docs`
entries must resolve, so a link to a file you have not created yet will fail the gate.

ADRs are immutable once accepted: supersede, never edit
([ADR-004](../../../methodology/ADR-004-adrs-immutable.md)), marking the old one
`status: superseded-by:<id>`.

### 3 — Write the body

- **Front-loaded**: the first paragraph states what the document covers and why.
- **Prose-first**: pair every diagram with prose conveying the same information.
- **Diagrams are draw.io SVGs** ([ADR-028](../../../methodology/ADR-028-diagrams-drawio-svg.md)): one
  `<document>.drawio.svg` next to the document, with the diagram embedded uncompressed, plain-text
  labels and the light theme; link it with alt text. Never a Mermaid block, never a `.drawio` source in
  `docs/`.
- **Atomic**: one subject per file. No word-count limit — split only for atomicity.
- **Self-contained**: explicit repo-relative cross-references, never "as above".
- **Reference, never copy** ([ADR-013](../../../methodology/ADR-013-content-origin.md)): link the
  authoritative live source; never paste code, OpenAPI or config bodies. This repository is the map and
  the _why_, not a copy of the code.

### 4 — Get every cross-repo path right

The rule most often missed ([ADR-024](../../../methodology/ADR-024-env-anchored-repo-references.md)).
Any reference to a file inside **another** repository takes the env-anchored form:

```text
${AVILA_REPOS_ROOT}/<repo>/<path-in-repo>
```

`<repo>` is the repository's name exactly as on GitHub — the layout is flat, one directory per
repository, and the name must be registered in [`repos.md`](../../../repos.md) for the validator to
recognise it. For example `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`.

- **Where it applies:** inside inline code spans and Markdown link targets. Paths inside fenced
  ` ``` ` blocks (command examples) are exempt.
- **Deterministic and resolvable:** one concrete path that exists on disk. No globs, no
  `{placeholders}`, no brace-expansion. Reference a single real path and generalise in prose — "each
  repository's CDK stack (e.g. `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`)".
- Never a bare relative path, and never a local absolute one:

```text
infra/lib/stacks/web-stack.ts                                            ✗ bare relative — whose repo? whose layout?
web-subscriptions/infra/lib/stacks/web-stack.ts                          ✗ bare relative — assumes a working directory
/Users/you/avila-labs/web-subscriptions/infra/lib/stacks/web-stack.ts    ✗ local absolute
${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts      ✓
```

Repo-relative links **within this repository** are the opposite case: those are required, and
`make links` checks they resolve.

### 5 — Verify against reality, then set `status` honestly

`status` is a claim about trustworthiness, not a formality
([ADR-016](../../../methodology/ADR-016-freshness-review-gate.md)). The enum is
`current | needs-review | deprecated | superseded-by:<id>`.

- Open the live source under `${AVILA_REPOS_ROOT}` and check **every** factual claim: paths, names,
  versions, values, behaviour.
- **Gate:** set `status: current` only if you verified all of them and a named human can defend each
  one ([ADR-015](../../../methodology/ADR-015-authorship-human-owned-ai-assisted.md)).
- Otherwise set `status: needs-review` and say so in the body, as a blockquote right under the title:

  > `status` is `needs-review`: AI-drafted from the code on YYYY-MM-DD; awaiting a named human's
  > curation (ADR-015). Verify every claim below before relying on it.

- Anything AI drafted without a human curation pass is `needs-review`. There is no exception.

### 6 — Run the gate

```bash
make check    # frontmatter + links + repo-refs + format-check — all blocking in CI
```

Fix every failure locally. With `AVILA_REPOS_ROOT` unset, `make repo-refs` runs the convention check only
and skips on-disk resolution — that is what CI does, and it is enough to catch non-anchored and glob
paths. Set the variable locally so resolution runs too.

The `PostToolUse` hook surfaces these same failures on each edit, so a violation should reach you before
you get here.

## Done means

1. `make check` is green — you ran it, you did not assume it.
2. `status` is honest: `current` only if every claim was verified against live code.
3. Every cross-repo path is env-anchored, concrete, and resolves on disk.
4. The document is atomic, self-contained, prose-first, and in its one arc42 home.
5. Nothing was copied that should have been referenced.

If any of those is false, you are not done.

If the document is a BDR or ADR that a plan is blocked on, the plan resumes only once this is
**merged** — not merely written ([ADR-025](../../../methodology/ADR-025-operating-framework.md)). And a
code pull request must link its context-repo pull request or justify N/A
([ADR-017](../../../methodology/ADR-017-feature-lifecycle.md)).
