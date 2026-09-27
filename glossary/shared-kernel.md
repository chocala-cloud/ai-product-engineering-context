---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-09-24
status: needs-review
tags: [glossary, ubiquitous-language, shared-kernel]
related_docs:
  [glossary/README.md, methodology/ADR-005-glossary-ubiquitous-language.md]
---

# Glossary — shared kernel

The **shared kernel** of the Ubiquitous Language (arc42 §12): the few terms whose meaning is genuinely
identical across **every** bounded context. A term lives here only when no context would define it
differently — decision-record vocabulary (ADR, BDR), the repository's own document types, and the like.
Anything a context could reasonably read another way belongs in that context's file, with the collision
recorded in the [Context Map](README.md) ([ADR-005](../methodology/ADR-005-glossary-ubiquitous-language.md)).

Keep it small. The failure mode this file guards against is a term promoted here for convenience that
later turns out to be a homonym — at which point every context that trusted it is wrong at once.

## Terms (identical in every context)

| Term   | Definition                                                                                                                                                      |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _Term_ | _One or two sentences, in business terms. Before adding a row, confirm with each context's owner that the meaning does not shift — otherwise it is not kernel._ |

## What does not belong here

- A term with a lifecycle or states of its own — that is a bounded context's vocabulary.
- A term that means the same thing in **most** contexts. "Most" is a homonym waiting to be found; record the outlier in the Context Map instead.
- Behaviour, mechanics or relationships — vocabulary only ([ADR-021](../methodology/ADR-021-bounded-contexts-vs-repositories.md)).
