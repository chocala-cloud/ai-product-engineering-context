---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    operating-framework,
    agent-skills,
    router,
    entry-gate,
    backfill,
    progressive-disclosure,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-008-agents-md.md,
    methodology/ADR-009-context-md-agent-skills.md,
    methodology/ADR-017-feature-lifecycle.md,
    methodology/ADR-019-discoverability.md,
    skills/README.md,
  ]
---

# ADR-025: Operating framework — five verbs, four skills, one router

**Status:** Proposed
**Date:** 2026-09-24

## Context

This repository has a well-formed method and a populated corpus. What it lacks is **procedure**: nothing tells a person or an agent _what to do_, in what order, and when they are done. Four layers should exist; three do.

| Layer                            | State                                                                                                                                          |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| **Policy** — what must happen    | Complete ([ADR-017](ADR-017-feature-lifecycle.md), [ADR-019](ADR-019-discoverability.md))                                                      |
| **Structure** — where things go  | Complete ([ADR-002](ADR-002-arc42-structure.md), [ADR-022](ADR-022-documentation-placement-and-granularity.md), templates, per-folder READMEs) |
| **Validation** — what breaks     | Present (`make check`)                                                                                                                         |
| **Procedure** — _how_ I do a job | **Missing**                                                                                                                                    |

Two consequences follow, and both are load-bearing for this decision.

**`AGENTS.md` is an index, not a router.** It says what is in the tree; it does not say what to do with it. A reader who knows the map still has to invent the method — how to answer a question with citations, how to plan a feature against accepted decisions, how to bring the repository back in step after shipping.

**[ADR-017](ADR-017-feature-lifecycle.md)'s enforcement is entirely exit-side.** Its three named mechanisms — the CI merge-gate on the code PR, the epic Definition-of-Done task, and the freshness backstop — all fire at or after the code pull request. Its policy is explicit that decisions precede tasks, but no mechanism holds the entry. The only entry-side device named anywhere is the PR-template nudge, which [ADR-019](ADR-019-discoverability.md) itself calls "a nudge, not a control". The result is a perverse incentive: when the only gate is the code PR, the rational move is to write the ADR retroactively to satisfy it — the exact alternative ADR-017 rejected on the grounds that documenting after the fact does not stop misaligned work.

The gap is live rather than theoretical. While this decision was being drafted, the repository this method was adopted from already contained a per-repo `ARCHITECTURE.md` under one service's folder in `repos/` — several hundred lines, `status: current`, arc42 §5, present for exactly one of its fourteen documented repositories, with no template, no entry in that folder's README, and no ADR declaring the slot. [ADR-022](ADR-022-documentation-placement-and-granularity.md) defines no such home and [ADR-023](ADR-023-system-architecture-overview.md) places the architecture view in `architecture/`. Nobody decided; content landed where its author improvised, because nothing routed them. That is the failure this ADR addresses, and it is the same failure whether the author is a human or an agent.

This ADR **completes** ADR-017's enforcement section on the entry side. It does not edit or supersede it, so there is no conflict with [ADR-004](ADR-004-adrs-immutable.md).

## Decision

Operate this repository through four **procedures**, published as canonical Agent Skills and reached through one router.

### 1. Five verbs, four skills

| Verb         | Question it answers                             | Skill              |
| ------------ | ----------------------------------------------- | ------------------ |
| **Explain**  | How does X work?                                | `ctx-understand`   |
| **Validate** | Does my idea conflict with what is decided?     | `ctx-understand`   |
| **Plan**     | How do we build this feature, per repository?   | `ctx-plan-feature` |
| **Document** | How do I write or curate this document?         | `ctx-document`     |
| **Backfill** | What must the repository absorb now we shipped? | `ctx-backfill`     |

Explain and validate share one skill: the same reading process, two output contracts. Four skills is a deliberate ceiling — the more skills exist, the less reliably a router selects among them.

### 2. Canonical and tool-agnostic, including the rules

Procedures live at `skills/workflows/<name>/SKILL.md` using the Agent Skills (`SKILL.md`) open standard, which [ADR-009](ADR-009-context-md-agent-skills.md) already mandates evolving toward.

**This applies to every tool-specific surface, not only skills.** For the procedures and conventions this repository **publishes** — how it is operated, how documents are written, how branches and commits are named — anything under `.claude/` is either a thin pointer to canonical content or a pure mechanism (a hook, a forcing function) carrying no content of its own. It is never a forked copy, and never the only home of such a convention. This is the pointer rule of [ADR-008](ADR-008-agents-md.md), generalized. A convention binding humans and every assistant must live where they can all read it, outside `.claude/`, where the validators and the CI reviewer ([ADR-011](ADR-011-ai-mr-review-against-context.md)) also see it.

