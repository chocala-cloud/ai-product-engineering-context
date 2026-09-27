#!/usr/bin/env bash
# PostToolUse hook (Write|Edit|MultiEdit): auto-format the edited Markdown file
# with Prettier, so AI-authored docs stay consistently formatted — the local,
# Claude-side complement to the CI `format-check` gate.
#
# Claude Code passes the tool call as JSON on stdin. This hook NEVER blocks:
# it always exits 0, so a formatting hiccup can't stop an edit.

input="$(cat)"

file="$(printf '%s' "$input" | python3 -c 'import json,sys
try:
    print(json.load(sys.stdin).get("tool_input", {}).get("file_path", ""))
except Exception:
    pass' 2>/dev/null)"

# Only Markdown files.
case "$file" in
  *.md) : ;;
  *) exit 0 ;;
esac

# Resolve to a repo-relative path before excluding. A substring match on the
# absolute path breaks inside a worktree: this repo's worktrees live under
# .claude/worktrees/<type>/<branch>, so every file's absolute path contains
# "/.claude/" (and "/docs/" on a docs/* branch) and was skipped unconditionally.
repo_root="$(cd "$(dirname "$0")/../.." && pwd)"
# Follow symlinks first: skills are exposed to this tool as .claude/skills/<name>
# symlinks into the canonical skills/ tree, so an edit made through that path must
# be judged by where the file really lives, not by the link that reached it.
if [ -e "$file" ]; then
  real="$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$file" 2>/dev/null)" \
    && [ -n "$real" ] && file="$real"
fi
case "$file" in
  "$repo_root"/*) rel="${file#"$repo_root"/}" ;;
  *) exit 0 ;;   # outside this repo — not ours to touch
esac

# Skip non-canonical areas (mirrors .prettierignore), anchored at the repo root.
case "$rel" in
  docs/* | .claude/* | *node_modules/*) exit 0 ;;
esac

[ -f "$file" ] || exit 0

npx --yes prettier --write "$file" >/dev/null 2>&1

# Surface convention violations for THIS file immediately (the local, edit-time
# complement to the CI gates). Non-blocking by design: the agent gets feedback and
# fixes it now, but a validator hiccup must never break an edit.
for v in validate_repo_refs validate_frontmatter check_links; do
  out="$(python3 "$(dirname "$0")/../../_ci/$v.py" "$file" 2>&1)" || true
  case "$out" in
    *✖*) printf '%s\n' "$out" >&2 ;;
  esac
done

exit 0
