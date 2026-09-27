# Framework Router

This repository is operated through four procedures, not improvised. Canonical source:
`skills/README.md`. The decision behind it: `methodology/ADR-025-operating-framework.md`.
This file is a thin pointer, never a forked copy (ADR-008).

## Pick the verb, then invoke the skill

| Intent                                        | Skill              |
| --------------------------------------------- | ------------------ |
| Understand how something works                | `ctx-understand`   |
| Check an idea against what is already decided | `ctx-understand`   |
| Plan a feature across repositories            | `ctx-plan-feature` |
| Write, edit or curate a document here         | `ctx-document`     |
| Update this repo after shipping a ticket      | `ctx-backfill`     |

All four skills are implemented; their contracts are in ADR-025.

## The floor — true even if you skip the skill

1. **Editing any document?** Invoke `ctx-document`. Do not improvise the conventions.
2. **Cross-repo paths** are `${AVILA_REPOS_ROOT}/<repo>/<path>` — concrete, no globs, no
   placeholders, resolving on disk (ADR-024). Never a bare relative or local-absolute path.
3. **Reference, never copy** — link the live source; never paste code, spec or config bodies into a
   document (ADR-013). No validator can catch this one, which is why it is here.
4. **`make check` green before you call anything done.** Not from memory — run it.

Depth lives in the skills, loaded on demand. That is deliberate: this file is in every session,
so it stays short (ADR-009).
