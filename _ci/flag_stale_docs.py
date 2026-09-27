#!/usr/bin/env python3
"""Freshness backstop (methodology/ADR-016): flag docs older than 90 days.

Scans canonical content documents and reports any whose `last_updated` is more
than STALE_DAYS old. WARN-ONLY by design — run as a scheduled, continue-on-error
job; the output is surfaced to the owners in Slack #engineering for collective
triage (ADR-016). It does not block any pipeline.

Exit status: 0 = nothing stale, 1 = at least one stale doc (shown as a warning).
"""
from __future__ import annotations

import datetime as dt
import sys

from lib import (
    REPO_ROOT,
    iter_markdown_files,
    needs_frontmatter,
    is_template,
    parse_frontmatter,
)

STALE_DAYS = 90


def main():
    today = dt.date.today()
    stale = []

    for path in iter_markdown_files():
        if not needs_frontmatter(path) or is_template(path):
            continue
        try:
            fm = parse_frontmatter(path)
        except ValueError:
            continue  # malformed frontmatter is the frontmatter job's concern
        if not fm:
            continue
        last_updated = fm.get("last_updated")
        if isinstance(last_updated, dt.date):
            age = (today - last_updated).days
            if age > STALE_DAYS:
                stale.append((path.relative_to(REPO_ROOT), age))

    if stale:
        print(f"⚠ {len(stale)} document(s) exceed {STALE_DAYS} days since last_updated:\n")
        for rel, age in sorted(stale, key=lambda item: -item[1]):
            print(f"  - {rel} ({age} days)")
        print("\nSurface these in #engineering for owner triage (ADR-016).")
        return 1

    print(f"✓ No document exceeds {STALE_DAYS} days since last_updated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
