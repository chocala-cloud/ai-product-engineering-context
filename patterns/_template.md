---
type: pattern
scope: system-wide
section_path: arc42/§8-crosscutting
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# Pattern: [Name]

## Summary

One paragraph: what this pattern is and why the system uses it.
Written so an agent can determine whether a new feature should
follow this pattern.

## How It Works Here

Describe the concrete implementation of this pattern in the system's
architecture. Not the textbook definition — the actual application.
Include which services participate and what protocols they use.

## Rules and Conventions

Specific rules that must be followed when implementing features
that touch this pattern:

- "All internal service communication uses gRPC, never REST"
- "JWT must be forwarded on every internal request"

## Exceptions

Known cases where this pattern is intentionally not followed,
and why.

## Related Decisions

- ADR-NNN: [decision that established or modified this pattern]
