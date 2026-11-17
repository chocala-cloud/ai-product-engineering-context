---
name: ctx-backfill
description: >
  Update this context repository after a ticket has shipped — read the merged pull-request diffs for
  an AVL-### ticket and draft the flows, data models, patterns, integrations, glossary terms and risks the
  repository must absorb. Use at a task or epic's Definition of Done, or at any point during an open
  epic to catch up incrementally. Drafts at status needs-review, never merges, and escalates anything
  that contradicts an accepted ADR.
---

# ctx-backfill — retro-propagate what shipped

The procedure for bringing this repository back in step after a ticket has shipped. It reads the
**merged code**, not a plan: [ADR-018](../../../methodology/ADR-018-versioning-main-source-of-truth.md)
makes descriptions follow implementation, so a plan is a prediction while a diff is a fact. Decided in
[ADR-025](../../../methodology/ADR-025-operating-framework.md); the router is
[`skills/README.md`](../../README.md).

It **drafts**; it never accepts. Everything it produces lands `status: needs-review` and a human curates
and opens the pull request ([ADR-015](../../../methodology/ADR-015-authorship-human-owned-ai-assisted.md)).

## When this fires

- A task or epic reached Definition of Done and the repository has not caught up
  ([ADR-017](../../../methodology/ADR-017-feature-lifecycle.md)'s exit gate).
- An epic is still open but several pull requests have merged — catch up now, while the author still
  remembers why.
- Someone asks what the repository owes for a ticket.

Give it a ticket id. Without one it cannot discover anything.

## Red flags — these thoughts mean stop

| Thought                                                   | Reality                                                                                        |
| --------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| "The diff shows the adapter, so I know why they built it" | A diff shows **what**, never **why**. The why is a decision — escalate it, never invent it.    |
| "I'll write the flow now, the epic is nearly done"        | A flow is the whole cross-repo journey. Written at pull request 3 of 7, it is fiction.         |
| "The code does X, so X is the current state"              | Not if an accepted ADR says otherwise. That is a divergence to escalate, not a fact to record. |
| "This looks right, I'll set `current`"                    | Everything you produce is `needs-review`. You verified nothing against a human's intent.       |
| "I already documented this ticket"                        | Check the git log for the ticket. Trust the answer, not your memory.                           |
| "The plan said it would work this way"                    | Plans are predictions. Read the merged code.                                                   |
| "The validators pass, I'll open the pull request"         | Green means well-formed, not true. A human curates and owns it.                                |

## Step by step

### 1 — Discover what shipped

Branch naming is `type/AVL-###-short-ref` ([`CONTRIBUTING.md`](../../../CONTRIBUTING.md)), where
`AVL-###` is the ticket's number in the global AVL sequence (not a GitHub issue number), so every pull
request for a ticket is findable from the branch name in each repository registered in
[`repos.md`](../../../repos.md):

```bash
# Per repository under $AVILA_REPOS_ROOT — the layout is flat, one directory per repository
git -C "$AVILA_REPOS_ROOT/<repo>" log --all --oneline --grep='AVL-###'
git -C "$AVILA_REPOS_ROOT/<repo>" branch -a --list '*AVL-###*'

# Or through the GitHub CLI — one repository, or the whole organization at once
gh pr list --repo avila-labs-dev/<repo> --state merged --search "AVL-###"
gh search prs "AVL-###" --owner avila-labs-dev --merged
```

Read the **merged** diffs. An open pull request is not yet fact.

### 2 — Discover what is already backfilled

Commits here are `type(AVL-###): Title`, so this repository records its own history against the ticket:

```bash
git log --grep='AVL-###' --name-only --format='%h %s'
```

Documents listed there are done. **Pending work = what shipped minus what is already written.** No
manifest, no state file, no memory — the skill is idempotent by construction, so running it twice is
safe.

### 3 — Classify every delta

One signal, one arc42 home
([ADR-022](../../../methodology/ADR-022-documentation-placement-and-granularity.md),
[ADR-026](../../../methodology/ADR-026-per-repo-architecture-view.md)):

| Signal in the merged code                                             | Home                                                                                        |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| A changed OpenAPI spec, or a new endpoint                             | `flows/` if the journey changes; that repo's `CONTEXT.md` if the contract surface changes   |
| A new adapter to an external system                                   | `integrations/` per system, plus `repos/<svc>/patterns/` if it introduces a repo mechanism  |
| A new domain entity, aggregate, or field with meaning                 | `data-models/` — one entity per file                                                        |
| A new domain event, or a change to the outbox                         | `flows/` for the behaviour, `repos/<svc>/patterns/` for the mechanism                       |
| A new domain term appearing in code or API                            | `glossary/` per bounded context — vocabulary only, no behaviour                             |
| A new schema migration, per-tenant partition or collection            | `data-models/` for the **meaning**; the schema itself is referenced, never copied (ADR-013) |
| New per-tenant configuration or an override                           | `tenants/`                                                                                  |
| A workaround, an unresolved TODO, a silent degradation, a manual step | `risks/` — one risk per file                                                                |
| A change to the repository's internal structure or module graph       | `repos/<svc>/ARCHITECTURE.md`, where that repository has one                                |
| **Anything that breaks a `CONTEXT.md` invariant or an accepted ADR**  | **Nothing. Escalate — see step 5.**                                                         |

When a signal could go two places, the question decides: "where does what live" is `ARCHITECTURE.md`;
"how does one mechanism work" is `patterns/`; "what happens at runtime" is `flows/`; "what does this word
mean" is `glossary/`.

### 4 — Respect what is safe to write yet

Incremental backfill on an open epic is useful, but it can document something a later pull request
rewrites. Order by stability:

- **Safe now:** the repository axis (`repos/<svc>/patterns/`, `CONTEXT.md`, `ARCHITECTURE.md`), entities
  in `data-models/`, glossary terms, risks. Each is local to one pull request and independent of the rest.
- **Wait for the epic to close, or nearly:** cross-repo `flows/`. A flow _is_ the complete journey
  (ADR-022); with three of seven pull requests merged you would be inventing the other four.

### 5 — Draft, and separate what you cannot know

For each classified delta, invoke `ctx-document` and follow it exactly. Two hard rules on top:

- **Everything lands `status: needs-review`**, with a blockquote right under the title saying it was
  AI-drafted from merged code and awaits human curation — the wording `ctx-document` prescribes:

  > `status` is `needs-review`: AI-drafted from the merged code for AVL-### on YYYY-MM-DD; awaiting a
  > named human's curation (ADR-015). Verify every claim below before relying on it.

- **Never draft a decision record.** A diff cannot tell you why an approach beat its alternatives. List
  those items separately, as questions for a human, under a heading that says so.

Then report divergences separately again: where the merged code contradicts an accepted ADR or a
documented invariant. Do not fix it, and **do not record the violation as current state** — that would
launder a divergence into the source of truth. Name the ADR, name the code, hand it over. Conformance is
[ADR-011](../../../methodology/ADR-011-ai-mr-review-against-context.md)'s job at pull-request time,
which is the right moment; you are the backstop that noticed afterwards.

### 6 — Gate

```bash
make check
```

Green before anything is called done.

## The output contract

| Block                     | Contents                                                                                               |
| ------------------------- | ------------------------------------------------------------------------------------------------------ |
| **Classification table**  | Every delta → home, action (create or update), state: already backfilled, pending, or not inferable    |
| **Drafts**                | One per pending item, `status: needs-review`, `make check` green                                       |
| **Cannot infer the why**  | The items needing a human decision, phrased as questions. Never drafted as if answered.                |
| **Divergences**           | Where merged code contradicts an accepted ADR or invariant. Named, not fixed, not recorded as current. |
| **Deferred by stability** | The cross-repo flows you did not write yet, and what has to merge first                                |

## Done means

1. Every merged pull request for the ticket was read, and the table accounts for each delta.
2. Nothing already in this repository's history for that ticket was drafted twice.
3. Every draft is `status: needs-review` with the curation note in its body.
4. The "cannot infer the why" list exists — empty only if the ticket introduced no decision.
5. Divergences are escalated, not documented as current state.
6. `make check` is green.
7. **You did not open or merge the pull request.** A human curates and owns it.
