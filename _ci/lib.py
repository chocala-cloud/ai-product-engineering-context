"""Shared helpers for the Engineering Context Repository CI validators.

Used by the validation scripts in _ci/ (frontmatter, links, freshness). Kept
dependency-light: PyYAML is imported lazily, only by the frontmatter parser, so
link checking needs no extra install. See .github/workflows/validate.yml for how each runs.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

# Repo root = the parent of this _ci/ directory (robust regardless of CWD).
REPO_ROOT = Path(__file__).resolve().parent.parent

# Directories never scanned for canonical content, from two sources:
#  1. A baseline that holds even without git: `.git`; `docs/` — the momentary
#     working space (ADR-013); `node_modules/`; and `.claude/` — Claude Code
#     tooling (skills/commands), tracked but not engineering-context content
#     (ADR-008/006).
#  2. Everything **git ignores** (honouring .gitignore / .git/info/exclude / the
#     global excludesfile) — so local scratch is never validated, mirroring git's
#     own view of the repository.
_BASE_EXCLUDED_DIRS = {".git", "node_modules", "docs", ".claude", ".superpowers"}


def _git_ignored_top_level():
    """Top-level entry names git ignores (empty if git is unavailable)."""
    try:
        children = "\n".join(p.name for p in REPO_ROOT.iterdir())
    except OSError:
        return set()
    if not children:
        return set()
    try:
        result = subprocess.run(
            ["git", "check-ignore", "--stdin"],
            input=children,
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return set()
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


EXCLUDED_DIRS = _BASE_EXCLUDED_DIRS | _git_ignored_top_level()

# Files exempt from the ADR-006 frontmatter shape: human READMEs and the agent
# entry point / its thin tool-specific pointers (ADR-008, ADR-006), plus SKILL.md,
# which carries the *Agent Skills* frontmatter (`name` + `description`) instead —
# an external open standard this repo adopts wholesale (ADR-009, ADR-025), not a
# document type of its own.
FRONTMATTER_EXEMPT_NAMES = {
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "SKILL.md",
    "CONTRIBUTING.md",
}


def _git_ignored(rel_posix_paths):
    """Return the subset of the given repo-relative POSIX paths that Git ignores.

    Uses `git check-ignore --stdin` so the validators only check files that are
    actually part of the repository — local-only, git-ignored areas (e.g. a
    personal `estudio-adrs/` scratch dir) are skipped, matching what CI sees on a
    committed checkout. Returns an empty set if Git is unavailable or errors, so
    validation still runs (just without the filter)."""
    if not rel_posix_paths:
        return set()
    try:
        result = subprocess.run(
            ["git", "check-ignore", "--stdin"],
            input="\n".join(rel_posix_paths),
            capture_output=True,
            text=True,
            cwd=REPO_ROOT,
            check=False,
        )
    except OSError:
        return set()
    # 0 = at least one path is ignored, 1 = none ignored; anything else = error.
    if result.returncode not in (0, 1):
        return set()
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def iter_markdown_files():
    """Yield every canonical Markdown file under the repo.

    Excludes EXCLUDED_DIRS and any path Git ignores, so local-only scratch areas
    are not validated and the local run matches CI's committed view."""
    candidates = [
        path
        for path in sorted(REPO_ROOT.rglob("*.md"))
        if not any(part in EXCLUDED_DIRS for part in path.relative_to(REPO_ROOT).parts)
    ]
    ignored = _git_ignored([p.relative_to(REPO_ROOT).as_posix() for p in candidates])
    for path in candidates:
        if path.relative_to(REPO_ROOT).as_posix() in ignored:
            continue
        yield path


def files_from_args(argv):
    """Resolve CLI path arguments to canonical Markdown files.

    Returns None when no arguments were given (meaning: full scan). Otherwise
    returns the subset of arguments that are existing `.md` files inside the repo
    and outside EXCLUDED_DIRS — so a PostToolUse hook can pass any edited path and
    get a correct no-op for files this repo does not validate. An empty list is a
    successful no-op, never a full scan."""
    if not argv:
        return None
    selected = []
    for arg in argv:
        path = Path(arg)
        if not path.is_absolute():
            path = REPO_ROOT / path
        try:
            path = path.resolve()
        except OSError:
            continue
        if path.suffix != ".md" or not path.is_file():
            continue
        try:
            rel = path.relative_to(REPO_ROOT)
        except ValueError:
            continue  # outside this repo
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        selected.append(path)
    return selected


def paths_to_check(argv):
    """The Markdown files a validator should check this run.

    Resolves CLI arguments to an explicit selection (see files_from_args) and
    falls back to a full canonical scan when none were given, so every
    validator shares one file-selection policy."""
    selected = files_from_args(argv if argv is not None else sys.argv[1:])
    return iter_markdown_files() if selected is None else selected


def is_template(path: Path) -> bool:
    """Templates (basename starts with '_') carry the canonical frontmatter
    shape but placeholder values (e.g. last_updated: YYYY-MM-DD)."""
    return path.name.startswith("_")


def needs_frontmatter(path: Path) -> bool:
    """Canonical content documents must carry frontmatter; the human READMEs and
    the agent entry/pointer files need not (ADR-006)."""
    return path.name not in FRONTMATTER_EXEMPT_NAMES


def parse_frontmatter(path: Path):
    """Return the YAML frontmatter as a dict, or None if the file has none.

    Frontmatter is a leading block delimited by '---' lines (ADR-006). Raises
    ValueError if the block is malformed (unclosed or not a YAML mapping).
    """
    import yaml  # lazy: only the frontmatter path needs PyYAML

    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return None
    lines = text.splitlines()
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            block = "\n".join(lines[1:i])
            try:
                data = yaml.safe_load(block)
            except yaml.YAMLError as exc:
                raise ValueError(f"invalid YAML frontmatter: {exc}") from exc
            if data is None:
                return {}
            if not isinstance(data, dict):
                raise ValueError("frontmatter is not a YAML mapping")
            return data
    raise ValueError("frontmatter opening '---' has no closing '---'")


def resolve_target(from_file: Path, target: str):
    """Resolve a repo-relative reference, trying file-relative first (GitHub
    render semantics) then repo-root-relative. Returns the resolved Path if it
    exists, else None. The caller strips '#fragment' and skips empty targets.
    """
    candidates = [from_file.parent / target, REPO_ROOT / target.lstrip("/")]
    for candidate in candidates:
        if not candidate.exists():
            continue
        # A target inside an excluded dir (e.g. docs/) is not part of the
        # repository in CI even if it exists locally, so treat it as
        # unresolvable — keeps local `make check` honest against CI.
        try:
            rel_parts = candidate.resolve().relative_to(REPO_ROOT).parts
        except ValueError:
            return candidate  # outside the repo root; leave as-is
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            return None
        return candidate
    return None
