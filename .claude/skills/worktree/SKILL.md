---
name: worktree
description: >
  Creates an isolated git worktree for feature implementation and copies the plan documents
  (docs/features/) into it so they're available during implementation. Use when the analysis
  and task generation are done and it's time to start writing code in isolation, or when asked
  to "create a worktree", "set up a worktree for AVL-###", or "start implementing in a worktree".
argument-hint: "[branch-name] [plan-docs-folder]"
---

# Worktree Skill

Sets up an isolated working environment for feature implementation.

## When to use

After planning (`ctx-plan-feature`) has produced:
```
docs/features/[feature-name]/
  ├── 00-overview.md
  ├── 01-implementation-steps.md
  ├── 02-concerns.md
```

Plan docs are intentionally NOT committed — they stay as local working files.

## What this skill does

1. Creates a worktree on the feature branch using `git worktree add` directly
2. Copies the plan docs folder into the worktree
3. Copies `.claude/` config and dot files so the worktree is fully self-contained
4. Opens a new IntelliJ window for the worktree (uses Cursor instead if it is detected)
5. Confirms everything is in place

---

## Step-by-Step Process

### Step 1 — Confirm plan docs exist

```bash
ls docs/features/[feature-folder]/
```

At minimum `00-overview.md` and `01-implementation-steps.md` must be present.

### Step 2 — Note the main workspace path

```bash
pwd
```

Save the output as `MAIN` — used in all copy commands below.

### Step 3 — Verify not already inside a worktree

```bash
git rev-parse --show-toplevel
git worktree list
```

Never create a worktree from inside another worktree. If the current workspace is a worktree,
stop and ask the user to run this from the main workspace.

### Step 4 — Create the worktree with git directly

Use `git worktree add` — **never `EnterWorktree`**. The `EnterWorktree` tool sanitizes `/` to `+`
in names, which breaks the branch naming convention `feature/AVL-###-name`.

```bash
# Create parent directories if needed (e.g. .claude/worktrees/feature/)
mkdir -p .claude/worktrees/[parent-of-branch]

# Create the worktree and branch in one step
git worktree add .claude/worktrees/[branch-name] -b [branch-name]
```

Example for branch `feature/AVL-42-change-plan`:
```bash
mkdir -p .claude/worktrees/feature
git worktree add .claude/worktrees/feature/AVL-42-change-plan -b feature/AVL-42-change-plan
```

Define a variable for convenience in subsequent steps:
```
WORKTREE=[MAIN]/.claude/worktrees/[branch-name]
```

### Step 5 — Copy plan docs into the worktree

```bash
mkdir -p [WORKTREE]/docs/features
cp -r [MAIN]/docs/features/[feature-folder] [WORKTREE]/docs/features/
```

### Step 6 — Copy `.claude/` configuration into the worktree

```bash
rsync -a --exclude='worktrees/' [MAIN]/.claude/ [WORKTREE]/.claude/
```

- `rsync -a` preserves directory structure and permissions
- `--exclude='worktrees/'` prevents recursively nesting worktrees inside each other

### Step 7 — Copy root dot files into the worktree

```bash
for f in [MAIN]/.*; do
  name=$(basename "$f")
  [[ "$name" == "." || "$name" == ".." || "$name" == ".claude" || "$name" == ".git" ]] && continue
  if [ -d "$f" ]; then
    rsync -a "$f/" "[WORKTREE]/$name/"
  else
    cp "$f" "[WORKTREE]/$name"
  fi
done
```

**Why `rsync` for directories:** `cp -r src dst` when `dst` already exists nests `src` inside `dst`.
`rsync -a src/ dst/` always merges — safe whether or not `dst` exists.

### Step 7b — Copy `dotenvs/` folder into the worktree

The `dotenvs/` directory is not a dot entry so it is skipped by the loop above.
It contains gitignored secret files (`.env`, etc.) that must be copied explicitly:

```bash
rsync -a [MAIN]/dotenvs/ [WORKTREE]/dotenvs/
```

### Step 8 — Open the IDE for the worktree

Use IntelliJ IDEA by default; open Cursor instead if it is detected.

```bash
if command -v cursor &> /dev/null; then
  cursor [WORKTREE]
elif [ -d "/Applications/Cursor.app" ]; then
  open -na "Cursor" --args [WORKTREE]
elif command -v idea &> /dev/null; then
  idea [WORKTREE]
else
  open -na "IntelliJ IDEA" --args [WORKTREE]
fi
```

- IntelliJ IDEA is the default (`idea` CLI or the app bundle)
- If Cursor is detected (CLI in PATH or `/Applications/Cursor.app`), it is used instead — it picks up the `.claude/` skills and rules copied in the previous steps
- `-n` (IntelliJ app-bundle path) forces a brand-new instance — never reuses the existing main-workspace window
- The title bar shows the worktree directory name, making it easy to tell the two windows apart

Wait for the IDE to finish indexing before starting implementation.

### Step 9 — Confirm and hand off

```bash
ls [WORKTREE]/docs/features/[feature-folder]/
git worktree list
```

---

## Why `git worktree add` instead of `EnterWorktree`

`EnterWorktree` sanitizes `/` → `+` in names, producing branch `worktree-feature+AVL-###`
and directory `.claude/worktrees/feature+AVL-###`. Both violate the project's git naming
convention (`feature/AVL-###-short-ref`). Using `git worktree add` directly gives full
control over the branch name and directory structure.

## Why copy instead of using absolute paths

- Edits during implementation (ticking off tasks) stay inside the worktree
- The main workspace stays untouched — plan docs remain as-is there too
- The worktree is fully self-contained

---

