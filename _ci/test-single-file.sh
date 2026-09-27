#!/usr/bin/env bash
# Behavioural test for the validators' optional path argument (no pytest: this
# repo's CI installs only PyYAML, so tests stay dependency-free).
#
# The cross-repo probes rely on `web-subscriptions` being registered in repos.md
# (### `web-subscriptions`): validate_repo_refs.py derives the set of repository names
# it can detect from that registry (ADR-024), so an unregistered name is not a
# detectable bare path. If that heading is ever removed, "single bad file -> 1"
# fails — that is the test doing its job, not a reason to weaken it.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0

# zz-probe-bad.md is a deliberate ADR-024 violation at the repo root. If an
# interrupt left it behind it would break `make check` and could be swept into a
# `git add -A`, so cleanup runs on every exit path, not just the happy one.
vout="$(mktemp)"
cleanup() { rm -rf ./zz-probe-bad.md ./zz-probe-good.md ./zz-probe-inrepo.md ./zz-probe-scope.md .claude/zz-probe docs/zz-probe "$vout"; }
trap cleanup EXIT

check() { # check <label> <expected-exit> <command...>
  local label="$1" want="$2"; shift 2
  "$@" >"$vout" 2>&1; local got=$?
  if [ "$got" = "$want" ]; then echo "  ok   $label"; else
    echo "  FAIL $label (exit $got, wanted $want)"; sed 's/^/       /' "$vout"; fail=1
  fi
}

# Bare cross-repo path: a registered repo name + a deeper segment, no env anchor.
cat > ./zz-probe-bad.md <<'EOF'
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

# The same reference, env-anchored — the only accepted form (flat layout).
cat > ./zz-probe-good.md <<'EOF'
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

# Bare in-repo token: a well-known source folder with no repo and no env anchor.
# Detected by prefix, independently of the registry.
cat > ./zz-probe-inrepo.md <<'EOF'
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

Entry point at `src/index.ts`.
EOF

echo "validate_repo_refs.py"
check "single bad file -> 1"        1 python3 _ci/validate_repo_refs.py zz-probe-bad.md
check "bare in-repo prefix -> 1"    1 python3 _ci/validate_repo_refs.py zz-probe-inrepo.md
check "single good file -> 0"      0 python3 _ci/validate_repo_refs.py zz-probe-good.md
check "non-md arg -> 0 (no-op)"    0 python3 _ci/validate_repo_refs.py Makefile
check "missing file -> 0 (no-op)"  0 python3 _ci/validate_repo_refs.py does-not-exist.md

# Exclusion checks must be able to FAIL if EXCLUDED_DIRS regresses, so the probe
# placed inside each excluded dir carries a real ADR-024 violation. Asserting
# exit 0 against a violation-free file would pass either way.
#
# Dropping ".claude" from lib._BASE_EXCLUDED_DIRS makes the .claude check fail, as
# intended. The docs check cannot fail the same way — EXCLUDED_DIRS unions the base
# set with git-ignored top-level entries, and docs/ is git-ignored, so it stays
# excluded by a second, independent route. That redundancy is the implementation's,
# not a weakness of this check; leave both here.
mkdir -p .claude/zz-probe docs/zz-probe
cp ./zz-probe-bad.md .claude/zz-probe/zz-probe.md
cp ./zz-probe-bad.md docs/zz-probe/zz-probe.md
check "excluded .claude/ arg -> 0" 0 python3 _ci/validate_repo_refs.py .claude/zz-probe/zz-probe.md
check "excluded docs/ arg -> 0"    0 python3 _ci/validate_repo_refs.py docs/zz-probe/zz-probe.md

echo "check_links.py"
check "single good file -> 0"      0 python3 _ci/check_links.py zz-probe-good.md
echo "validate_frontmatter.py"
check "single good file -> 0"      0 python3 _ci/validate_frontmatter.py zz-probe-good.md

# The parametric scopes must be accepted by exact prefix, not by "has a colon".
# The reject case is what makes the accept case meaningful: without it, a check
# that allowed any prefix would still pass.
write_scope_probe() { # write_scope_probe <scope>
  cat > ./zz-probe-scope.md <<EOF
---
type: tenant
scope: $1
section_path: tenants
last_updated: 2026-09-24
status: needs-review
tags: [probe]
related_docs: []
---

# Probe
EOF
}
write_scope_probe "tenant:acme"
check "scope tenant:<code> -> 0"   0 python3 _ci/validate_frontmatter.py zz-probe-scope.md
write_scope_probe "tenantx:acme"
check "bogus scope prefix -> 1"    1 python3 _ci/validate_frontmatter.py zz-probe-scope.md
write_scope_probe "tenant:ACME"
check "uppercase tenant code -> 1" 1 python3 _ci/validate_frontmatter.py zz-probe-scope.md
write_scope_probe "tenant:"
check "empty tenant code -> 1"     1 python3 _ci/validate_frontmatter.py zz-probe-scope.md
rm -f ./zz-probe-scope.md

# Probes must be gone before the full-scan case: zz-probe-bad.md and
# zz-probe-inrepo.md are deliberate ADR-024 violations and would (correctly) fail
# a whole-repo scan.
rm -rf ./zz-probe-bad.md ./zz-probe-good.md ./zz-probe-inrepo.md .claude/zz-probe docs/zz-probe

echo "full scan still works (no args)"
check "repo_refs full scan -> 0"   0 env -u AVILA_REPOS_ROOT python3 _ci/validate_repo_refs.py

[ "$fail" = 0 ] && echo "ALL PASS" || echo "FAILURES"
exit "$fail"
