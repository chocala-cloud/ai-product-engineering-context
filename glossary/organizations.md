---
type: reference
scope: system-wide
section_path: arc42/§12-glossary
last_updated: 2026-11-22
status: needs-review
tags:
  [
    glossary,
    ubiquitous-language,
    organizations,
    person,
    identity,
    membership,
    bounded-context,
  ]
related_docs:
  [
    business-decisions/BDR-002-roles-and-paying-entity.md,
    glossary/README.md,
    glossary/shared-kernel.md,
    glossary/subscriptions.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    data-models/person.md,
    data-models/identity.md,
    data-models/organization.md,
    data-models/membership.md,
    data-models/invitation.md,
    methodology/ADR-005-glossary-ubiquitous-language.md,
    methodology/ADR-021-bounded-contexts-vs-repositories.md,
  ]
---

# Glossary — organizations (identity, person, organization, membership)

> `status` is `needs-review`: AI-drafted on 2026-09-28/29 from the author's decisions
> ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)); no code names these terms
> yet. _Identity_, _Registration_ and _Cognito user_ updated on 2026-11-22 from the merged code for AVL-16,
> AVL-21 and AVL-23: the auth component owns the mapping and the derived `personId` replaces the link.
> Awaiting a named human's curation (ADR-015).

The Ubiquitous Language of the **organizations** bounded context (arc42 §12): who the customers are, who
the people are, how they sign in, and who may act where. It is the vocabulary the API authorizers, the
user context, Cedar policies and the services `svc-identity` (built as the auth component of
`cdk-bff-subscriptions`), `svc-person` and `svc-organizations` share.
Authentication itself ("who just proved they are this identity") belongs to Amazon Cognito
([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)); this context starts where Cognito
stops.

## Business overview

The platform sells to companies. A company is an **organization** — the **subscriber** of the platform;
its employees are **members** with a **role**; some companies belong to a **holding** that manages them as
a group. A **person** is one human with their own record in the platform, who signs in through one or more
**identities** (email today; Google, Apple or a phone later) and may be a member of several organizations.
Every organization-scoped request says which organization it acts on, and the platform checks the
membership before doing anything. Platform staff are not members of any customer organization.

## Terms (owned by this context)