The boundary is what the convention governs, not who wrote it. Purely local developer tooling — a helper that automates one person's workflow in one editor and dictates nothing about the repository's content — may live wholly under `.claude/`. `.claude/skills/worktree/` is the current instance and a **declared exception**: it is a full procedure with no canonical counterpart, and it restates the branch-naming convention that `CONTRIBUTING.md` now owns. It is left in place deliberately rather than migrated in the same change that establishes this rule; reconciling it (migrate, or reduce to a pointer plus mechanism) is follow-up work, not a licence to add more.

### 3. Naming

Every skill is named `ctx-<verb>`, and its folder name equals its `name` field. The prefix supplies provenance: [ADR-019](ADR-019-discoverability.md) makes `/add-dir` from another repository the primary consumption mode, so a skill named `plan-feature` would give no hint of its origin in a session full of other tools' skills. It is kept short because the `name` is also how the skill is invoked.

### 4. Output contracts are part of the decision

- Every claim carries its source — the document path, plus the live code path when verified against reality.
- No skill sets `status: current`; only a human who verified every claim does that ([ADR-015](ADR-015-authorship-human-owned-ai-assisted.md), [ADR-016](ADR-016-freshness-review-gate.md)).
- Writing a canonical document means `make check` is green before it is called done.
- `ctx-document` is the single procedural source for the writing rules; the other skills delegate to it and never restate them.

### 5. An entry gate that is a foundations check, not a lookup

`ctx-plan-feature` asks whether the foundations already in the repository — accepted ADRs, BDRs, patterns, flows — _reach_ this case. It is a subsumption question, not a search for a matching title, and it has three outcomes:

| Outcome                           | What happens                                                           |
| --------------------------------- | ---------------------------------------------------------------------- |
| Foundations exist and reach it    | Plan, explicitly constrained by them, citing each                      |
| Foundations are needed and absent | **Gate closes.** The terminal state is the drafted BDR/ADR, not a plan |
| No foundations needed             | Plan directly; the code PR's `N/A` will be legitimate                  |

Whether a decision is involved is settled by the high-impact path heuristics [ADR-017](ADR-017-feature-lifecycle.md) already defines — a changed API contract, a schema migration, a new service or external integration, crossing a bounded context, or contradicting an accepted ADR — not by judgment, which talks itself out of the gate. Ambiguity is escalated to a human, never resolved silently. And "exists" means **merged**, not drafted: if the skill drafted the decision and proceeded to the plan in the same session, the retroactive-ADR problem would simply have moved one step earlier.

### 6. Growth from both ends

`ctx-understand` reports the gaps it could not answer. Consultation is far more frequent than delivery, so gaps found while consulting are the highest-frequency growth signal available, and today they are lost.

`ctx-backfill` reads the merged pull-request diffs of a ticket and drafts what the repository must absorb. It reconciles against **code**, not against a plan: [ADR-018](ADR-018-versioning-main-source-of-truth.md) makes descriptions follow implementation, so a plan is a prediction while a diff is a fact, and no plan is persisted as a source of truth. Two conventions this organization follows make this free — the branch naming form `type/AVL-###-short-ref` (where `AVL-###` is GitHub issue `####`) discovers a ticket's pull requests, and the commit subject form `type(AVL-###): Title` in this repository reveals what was already backfilled.

### 7. Drafting is automated; acceptance is not

Everything `ctx-backfill` produces lands at `status: needs-review` and is never self-merged ([ADR-015](ADR-015-authorship-human-owned-ai-assisted.md)). The work automated is detection and drafting; the human's job shrinks from "remember what to document and write it" to "review a draft".

### 8. Layered enforcement, honestly labelled

| Layer                                                                                           | Forces anything?                                      |
| ----------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| The auto-loaded router rule                                                                     | **No** — prompt pressure. Effective, but no guarantee |
| The `PostToolUse` hook running the validators                                                   | **Yes**, but only in Claude Code — see below          |
| CI (`repo-refs`, frontmatter, links, format-check)                                              | **Yes** — blocks the merge                            |
| A GitHub-side control on the entry gate (branch protection / required check / issue automation) | **Yes** — blocks the transition                       |

The framework makes the correct path the easy one; it does not enforce it. Only the last three force anything, and the only true entry control lives on the GitHub side (branch protection, required status checks, issue automation), outside this repository's content.

## Alternatives Considered

### Alternative A: Tool-native skills only (the Claude Code layout, copied)

