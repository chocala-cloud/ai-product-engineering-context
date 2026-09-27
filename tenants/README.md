# Tenants

This folder holds **per-tenant customization documentation** — one document per tenant (named). It is established and governed by [`methodology/ADR-020`](../methodology/ADR-020-tenant-customizations.md). Tenants are the product's customers: the organizations served by the platform, each of which may run a variant of the default behaviour.

A tenant document captures **only the non-inferable, tenant-specific signal** — what this tenant does differently from the default, and why — following [`tenants/_template.md`](_template.md). It does **not** re-explain features and does **not** transcribe config.

> **Onboarding vs customization:** the **infrastructure procedure** for standing up a new tenant (identity realm or issuer, data partition, per-repo secrets) belongs in [`infrastructure/`](../infrastructure/README.md), one runbook per procedure. This folder documents a tenant's business _customizations_, not the provisioning steps.

## What goes here vs what is referenced

- **Here (signal):** for each customization — _what_ differs, the _rule's intent_ in business terms, the _contrast_ vs the default/other tenants, the _why_ (link to the BDR), and _which feature_ it rides on (link to the feature's doc).
- **Referenced, never copied:**
  - **The feature's mechanics** → the feature's own documentation (link it; the tenant doc records only the delta). When the feature changes, one feature doc is updated, not every tenant doc.
  - **The live config** — exact expressions, toggle states, values → the **configuration repository**, registered in [`repos.md`](../repos.md) and referenced by its env-anchored path ([ADR-024](../methodology/ADR-024-env-anchored-repo-references.md)). A short representative example is fine; the authoritative values live in that repository.

This keeps tenant docs small, high-signal, and drift-free (see [`methodology/ADR-006`](../methodology/ADR-006-writing-conventions.md) granularity and [`methodology/ADR-013`](../methodology/ADR-013-content-origin.md) reference-don't-copy).

## Naming

`scope: tenant:<code>` uses the tenant's **lowercase** code — e.g. `acme` — matching the application
configuration. Some systems may spell the same tenant in upper case (an external billing key, an
environment variable), but **documents here always use lowercase**, so that `scope: tenant:acme` finds
every document about that tenant in one grep. The frontmatter validator enforces it.

## Sensitivity

Per-tenant customization docs are fine here. Only a specific commercially-sensitive detail (or the strategic tenant landscape — which tenants are modernized, leaving, etc.) goes to the restricted tier (see _Future Considerations_ in [`methodology/ADR-012`](../methodology/ADR-012-decision-records-architecture-and-business.md)).

## Index

_No tenants documented yet. Start from [`_template.md`](_template.md)._
