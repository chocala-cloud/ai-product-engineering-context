---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: YYYY-MM-DD
status: needs-review
tags: [glossary, ubiquitous-language]
related_docs:
  [glossary/README.md, methodology/ADR-005-glossary-ubiquitous-language.md]
---

# Glossary — <bounded-context>

The Ubiquitous Language of the **<bounded-context>** bounded context (arc42 §12). These
definitions are authoritative _within this context_; the same word may mean something different
in another context — if so, record the collision in the [Context Map](README.md).

## Business overview

A short prose explanation of what this context is _for_ in business terms and how its main
concepts work together — the narrative the term table alone cannot convey (front-loaded,
prose-first — ADR-006). **If the business meaning of something is not clear from the code, ask the
domain owner — do not invent or omit it (ADR-015).**

## Terms (owned by this context)

| Term   | Definition                                                                                                  |
| ------ | ----------------------------------------------------------------------------------------------------------- |
| _Term_ | _One or two sentences, in business terms. Disambiguate explicitly if it collides with another-context use._ |

## Enumerations (controlled vocabularies)

| Enum   | Values                                                                               |
| ------ | ------------------------------------------------------------------------------------ |
| _Enum_ | _`VALUE_A` · `VALUE_B` — the named values that are themselves part of the language._ |

## Lifecycle states (if any)

Define the named states of any lifecycle this context owns (e.g. a subscription's states) and the
transitions between them, so humans and agents share the vocabulary.

## Relationships to other contexts

What this context references but does not own (and what references it) — derived from the code's
inter-module APIs and domain events. Where a local copy is kept, note it is a read **snapshot**,
not the source of truth.

| Concept | Owned by | How this context relates to it |
| ------- | -------- | ------------------------------ |
| _X_     | _ctx_    | _…_                            |
