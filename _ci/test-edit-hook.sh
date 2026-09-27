#!/usr/bin/env bash
# The PostToolUse hook must surface ADR-024 violations for the edited file,
# skip non-canonical areas, and never block the edit (always exit 0).
#
# Runs .claude/scripts/format-md.sh directly, from this worktree, with no
# symlink and no path trickery: the hook's own repo-relative exclusion logic
# (see .claude/scripts/format-md.sh) must hold up against the real path this
# worktree lives at, which is under .claude/worktrees/<type>/<branch> — i.e.
# it already contains "/.claude/" and (this being a docs/* branch) "/docs/"
# as literal path segments. A naive substring match on the absolute path
# would wrongly exclude every file here; that bug is what check 4 guards.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0

cleanup() {
  rm -f ./zz-hook-probe-bad.md ./zz-hook-probe-good.md ./zz-hook-probe-clean.md
  rm -rf ./docs/zz-hook-probe ./.claude/zz-hook-probe
}
trap cleanup EXIT

# 1. ADR-024 violation in a canonical file is surfaced; hook still exits 0.
# The bare path names `web-subscriptions`, which repos.md registers — that is what
# makes it detectable (see _ci/test-single-file.sh).
cat > ./zz-hook-probe-bad.md <<'EOF'
---
type: reference
scope: system-wide
section_path: arc42/§1-introduction
last_updated: 2026-09-24
status: needs-review
tags: [probe]
related_docs: []
---

# Probe

Stack at `web-subscriptions/infra/lib/stacks/web-stack.ts`.
EOF

out=$(echo '{"tool_input":{"file_path":"'"$PWD"'/zz-hook-probe-bad.md"}}' \
      | bash .claude/scripts/format-md.sh 2>&1); rc=$?
if [ "$rc" != 0 ]; then echo "  FAIL hook must exit 0 (got $rc)"; fail=1
else echo "  ok   hook exits 0"; fi
if echo "$out" | grep -q "ADR-024"; then echo "  ok   violation surfaced"
else echo "  FAIL violation not surfaced; output was:"; echo "$out" | sed 's/^/       /'; fail=1; fi

# 2. Clean canonical file: exits 0, no violation marker in the output.
cat > ./zz-hook-probe-good.md <<'EOF'
---
type: reference
scope: system-wide
section_path: arc42/§1-introduction
last_updated: 2026-09-24
status: needs-review
tags: [probe]
related_docs: []
---

# Probe

Stack at `${AVILA_REPOS_ROOT}/web-subscriptions/infra/lib/stacks/web-stack.ts`.
EOF

out=$(echo '{"tool_input":{"file_path":"'"$PWD"'/zz-hook-probe-good.md"}}' \
      | bash .claude/scripts/format-md.sh 2>&1); rc=$?
if [ "$rc" = 0 ] && ! echo "$out" | grep -q "✖"; then echo "  ok   clean file is silent"
else echo "  FAIL clean file produced output or non-zero exit"; echo "$out" | sed 's/^/       /'; fail=1; fi

# 3. Non-canonical areas: exits 0 and produces NO output at all (excluded
# before any processing happens) -- docs/, .claude/, and a non-Markdown file.
mkdir -p ./docs/zz-hook-probe ./.claude/zz-hook-probe
cp ./zz-hook-probe-bad.md ./docs/zz-hook-probe/zz-hook-probe.md
cp ./zz-hook-probe-bad.md ./.claude/zz-hook-probe/zz-hook-probe.md

out=$(echo '{"tool_input":{"file_path":"'"$PWD"'/docs/zz-hook-probe/zz-hook-probe.md"}}' \
      | bash .claude/scripts/format-md.sh 2>&1); rc=$?
if [ "$rc" = 0 ] && [ -z "$out" ]; then echo "  ok   docs/ path excluded, no output"
else echo "  FAIL docs/ path not excluded (exit $rc): $out"; fail=1; fi

out=$(echo '{"tool_input":{"file_path":"'"$PWD"'/.claude/zz-hook-probe/zz-hook-probe.md"}}' \
      | bash .claude/scripts/format-md.sh 2>&1); rc=$?
if [ "$rc" = 0 ] && [ -z "$out" ]; then echo "  ok   .claude/ path excluded, no output"
else echo "  FAIL .claude/ path not excluded (exit $rc): $out"; fail=1; fi

out=$(echo '{"tool_input":{"file_path":"'"$PWD"'/Makefile"}}' \
      | bash .claude/scripts/format-md.sh 2>&1); rc=$?
if [ "$rc" = 0 ] && [ -z "$out" ]; then echo "  ok   non-Markdown path excluded, no output"
else echo "  FAIL non-Markdown path not excluded (exit $rc): $out"; fail=1; fi

# 4. Regression guard for the worktree-path bug: a canonical .md file at the
# repo root must actually be PROCESSED, not skipped by a substring match on
# the absolute path. Reaching Prettier is the observable effect -- feed the
# hook a deliberately badly-formatted file and assert its contents changed.
# If the exclusion regresses to matching on the absolute path, this worktree
# sits under .claude/worktrees/docs/..., every file's path contains
# "/.claude/" and "/docs/", the hook exits early, and the file is untouched.
printf '#   Probe\n\n\n\ntext   here\n' > ./zz-hook-probe-clean.md
before="$(cat ./zz-hook-probe-clean.md)"
echo '{"tool_input":{"file_path":"'"$PWD"'/zz-hook-probe-clean.md"}}' \
  | bash .claude/scripts/format-md.sh >/dev/null 2>&1
after="$(cat ./zz-hook-probe-clean.md)"
if [ "$before" != "$after" ]; then echo "  ok   canonical file reaches Prettier (exclusion did not fire)"
else echo "  FAIL canonical file was NOT reformatted -- exclusion regressed and skipped it"; fail=1; fi

[ "$fail" = 0 ] && echo "ALL PASS" || echo "FAILURES"
exit "$fail"
