# Contributing

How to propose a change to this repository. The conventions here apply to everyone — humans and AI
assistants alike — which is why they live outside `.claude/`
([ADR-025](methodology/ADR-025-operating-framework.md)).

Before anything else: **what** to write and **where** is covered by [`AGENTS.md`](AGENTS.md) and the four
procedures in [`skills/README.md`](skills/README.md). This file covers only branches, commits, and the
gate before a pull request.

## Before you open a pull request

```bash
make check      # frontmatter + links + repo-refs + format-check + lint — all blocking
make test-ci    # behavioural tests for the _ci validators and the edit hook
```

Both must be green. Run them; do not rely on memory. `make check` needs `AVILA_REPOS_ROOT` set for the
on-disk resolution pass — see the local setup in [`README.md`](README.md).

CI runs everything in `make check`, plus `_ci/test-single-file.sh`. It does **not** run
`_ci/test-edit-hook.sh`, which exercises the Claude Code edit hook: that needs `python3` and `npx` in
one image and the hook never executes in CI. So `make test-ci` is the only place that check happens —
run it locally when you touch `.claude/scripts/format-md.sh` or the validators.

## Branch naming

```text
type/AVL-<n>-short-reference
```

- Type prefix: `feat/`, `fix/`, `chore/`, `docs/`, `refactor/`, `test/` or `ci/` — the list
  `.orca/new-worktree.sh` enforces, identical in every avila-labs repository
- `AVL-<n>` uppercase, immediately followed by a hyphen. **AVL numbers are one global ticket sequence**
  shared by every avila-labs repository; they are **not** GitHub issue numbers. A ticket is tracked as a
  GitHub issue titled `AVL-<n> — <title>` in each repository its work lands in (one issue per repository
  when it spans several), all on the organisation's project, and the issue number differs from the AVL
  number. The prefix makes a ticket greppable across every repository, which is what `ctx-backfill`
  relies on
- Reference: lowercase, hyphen-separated, two to five words
- **Never commit directly to `main`**: merge through a pull request whose title carries the `AVL-<n>` key
  and whose description closes the repository's issue (`Closes #<issue>`)
- **`main` is protected in every repository** by a ruleset: a pull request with one approval and the
  repository's CI checks, squash or rebase only, linear history, and no force push or deletion. GitHub
  does not let you approve your own pull request, so the owner merges theirs with the admin bypass:
  `gh pr merge --rebase --admin`. Only the owner creates `v*` release tags.

Illustrative — the shape, not real history:

```text
docs/AVL-12-subscription-lifecycle-flow
chore/AVL-7-validators-on-github-actions
```

**Methodology work has no ticket.** Changes to how the repository itself works — the method, the
validators, the operating framework — are branched without an `AVL-###`:

```text
docs/register-repositories
docs/ratify-methodology-adrs
```

## Worktrees

New work happens in a git worktree, never in the main checkout. From the main checkout:

```bash
.orca/new-worktree.sh docs/AVL-12-subscription-lifecycle-flow
```

The script checks the branch name against the rule above, creates the worktree at
`.development/worktrees/<project>/<branch>` — `<project>` being the main checkout's folder name — from
`origin/main`, and runs `.orca/setup-worktree.sh`, which copies the local-only files the worktree needs
(`docs/`, `dotenvs/`, `.claude/`, `.envrc.local`, `.env*`) without overwriting anything tracked. Run
`.orca/setup-worktree.sh` by hand inside a worktree another tool created. `.development/worktrees/` is
git-ignored. Both scripts are identical across the avila-labs repositories.

## Commit messages

```text
type(AVL-###): Title in sentence case
```

Without a ticket, drop the parentheses: `type: Title in sentence case`.

- The separator is a colon followed by a space
- Sentence case: first word capitalised, the rest lowercase
- Under 72 characters
- A body is optional, for non-trivial changes: one blank line, then hyphen-prefixed bullets saying **what** changed
  and **why** when it is not obvious. Three to six bullets is typical.

### Types

| Type       | Use for                                | Common here?           |
| ---------- | -------------------------------------- | ---------------------- |
| `docs`     | Documentation content                  | **Yes — the default**  |
| `chore`    | CI, tooling, validators, skills, rules | **Yes**                |
| `refactor` | Restructuring documents, no new claims | Occasionally           |
| `feat`     | New feature or behaviour               | Rare — no product code |
| `fix`      | Bug fix                                | Rare — validators only |
| `test`     | Tests only                             | Rare — `_ci/` only     |

### Examples

Illustrative — the shape, not real history:

```text
docs(AVL-12): Document the subscription lifecycle flow
docs(AVL-9): Accept ADR-001 on the primary data store
chore(AVL-7): Move the validators to GitHub Actions
```

With a body, when the change deserves context — the shape, not a quote:

```text
docs(AVL-12): Document the subscription lifecycle flow

- <what changed: the document and the claim it now makes>
- <what changed: a second, related document>
- <why, when it is not obvious from the diff>
```

## Never include

- AI-generated footers — no `Co-Authored-By: Claude`, no `Generated with Claude Code`
- Content copied from another repository's code, spec, or configuration — reference the live source
  instead ([ADR-013](methodology/ADR-013-content-origin.md))
- `status: current` on a document whose claims you have not verified against live code
  ([ADR-015](methodology/ADR-015-authorship-human-owned-ai-assisted.md))
