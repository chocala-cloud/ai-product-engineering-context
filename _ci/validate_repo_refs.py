#!/usr/bin/env python3
"""Enforce env-anchored cross-repo references (methodology/ADR-024).

A reference to a path inside a *source repository* must be written as
`${AVILA_REPOS_ROOT}/<repo>/<path-in-repo>`. The layout is FLAT: the GitHub
organization has no nested groups, so `<repo>` is the repository name exactly as
`repos.md` registers it (e.g. `web-subscriptions`, `cdk-platform-infra`). Bare relative
code paths (e.g. `web-subscriptions/infra/lib/stacks/web-stack.ts`, or an in-repo `src/...`)
are FORBIDDEN: they assume a particular local layout and are not resolvable.

This checker scans every canonical Markdown doc and flags, inside inline code
spans (`...`) and Markdown link targets `](...)`, any path that starts with a
registered repository name + a deeper segment and is NOT prefixed by
`${AVILA_REPOS_ROOT}/`, plus any bare token that starts with a well-known in-repo
directory (`src/`, `app/`, `.github/`, ...). Fenced code blocks (command examples)
and context-repo-internal `.md` links are not affected.

The set of repository names is read from `repos.md` — the registry ADR-024 names
as authoritative — so registering a repo there is what makes its bare paths
detectable. Every repository is a level-3 heading holding exactly one inline code
span: ### `<repo>`.

Second pass: when `AVILA_REPOS_ROOT` is exported, every `${AVILA_REPOS_ROOT}/...`
reference is resolved on disk and a non-existent target is an error. When the env
is unset, resolution is skipped (the convention check still runs) and a notice is
printed — `make require-env` is the consumption-time gate that demands the env.

Exit status: 0 = clean, 1 = at least one violation. Intended to BLOCK on pull requests.
"""
from __future__ import annotations

import os
import re
import sys

from lib import REPO_ROOT, paths_to_check

ENV = "AVILA_REPOS_ROOT"
ENV_PREFIX = "${" + ENV + "}/"

REGISTRY = REPO_ROOT / "repos.md"
# One registered repository per level-3 heading: ### `<repo>`
REGISTRY_HEADING_RE = re.compile(r"^###\s+`([A-Za-z0-9._-]+)`\s*$", re.M)

# Inline code spans and Markdown link targets (the only places real path
# references should appear).
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_TARGET_RE = re.compile(r"\]\(\s*([^)\s]+)")
# An env-anchored reference, for the resolution pass.
ENV_REF_RE = re.compile(r"\$\{" + ENV + r"\}/([A-Za-z0-9._/-]+)")


def _registered_repos():
    """Repository names registered in repos.md (empty set if none / no file)."""
    if not REGISTRY.is_file():
        return set()
    return set(REGISTRY_HEADING_RE.findall(REGISTRY.read_text(encoding="utf-8")))


def _repo_path_re(repos):
    """A path into a registered repo: <repo>/<at least one more segment>, or None
    when nothing is registered (the cross-repo bare-path check is then skipped)."""
    if not repos:
        return None
    alternation = "|".join(re.escape(name) for name in sorted(repos, key=len, reverse=True))
    return re.compile(r"(?:" + alternation + r")/[A-Za-z0-9._/-]+")


def _iter_reference_strings(text):
    """Yield (line_number, captured_string) for inline code + link targets,
    skipping fenced code blocks (``` / ~~~)."""
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in CODE_SPAN_RE.finditer(line):
            yield lineno, m.group(1)
        for m in LINK_TARGET_RE.finditer(line):
            yield lineno, m.group(1)


# Registry / remote-URL references (Docker images, GHCR, ECR, any URL) are not
# checkout paths and are never flagged.
_REGISTRY_MARKERS = ("://", "github.com", "ghcr.io", ":443", "dkr.ecr", "amazonaws.com")

