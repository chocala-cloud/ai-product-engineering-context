---
type: adr
scope: methodology
section_path: methodology/decisions
last_updated: 2026-09-24
status: proposed
tags:
  [
    multi-tenant,
    tenant,
    per-customer,
    customizations,
    granularity,
    reference,
    methodology,
  ]
related_docs:
  [
    methodology/README.md,
    methodology/ADR-006-writing-conventions.md,
    methodology/ADR-013-content-origin.md,
  ]
---

# ADR-020: Documenting Per-Tenant Customizations

**Status:** Proposed
**Date:** 2026-09-24

## Context

The repository hosts the shared model, but a multi-tenant product accumulates **per-tenant customizations**: a tenant does something differently from the default — a different business rule, a feature toggled on with tenant-specific configuration. Teams need to document these, to implement, evolve, or understand a tenant. (Tenants are the product's customers.)

Three failures must be avoided when documenting them: **duplicating** the feature's explanation in every tenant's doc, **copying live config** that then drifts, and **drowning** the shared repository in per-tenant noise. This ADR defines _how_ a per-tenant customization is documented and _to what detail_, applying the granularity rule (`methodology/ADR-006-writing-conventions.md`), reference-don't-copy (`methodology/ADR-013-content-origin.md`), and BDRs (`methodology/ADR-012-decision-records-architecture-and-business.md`).

## Decision

Per-tenant customizations are documented in a per-tenant area (`tenants/`, one document per tenant, named), following a shared template (`tenants/_template.md`), at the granularity of `methodology/ADR-006-writing-conventions.md`.

**For each customization, the document carries only the non-inferable tenant-specific signal:**

- **What** differs from the default.
- **The rule's intent**, in business terms (for example, "a customer may cancel without penalty within the first 30 days").
- **The contrast** versus the default / other tenants (for example, the default is a simpler rule).
- **Why** → a link to the tenant's **BDR**.
- **Which feature** it rides on → a link to **that feature's own documentation**.

**Reference, never transcribe** (`methodology/ADR-013-content-origin.md`):

- **The feature's mechanics** live in the feature's own doc — the tenant doc **links to it and records only the tenant-specific delta**; it does not re-explain the feature. (This is the anti-stale lever: when the feature changes, you update one feature doc, not every tenant doc that uses it.)
- **The live config** — exact expressions (e.g., rule expressions), toggle states, values — lives in its authoritative source (the configuration repository / system); the tenant doc **points there**. A short representative example is acceptable as signal, but the authoritative config is referenced, not copied. (Here this source is the configuration repository, registered in `repos.md`.)

**Result:** a tenant doc stays small and high-signal — only "what is different and why" — and does not drift, because the feature and the config are referenced, not duplicated.

**Sensitivity is a narrow exception, not the default.** Per-tenant customization docs are fine in the company-wide repository. Only a specific commercially-sensitive detail (and the strategic tenant landscape) goes to the restricted tier (`methodology/ADR-012-decision-records-architecture-and-business.md`, Future Considerations).

## Alternatives Considered

### Alternative A: Document everything per tenant, including the feature and the config

- **Description:** Each tenant doc re-explains the feature and transcribes the tenant's config.
- **Pros:** Self-contained per tenant.
- **Cons:** Duplicates the feature explanation across every tenant; copies config that drifts; drowns the repo in noise.
- **Rejected because:** It triggers all three failures at once.

### Alternative B: No per-tenant docs (rely only on the system/config)

- **Description:** Keep tenant differences only in the config/admin; do not document them.
- **Pros:** No drift; nothing to maintain.
- **Cons:** The _why_ (the decision) and the _contrast_ have no home; you cannot understand or evolve a tenant from intent.
- **Rejected because:** The intent and contrast are exactly the non-inferable signal worth capturing.

### Alternative C: Transcribe the config (expressions/toggles/values) into the tenant doc

- **Description:** Copy the live rule expressions and toggle states into the doc.
- **Pros:** Readable without opening the config repository.
- **Cons:** Two copies guarantee drift; the config repository is the source of truth.
- **Rejected because:** Reference the config source (`methodology/ADR-013-content-origin.md`); a representative example is enough.

## Consequences

### Positive

- Tenant docs are small, high-signal, and do not drift (feature and config are referenced, not copied).
- The _why_ (BDR) and the _contrast_ with the default are captured.
- "Understand or evolve tenant X" resolves to its doc (intent + contrast) plus the linked feature doc and config source.
- A change to a feature or a config value updates one place, not every tenant doc.

### Negative

- Requires discipline to reference rather than copy.
- A tenant doc depends on the feature docs and the config source being linkable.
- A per-tenant template must be maintained.

### Constraints Introduced

- Per-tenant customizations are documented per-tenant via the template, at ADR-006 granularity (non-inferable signal only).
- Feature mechanics are referenced (linked), never duplicated per tenant.
- Live config is referenced to its authoritative source (the config repository), never transcribed.
- Sensitive specifics and the strategic tenant landscape go to the restricted tier (exception, not default).

## References

- `methodology/ADR-006-writing-conventions.md` (granularity / signal over noise) · `methodology/ADR-013-content-origin.md` (reference, don't copy) · `methodology/ADR-012-decision-records-architecture-and-business.md` (BDRs and the restricted-tier exception)
- `tenants/_template.md` (the per-tenant document template)
