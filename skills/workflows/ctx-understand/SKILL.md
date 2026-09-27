---
name: ctx-understand
description: >
  Explain how something works in this system, or check whether an idea conflicts with what has
  already been decided. Use when asked how a flow, service, entity, integration or tenant behaves;
  when asked whether something is already decided, already exists, or contradicts an accepted ADR,
  BDR or pattern; or before committing to an idea. Answers with citations, says which sources were
  unverified, and reports what the repository could not answer.
---

# ctx-understand — explain, and validate against what is decided

The procedure for answering a question about this system from the repository, and for checking an idea
against what has already been decided. Two modes, one reading process: they differ only in what they
hand back. Decided in [ADR-025](../../../methodology/ADR-025-operating-framework.md); the router that
picks between the four procedures is [`skills/README.md`](../../README.md).

This skill **never writes**. Its job is a trustworthy answer, and the honest admission of what it could
not answer.

## When this fires

- "How does X work?" — a flow, a service, an entity, an integration, a tenant customization.
- "Is this already decided?" or "does this conflict with anything?" — before committing to an idea.
- `ctx-plan-feature` needs its consult step before it can plan.
- Someone is about to duplicate context that already exists here.

If the answer reveals a gap worth filling, hand off to `ctx-document`. Do not fill it here.

## Red flags — these thoughts mean stop

| Thought                                     | Reality                                                                                    |
| ------------------------------------------- | ------------------------------------------------------------------------------------------ |
| "I'll grep the term and read what comes up" | Grep finds words, not concerns. Enter by the axis the question belongs to.                 |
| "The doc says so, that settles it"          | Check `status:` first. `needs-review` means nobody verified it.                            |
| "It's dated this year, close enough"        | `last_updated` is a date, not a guarantee. If the claim is load-bearing, read the code.    |
| "I could not find it, so it does not exist" | Two axes, every repository in `repos.md`. Say what you searched before concluding absence. |
| "I'll paraphrase what the docs say"         | An answer without paths cannot be verified or corrected. Cite every claim.                 |
| "The gap is not my problem"                 | The gap is the most valuable thing you found. Report it.                                   |
| "I'll just fix the doc while I am here"     | This skill does not write. Hand off to `ctx-document`.                                     |

## Step by step

### 1 — Enter by the right axis

[ADR-021](../../../methodology/ADR-021-bounded-contexts-vs-repositories.md) defines two axes, and
mixing them is why answers come out shallow.

| The question is about…                  | Read in this order                                                                                                 |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| A domain concept, journey or entity     | `glossary/` → `data-models/` → `flows/` → `patterns/`                                                              |
| How one repository does something       | `repos/<svc>/CONTEXT.md` → `repos/<svc>/patterns/` → that repo's live rules under `${AVILA_REPOS_ROOT}`            |
| Where things live inside one repository | `repos/<svc>/ARCHITECTURE.md` if it exists ([ADR-026](../../../methodology/ADR-026-per-repo-architecture-view.md)) |
| What talks to what                      | `architecture/system-landscape.md` → `repos.md` → `integrations/`                                                  |
| Whether something is decided            | `decisions/` and `business-decisions/` → `patterns/` → `methodology/` if it concerns the repo itself               |
| A per-tenant difference                 | `tenants/` → that tenant's configuration under `${AVILA_REPOS_ROOT}` (the configuration repository in `repos.md`)  |

Follow `related_docs` rather than guessing filenames. [`AGENTS.md`](../../../AGENTS.md) is the index if
you are lost.

### 2 — Read the frontmatter before trusting the body

For every document you are about to rely on:

- `status: current` — a human verified every claim. Trust it, cite it.
- `status: needs-review` — **nobody verified it.** Usable, but the answer must say so.
- `status: deprecated` or `superseded-by:<id>` — do not build on it; follow the pointer.
- `last_updated` far in the past — a staleness signal, not a verdict.

### 3 — Verify against reality when it matters

Open the live source under `${AVILA_REPOS_ROOT}` when the document is `needs-review`, when it is old,
when it is absent, or when the claim is load-bearing for a decision the asker is about to make.
Verifying is cheap; being wrong about an invariant is not.

### 4 — Answer to the contract

## The answer contract

| Block                       | Always        | Contents                                                                                                                                |
| --------------------------- | ------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| **Answer**                  | yes           | The explanation, in prose, front-loaded.                                                                                                |
| **Sources**                 | yes           | Every claim → its document path, plus the live code path where you verified it.                                                         |
| **Confidence**              | yes           | Which sources were `needs-review` or stale; what you verified against code and what you took on trust.                                  |
| **Conflicts and precedent** | validate mode | Which accepted ADR, BDR or pattern constrains or contradicts the idea, and what precedent exists. Name the document, not just the rule. |
| **Gaps**                    | yes           | What the repository could **not** answer. Empty is valid — but only after you looked.                                                   |

Say the confidence plainly. "The tenant claim is verified against the code; the retry count comes from a
`needs-review` document" is useful. "Fairly confident" is not.

The Gaps block is the point, not a courtesy: consultation happens far more often than delivery, so gaps
found while answering are the highest-frequency signal for what the repository still owes
([ADR-025](../../../methodology/ADR-025-operating-framework.md)). Offer to record a substantive one — a
GitHub issue, or a `risks/` entry through `ctx-document`. Never record it silently, and never treat
reporting it as optional.

## Done means

1. Every claim in the answer has a path next to it.
2. The confidence block names every unverified or stale source you leaned on.
3. In validate mode, the conflicts block cites accepted decisions by document, or states plainly that none apply.
4. The gaps block is present — including when it is empty, which means you looked.
5. You changed no file. Filling a gap is `ctx-document`'s job.
