---
type: reference
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# System View: [Context | Container] — [Title]

## Summary

One paragraph, front-loaded: which C4 level this view is (Context or Container),
what part of the system it covers, and why it matters. State the **as-of** scope —
what is current versus target.

## Components

The actors/containers in this view, one row each. Keep it at Container altitude;
per-module internals belong to `repos/<service>/CONTEXT.md` and `data-models/`.

| Component | Responsibility | Repo / where it lives |
| --------- | -------------- | --------------------- |
|           |                |                       |

## How They Communicate

Prose first ([ADR-006](../methodology/ADR-006-writing-conventions.md)): describe each
connection — who calls whom, the protocol (HTTP REST / event / in-process), and what
is exchanged at the business level. Reference contracts, never copy them
([ADR-013](../methodology/ADR-013-content-origin.md)); link [`repos.md`](../repos.md)
for the authoritative contract.

## Diagram

A draw.io SVG with the diagram embedded, saved next to this file as `<this-file>.drawio.svg`
([ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md)). Link it with alt text that says what it
shows:

```markdown
![<View>: <what it shows>](<this-file>.drawio.svg)
```

## Current vs Target

Call out explicitly what is implemented today versus planned, so the view never
presents target-state as if it were reality.

## Related Decisions

- ADR-NNN: [decision that shaped this view]