- **Description:** Publish the procedures solely under `.claude/skills/` and `.claude/rules/`, with no canonical counterpart.
- **Pros:** Maximum ergonomics in one tool; zero indirection; fastest to iterate.
- **Cons:** Contradicts [ADR-008](ADR-008-agents-md.md) and [ADR-009](ADR-009-context-md-agent-skills.md), which rejected tool lock-in for exactly this reason; Cursor, Codex and the CI reviewer receive nothing; the method forks between what is canonical and what is operational.
- **Rejected because:** The repository must be tool-agnostic to serve engineers on different assistants, and the Agent Skills standard already gives a tool-agnostic home.

### Alternative B: Canonical documents only, with no auto-loaded rule

- **Description:** Publish the procedures canonically and let agents discover them by navigating from `AGENTS.md`, with no `.claude/` surface at all.
- **Pros:** Maximum purity; zero duplication; nothing to keep in step.
- **Cons:** Loses the forcing function entirely — with no always-present pointer and no skill descriptor, an agent may never open them.
- **Rejected because:** That is precisely today's situation, which this ADR exists to change.

### Alternative C: Persist the master plan as a source of truth

- **Description:** Keep each feature's master plan and per-repository specs in the repository (a canonical `features/` folder, or by un-ignoring the scratch space), so the backfill step can reconcile the implementation against the plan.
- **Pros:** A durable record of intent; the exit gate becomes "close the list you opened" rather than "remember what changed".
- **Cons:** [ADR-018](ADR-018-versioning-main-source-of-truth.md) makes descriptions follow _implementation_. A plan is a prediction and a diff is a fact; reconciling current-state descriptions against a plan lets a stale prediction shape them, which is backwards. It also puts work-in-progress into a repository whose identity is the agreed design plus the current state, where it would rot unpruned.
- **Rejected because:** The intent it would preserve is already captured in the BDR/ADR at the entry gate, so the cost buys nothing the method does not already have.

### Alternative D: A machine-readable context-impact manifest inside the BDR/ADR

- **Description:** Have each decision record declare, in frontmatter, which documents a feature will create or update, and have the backfill step reconcile against that declaration.
- **Pros:** Canonical, immutable, parseable; converts the exit gate from recall into reconciliation without a new artifact.
- **Cons:** Unnecessary once backfill reads the diffs, and it only exists where a decision record exists; the "why" it seems to add already lives in the decision itself.
- **Rejected because:** It duplicates what the code already states, and the frontmatter schema would grow for no gain.

### Alternative E: Keep the manifest in the issue or the pull request and read it over MCP

- **Description:** Hold the expected context impact in the epic issue or the code PR description, and have the backfill step retrieve it through the GitHub MCP server.
- **Pros:** No new artifact in this repository; leans on the link-or-N/A gate ADR-017 already defines.
- **Cons:** [ADR-007](ADR-007-ai-consumption-retrieval-strategy.md) rejected MCP as a dependency because connector authentication is fragile in headless and CI agents; the branch and commit conventions already supply the same information from git alone.
- **Rejected because:** It adds a fragile dependency to obtain what git already answers.

### Alternative F: Auto-merge what the backfill step drafts

- **Description:** Let the backfill step open and merge its own documentation changes once the validators pass.
- **Pros:** The repository can never lag; no human step to forget.
- **Cons:** [ADR-015](ADR-015-authorship-human-owned-ai-assisted.md) rejects un-curated generation outright, and the research cited in [ADR-009](ADR-009-context-md-agent-skills.md) shows un-curated generated context files degrade agent performance rather than improving it.
- **Rejected because:** It would trade the repository's trustworthiness for its freshness, which inverts the point of having it.

### Alternative G: Fully automated backfill (webhook to CI agent to pull request) as the first step

- **Description:** Trigger the backfill step from an issue transition (e.g. the epic issue closing) through a workflow running a headless agent that opens the pull request unattended.
- **Pros:** Nobody has to remember anything; the exit gate becomes structural.
- **Cons:** Requires an agent runner and credentials in CI, and an automatically opened pull request full of drafts creates pressure to approve without reading — the failure mode Alternative F is rejected for.
- **Deferred, not rejected:** Manual invocation is the primary entry point, so this decision does not block on it. Adopt it once the drafting output has proven worth automating, and keep the `needs-review` floor when doing so.

## Consequences

### Positive

