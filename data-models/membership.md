---
type: data-model
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-10-18
status: needs-review
tags:
  [data-model, membership, member, role, scope, organizations, authorization]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    data-models/README.md,
    data-models/person.md,
    data-models/organization.md,
    data-models/invitation.md,
    glossary/organizations.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    flows/onboarding.md,
    patterns/dynamodb-table-per-entity.md,
  ]
---

# Data Model: Membership

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from
> [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md); the name was confirmed by the
> author on 2026-09-29 (_membership_ for the relationship, _member_ for the person in it). No code exists
> yet. Awaiting a named human's curation (ADR-015).

## Business Definition

The relationship between a person and an organization that lets the person act in it: with which role,
over which scope (the organization alone, or every child of a holding), and whether it is in force. It is
the **source of truth** the API authorizers check on every organization-scoped request — nothing in
Cognito (groups, attributes, tokens) decides where a person may act. A person has one membership per
organization and may have several memberships. The creator of an organization holds its first membership
(`org_admin`); every other membership is created by accepting an invitation.

## Key Fields

| Field                    | Business Meaning                                                               | Constraints                                                                   |
| ------------------------ | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `personId`               | The person                                                                     | Required                                                                      |
| `orgId`                  | The organization the membership is in                                          | Required; one membership per (`personId`, `orgId`)                            |
| `role`                   | What the member may do, as a coarse label Cedar policies name                  | Required; `org_admin` · `member_admin` · `member` (BDR-002)                   |
| `scope`                  | `self`: this organization only; `descendants`: also every child of the holding | Required; `descendants` is meaningful only when the organization is a holding |
| `status`                 | Whether the membership is in force                                             | `active` is the only value named                                              |
| `createdAt`, `updatedAt` | When it was granted and last changed                                           | `YYYY-MM-DDTHH:mm:ss.sssZ`                                                    |

## State Lifecycle

Created `active` by creating an organization (as `org_admin`) or by accepting an invitation. Suspension,
role change and removal exist as needs but their states and who may perform them are not decided.

## Business Rules

- **Direct beats inherited.** A membership in a child organization governs in that child even when the
  person also holds a holding membership with `scope: descendants`.
- The role inherited from a holding is the same in every child.
- `org_admin` includes every permission of `member_admin`; only an `org_admin` changes roles.
- An organization always keeps at least one `org_admin`: revoking or removing one is conditioned on
  the organization's `orgAdminCount`, updated in the same transaction ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 14).
- Checked on **every organization-scoped request** by the authorizers; revocation takes effect within
  their cache TTL (about five minutes).
- Platform staff never hold memberships in customer organizations.
- Created only by `svc-organizations`, always together with the record that justifies it (the
  organization, or the accepted invitation), in one transaction.

## Relationships

| Related Entity | Relationship | Business Meaning                                  |
| -------------- | ------------ | ------------------------------------------------- |
| Person         | belongs to   | The person the membership is granted to           |
| Organization   | belongs to   | The organization (or holding) it grants access to |
| Invitation     | created by   | The accepted invitation that created it, if any   |

## Where It Lives

Owned by `svc-organizations` (its own stack in the domain-services repository `cdk-svc-core-subscriptions`, not yet created), in the DynamoDB table
`memberships` (partition key `personId`, sort key `orgId` — a person's memberships in one partition; GSI
`byOrg` for the members of an organization), following
[`patterns/dynamodb-table-per-entity.md`](../patterns/dynamodb-table-per-entity.md). Read by both API
authorizers with read-only grants (table ARN from SSM); written only by `svc-organizations`.
