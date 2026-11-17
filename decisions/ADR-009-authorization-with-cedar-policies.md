---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-11-17
status: proposed
authors: []
tags:
  [
    authorization,
    cedar,
    policies,
    permissions,
    user-context,
    lambda,
    organizations,
  ]
related_docs:
  [
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    architecture/system-landscape.md,
    glossary/organizations.md,
    glossary/subscriptions.md,
    risks/aws-pipeline-never-executed.md,
  ]
---

# ADR-009: Authorise every business request with Cedar policies evaluated against the user context built by the API authorizers

**Status:** Proposed
**Date:** 2026-09-24
**Authors:** _to be named before acceptance_
**Supersedes:** —

> AI-drafted on 2026-09-24 from the architecture views the author supplied that day (full view, flows,
> ownership table). A named human must own this record — verify every claim and fill **Authors** —
> before it is accepted (ADR-015).

## Overview

Authentication and authorisation are split. The API authorizers — the session authorizer for the web,
the JWT authorizer for the public entry — establish **who** is calling and hand every business Lambda one
**user context** of the same shape. **What** that caller may do is decided by **Cedar policies evaluated
in-process by the Cedar library** embedded in each business Lambda: the Lambda asks Cedar whether this
principal may perform this action on this resource, and acts on the answer. Permissions are declared as
policies owned by the backend-services repository, not encoded in Lambda code and not derived from Cognito
groups alone; the organization every policy compares is resolved by the authorizers and arrives in the
context ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)).

## Motivation / Context

The views the author supplied on 2026-09-24 place a "Cedar · permisos" box beside the business Lambdas
and route both HTTP APIs into the Lambdas through a "context". That expresses two choices worth
recording: the business tier receives an already-authenticated principal (it never parses cookies,
sessions or tokens — [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)), and permission logic
is **declarative and separate from code**. Without this, each Lambda would grow its own `if` chains,
the web and public-entry paths would drift, and a platform serving many organizations would have no single
place to state which organization's data a principal may touch.

Nothing of this exists as code on 2026-09-28; the views state the shape, the author fixed the mechanism on
2026-09-24 — the Cedar library inside the Lambdas, and the organization resolved by the authorizers — and
the context's fields on 2026-09-28 ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)).

## Decision

1. **Authentication produces a user context.** The session authorizer (web,
   [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)) and the JWT authorizer of the public entry
   ([ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md)) both emit the **same context shape**:
   `{ identityId, personId?, orgId?, orgSlug?, role?, via? }`, fixed by [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — a
   shared contract, not something each authorizer improvises.
2. **Every business Lambda authorises with Cedar** before acting: the principal from the context, the
   action the route represents, and the resource the request targets are evaluated against the
   policies; a `deny` is returned before any data is read or written.
3. **Evaluation is in-process, with the Cedar library.** Each business Lambda embeds the Cedar library
   and evaluates the policies it ships with; there is no call to Amazon Verified Permissions or to any
   other policy service. Decided by the author on 2026-09-24; a policy change is therefore a deployment
   of the service that owns it.
4. **Policies are owned by the backend-services repository** (name pending) alongside the Lambdas and
   the DynamoDB tables they protect, and change through that repository's pull-request review like code.
5. **Permissions are not encoded elsewhere.** Neither Lambda code nor Cognito groups are the source of
   permission decisions; a group or attribute may be an _input_ to the context, but the decision is a
   Cedar evaluation.
6. **The organization is expressed in Cedar's entities, and comes from the authorizers.** The platform
   serves many organizations; the principal is `Person::"<personId>"`, the organization it acts in
   (`orgId`, with its `role` and `via`),
   and the organization a resource belongs to, are entity attributes that policies compare. The
   principal's organization is **resolved by the authorizers** — the session authorizer for the web, the
   JWT authorizer for the public entry — from the `X-Org` header and the memberships table
   ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md)) and placed in the user context; a Lambda
   never derives it from a claim, a header or a request body itself.

## Alternatives Considered

### Alternative A: Cognito groups and IAM only

- **Description:** Map Cognito groups to IAM roles or coarse "role" claims and let Lambdas branch on
  them.
- **Pros:** Nothing new to run; groups are already in the token.
- **Cons:** Coarse — a group cannot say "this subscriber may cancel _their own_ subscription"; resource-
  and organization-level rules end up in code anyway.
- **Rejected because:** The decision needs principal, action **and** resource; groups give one of the
  three.

