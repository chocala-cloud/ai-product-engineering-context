---
type: tenant
scope: tenant:<code>
section_path: tenants
last_updated: YYYY-MM-DD
status: needs-review
tags: [tenant, <code>]
related_docs: []
---

# Tenant: <Name> (<ACRONYM>)

## Overview

One paragraph: who this tenant is and, at a high level, their architecture-adoption maturity (legacy / partial / new). Keep commercially-sensitive detail out — reference the restricted tier if needed.

## Customizations

One subsection per tenant-specific customization — what this tenant does differently from the default. Record only the non-inferable signal; reference the feature and the config rather than copying them.

### <Customization name>

- **What:** what differs for this tenant.
- **Intent (rule):** the rule in business terms — e.g., "a beneficiary may be deleted once the first commitment date expires."
- **Contrast:** how it differs from the default / other tenants — e.g., the default uses a simpler rule.
- **Feature:** the feature this rides on → link to its documentation. Do **not** re-explain the feature here.
- **Why:** → link to the BDR behind this customization.
- **Config (authoritative):** referenced in the configuration repository (registered in `repos.md`, cited by its env-anchored path) — **not transcribed here**. A short representative example of the rule is acceptable; the exact expression / toggle state / values live in that repository.

## References

- Features customized (links) · BDRs (links) · config location in the configuration repository
