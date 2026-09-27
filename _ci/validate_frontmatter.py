#!/usr/bin/env python3
"""Validate YAML frontmatter on every canonical document (methodology/ADR-006).

For each content document this checks:
  - frontmatter is present and well-formed
  - all required keys exist
  - type / scope / status hold an allowed value
  - last_updated is a real ISO date (YYYY-MM-DD)
  - tags and related_docs are lists
  - related_docs entries resolve to files that exist

Templates (_*.md) are checked for KEY PRESENCE only — their values are
placeholders (e.g. last_updated: YYYY-MM-DD) by design.

Exit status: 0 = clean, 1 = at least one error. Intended to BLOCK on pull requests.
"""
from __future__ import annotations

import datetime as dt
import sys

from lib import (
    REPO_ROOT,
    needs_frontmatter,
    is_template,
    parse_frontmatter,
    paths_to_check,
    resolve_target,
)

REQUIRED_KEYS = [
    "type",
    "scope",
    "section_path",
    "last_updated",
    "status",
    "tags",
    "related_docs",
]

ALLOWED_TYPES = {
    "adr",
    "bdr",
    "flow",
    "data-model",
    "pattern",
    "integration",
    "infrastructure",
    "tenant",
    "corpus",
    "reference",
}

# scope is system-wide | repo:<service> | tenant:<code> | business | methodology
# (ADR-006/AGENTS.md). The two parametric forms name a member of an axis: a
# repository, or a tenant. A tenant code is ALWAYS lowercase in documents, even
# where some system (a billing external key, an env var) spells it upper — one
# spelling here keeps `scope: tenant:acme` greppable. Enforced, not requested.
ALLOWED_SCOPES = {"system-wide", "business", "methodology"}

# Decisions (ADR/BDR) use the proposal lifecycle; other docs use the current set.
ALLOWED_STATUS_DECISION = {"proposed", "accepted", "deprecated", "rejected"}
ALLOWED_STATUS_DOC = {"current", "deprecated", "needs-review"}

LIST_KEYS = {"tags", "related_docs"}


def _valid_tenant_scope(scope: str) -> bool:
    """A tenant scope is 'tenant:<code>' with a non-empty, lowercase code."""
    if not scope.startswith("tenant:"):
        return False
    code = scope[len("tenant:") :]
    return bool(code) and code == code.lower()


def check_file(path, errors):
    rel = path.relative_to(REPO_ROOT)
    try:
        fm = parse_frontmatter(path)
    except ValueError as exc:
        errors.append(f"{rel}: {exc}")
        return
    if fm is None:
        errors.append(f"{rel}: missing YAML frontmatter (ADR-006 requires it)")
        return

    # 1) required keys present
    missing = [k for k in REQUIRED_KEYS if k not in fm]
    if missing:
        errors.append(f"{rel}: missing frontmatter keys: {', '.join(missing)}")

    # 2) list-typed keys are lists
    for key in LIST_KEYS:
        if key in fm and not isinstance(fm[key], list):
            errors.append(f"{rel}: '{key}' must be a list")

    # Templates carry placeholder values — stop after the structural checks.
    if is_template(path):
        return

    # 3) type enum
    if fm.get("type") not in ALLOWED_TYPES:
        errors.append(f"{rel}: type '{fm.get('type')}' not in {sorted(ALLOWED_TYPES)}")

    # 4) scope enum (repo:<service> and tenant:<code> are parametric)
    scope = str(fm.get("scope", ""))
    if not (
        scope in ALLOWED_SCOPES
        or scope.startswith("repo:")
        or _valid_tenant_scope(scope)
    ):
        errors.append(
            f"{rel}: scope '{scope}' not allowed "
            f"(expected one of {sorted(ALLOWED_SCOPES)}, 'repo:<service>' "
            f"or 'tenant:<code>' with a lowercase code)"
        )

    # 5) status enum (depends on type)
    status = str(fm.get("status", ""))
    is_decision = fm.get("type") in {"adr", "bdr"}
    allowed = ALLOWED_STATUS_DECISION if is_decision else ALLOWED_STATUS_DOC
    if not (status in allowed or status.startswith("superseded-by:")):
        errors.append(
            f"{rel}: status '{status}' not allowed "
            f"(expected one of {sorted(allowed)} or 'superseded-by:<id>')"
        )

    # 6) last_updated is a real date (PyYAML parses YYYY-MM-DD into a date)
    last_updated = fm.get("last_updated")
    if not isinstance(last_updated, dt.date):
        errors.append(
            f"{rel}: last_updated '{last_updated}' is not a valid YYYY-MM-DD date"
        )

    # 7) related_docs entries resolve to existing files
    for ref in fm.get("related_docs", []) or []:
        if isinstance(ref, str) and resolve_target(path, ref) is None:
            errors.append(f"{rel}: related_docs entry does not resolve: {ref}")


def main(argv=None):
    errors = []
    count = 0
    for path in paths_to_check(argv):
        if not needs_frontmatter(path):
            continue
        count += 1
        check_file(path, errors)

    if errors:
        print(f"✖ Frontmatter validation failed ({len(errors)} issue(s)):\n")
        for err in errors:
            print(f"  - {err}")
        print(f"\nChecked {count} document(s).")
        return 1

    print(f"✓ Frontmatter valid across {count} document(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