- A reader or agent is routed to a procedure instead of being handed a map and left to invent one.
- ADR-017's entry gate acquires a mechanism for the first time, and the mechanism drafts the decision, so the gate costs minutes rather than an afternoon — which addresses what ADR-017 names as its own primary risk, adoption.
- The repository grows from both consumption (gaps found while answering) and production (deltas found after shipping), instead of only at epic boundaries.
- Procedures are tool-agnostic, so Cursor, Codex, Copilot and the CI reviewer benefit without a second copy to maintain.
- The always-loaded surface stays small, consistent with the progressive-disclosure model of [ADR-009](ADR-009-context-md-agent-skills.md).

### Negative

- Four procedures are four documents to keep true; a stale procedure is worse than none.
- The router is prompt pressure, not a control — it can be ignored, and its effectiveness is not measurable from inside the repository.
- The only true entry control lives on the GitHub side (branch protection, required checks, issue automation), outside this repository's content, so it depends on a change this repository cannot make or verify.
- `.claude/rules/` is a tool convention; if it changes, the router stops loading **silently**. Accepted as a risk.
- **The edit-time hook is tool-coupled.** It is registered in `.claude/settings.json`, so it fires only in Claude Code — not in Cursor or Codex, and not when this repository is loaded read-only into another repo's session, which [ADR-019](ADR-019-discoverability.md) names as the primary consumption path. For every consumer except Claude Code, CI is the first and only mechanical gate.
- **Some rules have three statements and no parity check.** The cross-repo path rule appears in `AGENTS.md` (tool-agnostic entry), in the always-loaded floor, and in the `ctx-document` procedure; the router table likewise appears in three places. Each has a defensible reason to exist, but nothing verifies they agree, so they can drift — a parity check is future work.
- **Not every rule has a mechanical backstop.** Frontmatter, link integrity and cross-repo paths have a validator, a CI job and the hook. Reference-never-copy, arc42 placement, and this ADR's own `name`-equals-folder constraint have none; a skill's frontmatter is not validated at all, since `SKILL.md` is exempt from the ADR-006 shape.
- The backfill step cannot infer _why_ an implementation chose its approach, so it will always hand some items back to a human rather than drafting them.

### Constraints Introduced

- Procedures are canonical and tool-agnostic, under `skills/workflows/<name>/SKILL.md`; `.claude/` may only point at them.
- **No file under `.claude/` may be the sole home of a published convention** — it points at canonical content or is a pure mechanism. Adding a rule file under `.claude/rules/` that holds content of its own violates this ADR. Purely local developer tooling is out of scope; `.claude/skills/worktree/` is the declared exception recorded above.
- Skills are named `ctx-<verb>`; the folder name equals the `name` field.
- No skill sets `status: current`; everything the backfill step produces is `needs-review`.
- No master plan is persisted as a source of truth; backfill reconciles against merged code.
- The entry gate's classification uses ADR-017's high-impact path heuristics; ambiguity escalates to a human rather than being resolved silently.
- A decision blocking a plan must be **merged**, not merely drafted, before planning resumes.

## References

- [`methodology/ADR-008-agents-md.md`](ADR-008-agents-md.md) (the pointer rule, generalized here) · [`methodology/ADR-009-context-md-agent-skills.md`](ADR-009-context-md-agent-skills.md) (the Agent Skills standard and progressive disclosure)
- [`methodology/ADR-017-feature-lifecycle.md`](ADR-017-feature-lifecycle.md) (the lifecycle this completes on the entry side) · [`methodology/ADR-019-discoverability.md`](ADR-019-discoverability.md) (the second brain and `/add-dir` as the primary access)
- [`methodology/ADR-007-ai-consumption-retrieval-strategy.md`](ADR-007-ai-consumption-retrieval-strategy.md) (just-in-time loading; why MCP is not a dependency) · [`methodology/ADR-018-versioning-main-source-of-truth.md`](ADR-018-versioning-main-source-of-truth.md) (descriptions follow implementation)
- [`methodology/ADR-015-authorship-human-owned-ai-assisted.md`](ADR-015-authorship-human-owned-ai-assisted.md) and [`methodology/ADR-016-freshness-review-gate.md`](ADR-016-freshness-review-gate.md) (why drafting is automated and acceptance is not) · [`methodology/ADR-011-ai-mr-review-against-context.md`](ADR-011-ai-mr-review-against-context.md) (conformance at PR time, the correct owner of divergence detection)
- [`methodology/ADR-004-adrs-immutable.md`](ADR-004-adrs-immutable.md) (why this completes rather than edits ADR-017) · [`methodology/ADR-022-documentation-placement-and-granularity.md`](ADR-022-documentation-placement-and-granularity.md) and [`methodology/ADR-023-system-architecture-overview.md`](ADR-023-system-architecture-overview.md) (the placement rules an unrouted author bypassed)
- [Anthropic — Agent Skills overview (progressive disclosure)](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
