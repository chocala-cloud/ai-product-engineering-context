---
name: ctx-plan-feature
description: >
  Plan a feature across repositories, grounded in what has already been decided. Use when asked how to
  build, implement or approach a feature, epic or ticket that touches this system. Starts by checking
  whether the foundations we already have reach this case; when a business or architectural decision is
  missing, it drafts that decision instead of a plan. Otherwise it produces the cross-repo sequence plus
  one self-sufficient spec per repository, every constraint traced to its source.
---

# ctx-plan-feature — the foundations gate, then the plan

The procedure for shaping a feature so it is grounded in accepted decisions before anyone writes code.
Its first step is a gate, and that gate is the point: it converts
[ADR-017](../../../methodology/ADR-017-feature-lifecycle.md)'s policy that decisions precede tasks — a
policy with no mechanism until now — into the default path of the tool people actually use. Decided in
[ADR-025](../../../methodology/ADR-025-operating-framework.md); the router is
[`skills/README.md`](../../README.md).

## When this fires

- "How do we build X?" for anything beyond a trivial change.
- An epic or ticket needs technical shaping before tasks are written.
- Someone is about to start implementing without checking what constrains it.

## Red flags — these thoughts mean stop

| Thought                                                | Reality                                                                                       |
| ------------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| "No ADR matches this title, so there is no foundation" | It is a subsumption question, not a lookup. Existing decisions may already reach this case.   |
| "This is small, it needs no decision"                  | Use the heuristics below, not your judgement — judgement talks itself out of the gate.        |
| "I'll draft the ADR and keep planning in this session" | "Exists" means **merged**. Otherwise the retroactive-ADR problem just moved one step earlier. |
| "The team can figure out the constraints"              | An untraced constraint is unverifiable. Cite the document for each one.                       |
| "One plan is enough, the repositories are similar"     | Each spec is consumed by an agent in that repository alone. It must stand by itself.          |
| "I'll note the architecture as-is and move on"         | If the plan contradicts an accepted ADR, that is a decision to make, not a detail to absorb.  |

## Step by step

### 1 — The foundations check (HARD GATE)

The question is **not** "does an ADR with this name exist?" — that is a lookup, and it would either wave
everything through or demand ceremonial ADRs for trivia. The question is **subsumption**: do the
foundations we already have _reach_ this case? Foundations are broader than decision records — an
accepted entry in `patterns/` or an existing document in `flows/` can be the foundation just as well.

Three outcomes. State **which** artifact covers the case and **how far** its coverage reaches:

| Outcome                           | What you do                                                      |
| --------------------------------- | ---------------------------------------------------------------- |
| Foundations exist and reach it    | Plan, explicitly constrained by them, citing each                |
| Foundations are needed and absent | **Stop planning.** Your terminal state is the drafted BDR or ADR |
| No foundations needed             | Plan directly; the code pull request's `N/A` will be legitimate  |

**Whether a decision is involved is decided by heuristics, not judgement.** These are ADR-017's own
high-impact paths — the ones on which it already disallows the merge-gate `N/A`:

| Signal in the feature's blast radius                  | Decision involved?                         |
| ----------------------------------------------------- | ------------------------------------------ |
| Touches an OpenAPI contract                           | **Yes**                                    |
| A schema migration or a new per-tenant data partition | **Yes**                                    |
| A new service or a new external integration           | **Yes**                                    |
| Crosses a bounded context                             | **Yes**                                    |
| Contradicts or amends an accepted ADR                 | **Yes, by definition**                     |
| None of the above                                     | No — plan directly                         |
| Ambiguous                                             | **Ask a human.** Never resolve it silently |

For the ambiguous case, do not dictate — expose the residue: "ADR-004 covers per-tenant provider
resolution; it does not settle what a brand-new provider implies. Is that a decision?" That is a question
a human answers in thirty seconds, and it leaves a record of why the answer was yes or no.

**"Exists" means merged, not drafted.** When the gate closes, draft the decision through `ctx-document`,
then stop. Planning resumes in a later session once it is on `main`.

### 2 — Consult

Run `ctx-understand`'s process: axis first, frontmatter before body, verify what is load-bearing. Its
confidence block matters here — a plan built on a `needs-review` document inherits that uncertainty and
must say so.

### 3 — Blast radius

Which repositories does this touch? [`repos.md`](../../../repos.md) is the index; the Container view in
[`architecture/`](../../../architecture/README.md) (`system-landscape.md`, once drawn) shows what talks to
what. Name them explicitly: an unlisted repository is a spec nobody writes.

### 4 — Per repository, gather the real constraints

For each repository in the radius, read in this order:

1. `repos/<svc>/CONTEXT.md` — commands, conventions, forbidden actions, odd tooling
2. `repos/<svc>/patterns/` — the mechanisms that repository actually uses
3. `repos/<svc>/ARCHITECTURE.md` where it exists — where things live
   ([ADR-026](../../../methodology/ADR-026-per-repo-architecture-view.md))
4. That repository's **live** rule files under `${AVILA_REPOS_ROOT}` — authoritative, and often newer than
   anything here

### 5 — Produce

## The output contract

| Artifact                     | Contents                                                                                                                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Master plan**              | The cross-repo sequence: what goes first, which contracts change before implementations (API-first: the OpenAPI spec precedes the code), what blocks what. Scratch, not canonical.             |
| **One spec per repository**  | Self-sufficient: that repository's invariants restated as rules for _this_ change, the concrete files, ports and adapters, the contract changes, the expected tests                            |
| **Constraints with sources** | Every constraint traced to its ADR, its pattern document, that repository's `CONTEXT.md`, or the live rule file — so the implementer can verify it and a reviewer knows what the plan promised |

Each spec is consumed by an agent working in **that repository alone**, in its own worktree. That is why
it must stand by itself rather than referring back to the master plan.

## Done means — one of two

**Gate closed:** a drafted BDR or ADR and nothing else. No plan, no specs. Say plainly that planning
resumes once it is merged.

**Gate passed:**

1. Every constraint in every spec has its source next to it.
2. Each spec is self-sufficient for an agent in that repository alone.
3. The master plan states the cross-repo order and what blocks what.
4. The list of repositories needing a worktree is explicit — that is the input to the worktree procedure.
5. You wrote no canonical document. A decision the gate demanded goes through `ctx-document`.
