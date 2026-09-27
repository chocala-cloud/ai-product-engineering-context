#!/usr/bin/env python3
"""Validate repo-relative Markdown links resolve to existing files (ADR-006).

Scans every Markdown file (excluding docs/, node_modules/, .git/) for inline
links of the form [text](target). Ignored: external links (http/https/mailto),
pure anchors (#...), and lines inside fenced code blocks. For repo-relative
targets the '#fragment' is stripped and the file's existence is checked
(file-relative first, then repo-root-relative).

Exit status: 0 = clean, 1 = at least one broken link. Intended to BLOCK on pull requests.
"""
from __future__ import annotations

import re
import sys

from lib import REPO_ROOT, paths_to_check, resolve_target

# [text](target) — target captured up to the first ')' or whitespace.
LINK_RE = re.compile(r"\[[^\]]*\]\(\s*([^)\s]+)[^)]*\)")

EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "tel:")


def iter_links(text):
    """Yield (line_number, target) for each inline link outside code fences."""
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for match in LINK_RE.finditer(line):
            yield lineno, match.group(1)


def check_file(path, errors):
    rel = path.relative_to(REPO_ROOT)
    text = path.read_text(encoding="utf-8")
    for lineno, raw_target in iter_links(text):
        target = raw_target.strip()
        if target.startswith(EXTERNAL_PREFIXES):
            continue
        # Strip a '#fragment'; a pure anchor (same-page) has nothing to resolve.
        target = target.split("#", 1)[0].strip()
        if not target:
            continue
        if resolve_target(path, target) is None:
            errors.append(f"{rel}:{lineno}: broken link -> {raw_target}")


def main(argv=None):
    errors = []
    count = 0
    for path in paths_to_check(argv):
        count += 1
        check_file(path, errors)

    if errors:
        print(f"✖ Link check failed ({len(errors)} broken link(s)):\n")
        for err in errors:
            print(f"  - {err}")
        print(f"\nScanned {count} file(s).")
        return 1

    print(f"✓ All repo-relative links resolve ({count} file(s) scanned).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
