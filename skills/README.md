# skills/ — How this repository is operated

The canonical, tool-agnostic procedures for working with this repository, published as Agent Skills
(`SKILL.md`) per [`methodology/ADR-009-context-md-agent-skills.md`](../methodology/ADR-009-context-md-agent-skills.md)
and decided in [`methodology/ADR-025-operating-framework.md`](../methodology/ADR-025-operating-framework.md).

[`AGENTS.md`](../AGENTS.md) tells you **what is in the tree**. This tells you **what to do**.

The tool-specific surfaces for these procedures — `.claude/skills/ctx-document` and
`.claude/rules/framework-router.md` — are thin pointers to these files, never forked copies
([ADR-008](../methodology/ADR-008-agents-md.md)). The adapter is a **symlink**:
`.claude/skills/ctx-document` → `../../skills/workflows/ctx-document`, so there is nothing to keep in
step. `.claude/skills/worktree/` is local developer tooling and a declared exception, recorded in
[ADR-025](../methodology/ADR-025-operating-framework.md).

Verified 2026-07-28 in the repository this method was adopted from: a fresh Claude Code session in a worktree lists `/ctx-document` and shows the
`description` from the canonical file, so discovery follows the symlink and reads through it. Use the
same mechanism for every skill added here — one `ln -s` into `.claude/skills/`, no copied text, nothing
that can drift.

## Pick your verb

| You want to…                                         | Skill              | It gives you                                                            |
| ---------------------------------------------------- | ------------------ | ----------------------------------------------------------------------- |
| Understand how something works                       | `ctx-understand`   | An answer with citations, freshness caveats, and the gaps it found      |
| Check whether an idea conflicts with what is decided | `ctx-understand`   | Conflicts and precedent, each traced to an accepted ADR, BDR or pattern |
| Plan a feature across repositories                   | `ctx-plan-feature` | A foundations check, then a master plan plus one spec per repository    |
| Write, edit, or curate a document here               | `ctx-document`     | A conforming document with `make check` green                           |
| Update this repo after shipping a ticket             | `ctx-backfill`     | Classified deltas and drafts at `status: needs-review`                  |

Five intents, four skills: understanding how something works and checking an idea against what is
decided share one reading process and differ only in what they hand back.

## Rules that hold across all four

1. **Every claim carries its source** — the document path, plus the live code path when it was verified
   against reality. An uncited claim is not defensible, and defensibility is the premise of
   [ADR-015](../methodology/ADR-015-authorship-human-owned-ai-assisted.md).
2. **No skill sets `status: current`.** Only a human who verified every claim does that.
3. **Writing a canonical document means `make check` is green** before you call it done. Run it; do not
   rely on memory.
4. **`ctx-document` owns the writing rules.** The others delegate to it and never restate them, so
   there is one procedural source just as the ADRs are the one authoritative source.

## Status

All four procedures are implemented.

What is **not** yet in place is the pair of controls that make two of them mandatory rather than merely
easy ([ADR-025](../methodology/ADR-025-operating-framework.md) §8): a GitHub branch-protection rule or
required check that blocks a pull request without a merged decision, and an issue-close automation
(GitHub Actions on `issues: closed`) that opens the backfill task. Both live in GitHub's settings and
workflows, outside this repository's content, and need organization-admin rights. Until they exist,
`ctx-plan-feature`'s foundations gate and `ctx-backfill`'s exit work are followed because the tooling
makes them the easy path — not because anything stops you skipping them.

## Where the depth lives

Each skill is a procedure with gates, not a description: a checklist, the traps that mean stop, and an
explicit statement of what "done" means. The rationale behind every rule stays in
[`methodology/`](../methodology/README.md); these files are how the rules get applied.
