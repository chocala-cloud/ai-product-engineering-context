---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-09-24
status: needs-review
tags:
  [
    glossary,
    ubiquitous-language,
    ddd,
    bounded-context,
    context-map,
    disambiguation,
  ]
related_docs:
  [
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-021-bounded-contexts-vs-repositories.md,
    glossary/shared-kernel.md,
  ]
---

# Glossary (arc42 §12)

This folder is the authoritative terminology for the system (arc42 §12) — the place where one term has one meaning so that humans and AI assistants stop conflating distinct concepts. It is **split per bounded context**, not held in a single file, because in Domain-Driven Design the Ubiquitous Language is defined _within a bounded context_ and the same word can legitimately mean different things in different contexts ([`methodology/ADR-005-glossary-ubiquitous-language.md`](../methodology/ADR-005-glossary-ubiquitous-language.md)). A single monolithic glossary cannot represent that without choosing a (wrong) winner per term.

## How it is organised

- **[`shared-kernel.md`](shared-kernel.md)** — only terms that are genuinely identical across **all** contexts (e.g. decision-record vocabulary). Keep it small; resist promoting ambiguous terms here. It exists from day one so the split is visible even while the context files are still to come.
- **`<bounded-context>.md`** — one glossary file per bounded context, each an arc42 §12 term/definition table. This _is_ the Ubiquitous Language, scoped where DDD says it lives. Use [`_template.md`](_template.md).
- **This README** — the index and the **Context Map**: it lists the contexts and, crucially, calls out the **homonyms** (terms that mean different things in different contexts), linking to each definition.

A build step may concatenate these into a single rendered "§12 Glossary" page if a single arc42 section view is wanted — physical split, logical section.

## Bounded contexts

A bounded context gets a glossary file **only** if it owns a distinct Ubiquitous Language; a context
may span repositories and a repository may host several contexts. Presentation and infrastructure
repositories (frontends, gateways, BFFs) do **not** get a glossary file — they are documented on the
repository axis ([ADR-021](../methodology/ADR-021-bounded-contexts-vs-repositories.md)). Owners follow
domain accountability ([ADR-014](../methodology/ADR-014-ownership.md)).

| Bounded context | Glossary file                          | Owned by (repository)                                                                                | Owner  |
| --------------- | -------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------ |
| subscriptions   | [`subscriptions.md`](subscriptions.md) | _no backend service yet_ — the vocabulary appears today in `web-subscriptions`' shared types package | _@TBD_ |

Add a row per context as its glossary file lands.

## Context Map — cross-context homonyms

The same word can legitimately mean different things in different contexts; that is expected in DDD, not an error to "unify away". List every such collision here with a link to each context's definition, so a reader (or agent) is never surprised.

This table records **homonyms** only — the same word with a genuinely different meaning per
context. The broader **relationship layer** (a context referencing a concept it does _not_ own) lives
in each context's glossary file under **Relationships to other contexts**, derived from the code's
inter-module APIs and domain events. `confirmed` rows are verified with the domain; `candidate` rows are
flagged from the code and await a domain owner's confirmation.

| Term     | Meaning in context A         | Meaning in context B         | Status      |
| -------- | ---------------------------- | ---------------------------- | ----------- |
| _`Term`_ | _(`ctx-a`) what it means..._ | _(`ctx-b`) what it means..._ | _candidate_ |

_No homonyms recorded yet._

## How to add a term

1. Decide its bounded context. If it is truly identical everywhere, it goes in `shared-kernel.md`; otherwise in that context's file.
2. Add it alphabetically, one or two sentences, term/definition table form.
3. If the same word already exists in another context with a different meaning, add a row to the **Context Map** above.
4. Business terms are defined with domain experts, not invented by engineers alone.