| Term                      | Definition                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _Organization_ (org)      | The customer company whose employees use the platform, identified by `orgId`. Every piece of customer data belongs to exactly one organization. In the subscriptions context it is the _subscriber_. **Replaces "tenant"**, which is no longer used for this concept.                                                                                                                                                                                                   |
| _Holding_                 | An organization that groups other organizations (its children). Two levels at most. A holding's members can act in every child according to their membership _scope_. Phase 2.                                                                                                                                                                                                                                                                                          |
| _Person_                  | One human as the domain knows them: `personId`, contact data (email, phone), name and profile, kept in the platform's `persons` table — never in Cognito attributes. Created only when the human provides their mandatory data, never by a login. One person however many identities and organizations. See [`data-models/person.md`](../data-models/person.md).                                                                                                        |
| _Identity_                | The account a person signs in with: one Cognito user, whatever ways it accepts — email or phone (aliases of the user), later Google or Apple linked to it — recorded as its `sub` (`cognito#<poolId>#<sub>`) with its own `identityId`. One per person. Created at registration, already carrying the `personId` its person will have; nothing links them afterwards. The `sub` never leaves this mapping. See [`data-models/identity.md`](../data-models/identity.md). |
| _Cognito user_            | What Cognito holds for one identity: a `sub`, the credentials and the verified email or phone. Not a domain entity; the bare word _user_ is avoided because it means this in Cognito and _person_ in the domain.                                                                                                                                                                                                                                                        |
| _Registration_            | The creation of an identity: a new Cognito user signs in for the first time and the auth component records its `sub`. It creates no person.                                                                                                                                                                                                                                                                                                                             |
| _Member_                  | A person with an active _membership_ in an organization. Not an entity — the noun for the person in that relationship.                                                                                                                                                                                                                                                                                                                                                  |
| _Membership_              | The relationship between a person and an organization: a _role_, a _scope_ and a _status_. The **source of truth** for who may act where — kept by `svc-organizations`, never in Cognito groups or attributes. A person has one membership per organization. See [`data-models/membership.md`](../data-models/membership.md).                                                                                                                                           |
| _Role_                    | What a member may do in the organization, as a coarse label carried in the user context and named by Cedar policies. One per membership: _company admin_, _intranet admin_ or _member_ (decided 2026-10-05, [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)); the creator of an organization is its company admin.                                                                                                                                  |
| _Scope_ (of a membership) | Whether the membership applies to the organization only (`self`) or also to every child of a holding (`descendants`). Meaningful only on a membership in a holding.                                                                                                                                                                                                                                                                                                     |
| _Organization slug_       | The organization's short, URL-safe name (`acme-labs`), chosen when the organization is created, unique across the platform and immutable in v1. What screens, URLs and the `X-Org` header use; the authorizers turn it into `orgId` (decided 2026-11-17, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).                                                                                                                                     |
| _Active organization_     | The organization a given request acts on — named by the client on every organization-scoped request by its _organization slug_ (in `X-Org`, and in the web URL). A property of the request, never of the session or the token.                                                                                                                                                                                                                                          |
| _User context_            | What the authorizers hand to every business Lambda: `{ identityId, personId?, orgId?, orgSlug?, role?, via? }` — the person and organization parts present according to the route's class (identity-only, person-scoped, organization-scoped). The only place a service reads `personId` and `orgId` from ([ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md)).                                                                                       |
| _Via_                     | How the caller's access to the active organization was established: `direct` (own membership), `holding` (inherited from a holding membership with `scope: descendants`) or `platform` (staff acting as the organization).                                                                                                                                                                                                                                              |
| _Invitation_              | A company admin's or intranet admin's offer, sent to an _address_ on a _channel_ (an email today), to join the organization with a given role; valid seven days; accepted by a signed-in person whose verified address matches. Creates a membership, never a person. See [`data-models/invitation.md`](../data-models/invitation.md).                                                                                                                                  |
| _Onboarding_              | The steps a person completes after registration until they act in an organization: their data (person), their company (organization + org-admin membership) or an invitation (membership). Derived from what exists, never stored ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)).                                                                                                                                                                |
| _Company admin_           | The highest role in an organization: everything an intranet admin may, plus the plan, billing, members' roles and appointing other company admins. Received by whoever creates the organization; an organization always keeps at least one ([BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md)).                                                                                                                                                       |
| _Intranet admin_          | The role that runs the product inside the company: invites members, manages the kudos values and settings, moderates comments. Included in the company admin.                                                                                                                                                                                                                                                                                                           |
| _Platform administrator_  | Avila Labs staff. Not a member of any customer organization; acts through a separate back-office and "act as" — explicit, with a stated reason, bounded in time, audited (`via: platform`, `actorId`). Phase 2.                                                                                                                                                                                                                                                         |
| _Act as_                  | The back-office operation by which a platform administrator obtains time-limited access to one organization, recording who and why. Phase 2.                                                                                                                                                                                                                                                                                                                            |
| _Brand_                   | The look and feel of the web (theme, palette, logo). One brand today. Owned by the presentation layer, not by this context — listed only to disambiguate: the web code's design-token pipeline still calls a brand a "tenant" ([`repos/web-subscriptions/patterns/design-tokens-pipeline.md`](../repos/web-subscriptions/patterns/design-tokens-pipeline.md)).                                                                                                          |

## Enumerations (controlled vocabularies)

| Enum                                    | Values                                                                                                                                                                                           |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| _OrganizationType_                      | `company` · `holding`                                                                                                                                                                            |
| _IdentityType_                          | `EMAIL` today; `GOOGLE`, `APPLE`, `PHONE` when offered                                                                                                                                           |
| _MembershipScope_                       | `self` · `descendants`                                                                                                                                                                           |
| _Via_                                   | `direct` · `holding` · `platform`                                                                                                                                                                |
| _Role_                                  | `org_admin` · `member_admin` · `member` (BDR-002)                                                                                                                                                |
| _InvitationChannel_                     | `EMAIL` today; `PHONE`, `LINK` later                                                                                                                                                             |
| _InvitationStatus_                      | `pending` · `accepted` · `expired` · `revoked`                                                                                                                                                   |
| _Status_ (membership, identity, person) | `active` is the only value named; the rest is an open item of ADR-012. An organization has no status: its customer state is its subscription's ([`glossary/subscriptions.md`](subscriptions.md)) |

## Lifecycle states (if any)

An invitation is `pending` from creation, becomes `accepted` when a signed-in person with the invited
address accepts it, `expired` after seven days if untouched, or `revoked` if an administrator withdraws
it. A membership is created `active` by an accepted invitation or by creating an organization (its
company admin); how it is suspended or ended is not yet defined. Lifecycles are described in `data-models/`.

## Relationships to other contexts

| Concept                   | Owned by                                                                               | How this context relates to it                                                                                              |
| ------------------------- | -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| _Cognito user_ (identity) | Amazon Cognito ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)) | Cognito says who authenticated (a `sub`); the auth component maps that `sub` to an identity and its derived `personId`.     |
| _Subscription_, _plan_    | subscriptions ([`glossary/subscriptions.md`](subscriptions.md))                        | The organization is the subscriber; a subscription belongs to one organization (`orgId`). Free tier = no paid subscription. |
| _Brand_                   | presentation (web)                                                                     | Unrelated to organizations today; the web's "tenant" theming is brand, not customer.                                        |