### Alternative B: Authorisation logic hand-written in each Lambda

- **Description:** Each function checks what it needs with conditionals over the context.
- **Pros:** No policy language to learn; fastest first implementation.
- **Cons:** N copies of the rules across functions and repositories; web and native paths drift; no way
  to review "who may do what" in one place; tests per function instead of per policy.
- **Rejected because:** Drift is the failure mode the split exists to prevent.

### Alternative C: An external policy decision point (OPA/Rego or similar)

- **Description:** Run a separate authorisation service the Lambdas call.
- **Pros:** Mature tooling, language-agnostic.
- **Cons:** Another runtime to deploy, scale and secure in a serverless platform; a network hop on every
  authorisation.
- **Rejected because:** Cedar evaluates in-process without adding a runtime the platform does not already
  have.

### Alternative D: Amazon Verified Permissions (managed Cedar policy store and evaluation)

- **Description:** Keep the policies in the managed service and have each Lambda call it for every
  decision.
- **Pros:** Policies managed and versioned centrally, outside deployments; audit and testing tooling
  provided by the service.
- **Cons:** A network call on every authorisation; a per-request price; policy changes decoupled from the
  code that names the resources they protect.
- **Rejected because:** The author chose the embedded library on 2026-09-24; the reason beyond the
  decision is _not recorded_.

## Risk Assessment — ITsec

- **Information impacted:** every subscriber's and every organization's data behind `/v1/*`; the policy
  set itself (a wrong `permit` is a data exposure).
- **Trust principles at risk:** Confidentiality and Processing integrity (cross-organization or cross-user
  access), Availability (an over-broad `forbid` locks users out).
- **Risk rating:** HIGH by nature of the concern, reduced to MEDIUM by declarative, reviewed, tested
  policies and a default-deny evaluation.
- **Mitigation:** default deny when no policy permits; policies reviewed and tested in the repository
  that owns them; the organization carried in the context and compared in every policy; authorizers as
  the only producers of the context.

## Consequences

### Positive

- "Who may do what" is readable in one place and reviewable like code.
- Callers of either entry get identical permissions by construction — one context, one policy set.
- Organization isolation is a stated rule, not an emergent property of individual functions.

### Negative

- A policy language and its testing discipline enter the backend toolchain.
- Every request pays an in-process authorisation evaluation; the policy set ships with each Lambda, so a
  policy change is a deployment of the service that owns it.
- The context contract becomes load-bearing: a missing attribute breaks policies silently as `deny`.

### Constraints Introduced

- No business Lambda decides a permission without a Cedar evaluation; a route that skips authorisation
  is a defect.
- Evaluation happens in-process with the Cedar library embedded in the Lambda; no Lambda calls an external
  policy service for a decision.
- The principal and its attributes — `orgId`, `role` and `via` included — come only from the user context
  the authorizers build; a Lambda never derives them from a token, cookie, header or request body.
- Cedar policies live in and change through the backend-services repository's review; no policy is
  edited by hand in a console.
- Every policy that grants access to organization-scoped data compares the principal's `orgId` with the
  resource's organization.
- Evaluation is default-deny: absence of a matching `permit` is a refusal.

## Open items before acceptance

Settled on 2026-09-24 and removed from this list: the Cedar library embedded in the Lambdas (not Verified
Permissions); the organization resolved by the authorizers. Settled on 2026-09-28 and moved to
[ADR-012](ADR-012-organizations-resolved-by-authorizers.md): the context field list
`{ identityId, personId?, orgId?, orgSlug?, role?, via? }` and the resolution from `X-Org` against memberships (the role
vocabulary the policies will name is that record's open item 1). Still open:

1. Where do policies live and how are they versioned and tested — per service next to its Lambdas (the
   natural home once each service ships its own evaluation), or one shared policy set every service
   embeds?

## References

- [ADR-007](ADR-007-api-entries-cloudfront-waf-http-apis.md) — the context handed to the Lambdas.
- [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) — the session authorizer, one of the two producers of that context; the other, the public entry's JWT authorizer, is in ADR-007.
- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) — the organization model and the context's fields.
- [`glossary/organizations.md`](../glossary/organizations.md) and [`glossary/subscriptions.md`](../glossary/subscriptions.md) — the vocabulary (organization, role, subscriber) the policies will name.
- Cedar — _Cedar policy language_ (cedarpolicy.com) and its language SDKs; AWS — _Amazon Verified Permissions_ (the rejected alternative).