# High-signal in-repo directory prefixes: an inline-code token that *is* such a
# path (e.g. `src/index.ts`, `apps/web/package.json`) is a bare in-repo
# reference and must be env-anchored. Shell commands (`python scripts/x`,
# `./scripts/x`) and HTTP endpoints (`/api/...`) don't start with these, so they
# are not flagged. Kept generic on purpose — stack-specific folders belong to the
# registered repos, whose names the cross-repo check already covers. `.github/`
# is deliberately absent: methodology docs name conventional files there
# (`.github/copilot-instructions.md`, `.github/CODEOWNERS`) as *file names*, not
# as references into a checkout, and flagging them is noise.
_IN_REPO_PREFIXES = (
    "app/", "apps/", "packages/", "src/", "lib/", "scripts/",
    ".claude/", "infra/", "terraform/",
)


def _find_relative_violations(captured, repo_path_re):
    """Return the offending path if `captured` is/contains a source-repo path not
    prefixed by the env. Skipped: registry / remote-URL references, anything
    already env-anchored, and paths that resolve inside *this* (context) repo —
    those are legitimate ADR-006 relative links validated by check_links."""
    if any(marker in captured for marker in _REGISTRY_MARKERS):
        return None
    stripped = captured.strip()
    if stripped.startswith(ENV_PREFIX):
        return None
    # Context-repo-internal path (resolves under this repo) → not a source-repo
    # reference; it is a normal repo-relative path validated by check_links.
    try:
        if (REPO_ROOT / stripped.split("#", 1)[0]).exists():
            return None
    except (OSError, ValueError):
        pass
    # (1) bare in-repo path token (e.g. `src/index.ts`, `.github/workflows/x.yml`).
    if stripped.startswith(_IN_REPO_PREFIXES):
        return stripped
    # (2) bare cross-repo path (e.g. `<registered-repo>/<more>`). Only a match
    # that *starts* a path counts: a registered name preceded by '/' sits inside
    # a longer path (env-anchored, or itself judged by its own start), and a
    # name preceded by a word character is a different identifier.
    if repo_path_re is not None:
        for m in repo_path_re.finditer(captured):
            start = m.start()
            if start > 0 and captured[start - 1] not in " \t([\"'":
                continue
            return m.group(0)
    return None


def main(argv=None):
    repos = _registered_repos()
    repo_path_re = _repo_path_re(repos)

    errors = []
    env_refs = []  # (rel, lineno, path) for the resolution pass
    count = 0
    for path in paths_to_check(argv):
        count += 1
        rel = path.relative_to(REPO_ROOT)
        text = path.read_text(encoding="utf-8")
        for lineno, captured in _iter_reference_strings(text):
            bad = _find_relative_violations(captured, repo_path_re)
            if bad:
                errors.append(
                    f"{rel}:{lineno}: relative code reference '{bad}' — "
                    f"use '{ENV_PREFIX}{bad}' (ADR-024)"
                )
            for m in ENV_REF_RE.finditer(captured):
                env_refs.append((rel, lineno, m.group(1)))

    repos_root = os.environ.get(ENV)
    if repos_root:
        for rel, lineno, sub in env_refs:
            target = os.path.join(repos_root, sub)
            if not os.path.exists(target):
                errors.append(
                    f"{rel}:{lineno}: {ENV_PREFIX}{sub} does not resolve under "
                    f"{ENV}={repos_root}"
                )

    if errors:
        print(f"✖ Repo-reference check failed ({len(errors)} issue(s)):\n")
        for err in errors:
            print(f"  - {err}")
        print(f"\nScanned {count} file(s).")
        return 1

    registry_note = (
        f"{len(repos)} repo(s) registered in repos.md"
        if repos
        else "no repos registered in repos.md — cross-repo bare-path check skipped"
    )
    env_note = (
        f"resolved against {ENV}={repos_root}"
        if repos_root
        else f"{ENV} unset — resolution skipped; convention check only"
    )
    print(
        f"✓ All code references are env-anchored ({registry_note}; {env_note}). "
        f"Scanned {count} file(s)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
