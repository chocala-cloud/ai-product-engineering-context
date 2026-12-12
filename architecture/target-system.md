---
type: reference
scope: system-wide
section_path: arc42/§5-building-blocks
last_updated: 2026-12-07
status: needs-review
tags:
  [
    architecture,
    c4-container,
    target,
    roadmap,
    mobile,
    slack,
    teams,
    modules,
    events,
    stripe,
  ]
related_docs:
  [
    architecture/README.md,
    architecture/system-context.md,
    architecture/system-landscape.md,
    architecture/api-request-path.md,
    infrastructure/aws-architecture.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-002-roles-and-paying-entity.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md,
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-009-authorization-with-cedar-policies.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-016-nextjs-server-is-the-web-view-bff.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    decisions/ADR-020-documents-module-and-asynchronous-member-import.md,
    methodology/ADR-023-system-architecture-overview.md,
    methodology/ADR-028-diagrams-drawio-svg.md,
  ]
---

# System View: Container — the target, as agreed so far

> `status` is `needs-review`: AI-drafted on 2026-12-04 from the BDRs and ADRs on `main` (BDR-001 to
> BDR-005, product ADR-003 to ADR-018); awaiting a named human's curation (ADR-015). Verify every claim
> below before relying on it.
>
> Updated on 2026-12-07 for AVL-46 with the notifications and documents modules
> ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md),
> [ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md), both proposed), in the
> table, the prose and the diagram. AI-drafted; verify before relying on it (ADR-015).

## Summary

This is the C4 **Container** view (arc42 §5, level 1) of where Chocala is heading: every channel and
container the business and architecture decisions have agreed so far, and how they connect. It is
**target only**. What runs today is in [`system-landscape.md`](system-landscape.md), where the current
state is solid and the target dashed, and in the deployed AWS diagram of
[`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md). This view exists so that the
end goal can be read in one place: the decisions behind it are spread over five BDRs and a dozen ADRs.

**The goal.** The members of an organization recognise each other with kudos, against the values their
company chooses and within a quota the company sets
([BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md)). The mobile app is the main place to
give a kudo, as quickly as a like, and Slack and Teams let people give one without leaving the chat. The
web is the home of administration: values, quota, members and analytics. The web comes first
([BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md)). Plans are priced per
person, only the free plan caps kudos, and integrations are an add-on
([BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md)). The MVP's goal is the first kudo: a
new person signs up, creates their organization, follows a guided tour and sees their first kudo in the
feed within minutes ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md)).

## Components

One row per channel or container. _Today_ says what of it runs now; everything else is target.

| Component                              | Responsibility                                                                                                                                                                                                                                                                                                                                                                               | Repository                                        | Decided in                                                                                  | Today                                                                                      |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| **Web**: landing and subscriptions app | Next.js on Amplify Hosting. Its server composes each screen and calls the web API with the session cookie. Home of administration; the quick kudo also works in a phone's browser.                                                                                                                                                                                                           | `web-subscriptions`                               | ADR-004, ADR-016, BDR-004                                                                   | Deployed: the landing page, sign-in and the first onboarding step                          |
| **Mobile app**                         | The main place to give kudos; push notifications and a live feed. Signs in with Cognito directly.                                                                                                                                                                                                                                                                                            | not named                                         | BDR-004, ADR-007, ADR-017 6j                                                                | Later, when the owner schedules it; a desktop app is evaluated first (BDR-004 open item 5) |
| **Slack and Teams**                    | Give a kudo to a person without leaving the chat, under the same rules. Sold as the integrations add-on.                                                                                                                                                                                                                                                                                     | not designed                                      | BDR-004 decision 4, BDR-003 decision 3                                                      | Not designed                                                                               |
| **Web entry**                          | An HTTP API reached only through the Amplify `/api/*` proxy. The `auth` function signs in, keeps and refreshes the session and serves the identity. The session, organization and origin authorizers guard the routes.                                                                                                                                                                       | `cdk-bff-subscriptions`                           | ADR-003, ADR-007, ADR-012, ADR-017 6a, 6b and 6h                                            | Deployed: the HTTP API, the `auth` function and the session authorizer                     |
| **Public entry**                       | CloudFront and WAF at `api.<zone>`, a public HTTP API on the same module functions, and an authorizer that validates the Bearer JWT and builds the same user context with the shared `auth` library.                                                                                                                                                                                         | not named (ADR-007 open item 1)                   | ADR-007, ADR-010, ADR-017 6j                                                                | Later, with the mobile app                                                                 |
| **Domain modules**                     | `person`, `organizations` (members, roles, invitations, teams), `subscriptions` (the plan and its entitlements), `billing` (the adapter to the payment engine) and `kudos` (kudos, values, quota, feeds, rankings); `notifications` (every email the product sends, by typed commands through its queue and SES) and `documents` (direct uploads to S3, signed by organization and purpose). | `cdk-modulith-core`, one HTTP function per module | ADR-009, ADR-012, ADR-013, ADR-014, ADR-015, ADR-017 6f, ADR-018, BDR-002, ADR-019, ADR-020 | Deployed: `person`                                                                         |
| **Events**                             | Each table's stream feeds an EventBridge Pipe to the platform bus; rules deliver to SQS queues with dead-letter queues and idempotent consumers. Events carry side effects only.                                                                                                                                                                                                             | `cdk-platform-infra` (the bus) and each module    | ADR-017 decision 4                                                                          | Deployed: the bus, with no publisher                                                       |
| **Identity**                           | Cognito managed login at `auth.<zone>`, whose email goes out through SES.                                                                                                                                                                                                                                                                                                                    | `cdk-platform-infra`                              | ADR-003, ADR-017 6i                                                                         | Deployed                                                                                   |
| **Payment engine**                     | Stripe: checkout and the billing portal. Its events reach the billing module through an EventBridge partner bus, with no public webhook.                                                                                                                                                                                                                                                     | external                                          | ADR-014                                                                                     | Not built                                                                                  |
| **Real-time and long-running work**    | AppSync Events channels per organization for the live feed. Step Functions runs the member import on the paid plan (ADR-020); EventBridge Scheduler arrives with the first timer.                                                                                                                                                                                                            | —                                                 | ADR-017 decisions 5 and 7, ADR-020                                                          | Later; the member import with the paid plan                                                |

## How They Communicate

1. **Channels.** A member uses the web, the mobile app, or Slack and Teams; an administrator uses the
   web. The web signs in through Cognito's managed login and keeps the session on the server, so the
   browser holds only a cookie ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md)).
   The mobile app signs in with Cognito directly and sends a Bearer token.
2. **Entries.** The web's browser calls and its Next.js server reach the web entry through the Amplify
   proxy ([ADR-016](../decisions/ADR-016-nextjs-server-is-the-web-view-bff.md)). The mobile app reaches the
   public entry through CloudFront and WAF
   ([ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md)). The web entry's `auth`
   function calls Cognito's token endpoint.
3. **The same user context.** Each entry's authorizer builds the same user context: the identity, the
   person and, on an organization's routes, the organization named by the `X-Org` header and checked
   against the memberships ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md)).
4. **Straight to the module.** Both entries route straight to the module's HTTP function. It checks the
   action with Cedar ([ADR-009](../decisions/ADR-009-authorization-with-cedar-policies.md)) and writes
   only its own tables; no function calls another one synchronously
   ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)).
5. **Side effects as events.** A table's stream goes through a Pipe to the platform bus, and rules
   deliver each event to the queue of the module that reacts. For example, a new organization gets its
   free subscription this way ([ADR-013](../decisions/ADR-013-onboarding-user-driven-free-tier.md)).
6. **Email by command.** A module that needs to email someone, such as the organizations module for
   an invitation, sends a typed command to the notifications module's queue: a command with one
   consumer, not an event on the bus. Notifications sends it through SES at a rate SES accepts and records
   each delivery ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md)).
7. **Files.** The web uploads a file straight to S3 with a short-lived link the documents module signs.
   The stored file is announced on the platform bus as `document.uploaded`, and on the paid plan a
   member list starts the organizations module's member import, a Step Functions workflow
   ([ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md)).
8. **Payments.** The billing module opens Stripe's checkout and portal; Stripe's events come back through
   its partner bus ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md)).
9. **Later.** New kudos reach the apps at once through AppSync Events. The chat integration applies the
   same kudo rules; how it reaches the kudos module is not designed yet.

## Diagram

The same channels, containers and connections as the prose. Solid boxes and arrows are the agreed target;
dashed ones come later, with the mobile app or the first flow that needs them, or are not designed yet.
Each box is coloured by the repository that deploys it: purple `web-subscriptions`, blue
`cdk-bff-subscriptions`, green `cdk-modulith-core`, gold `cdk-platform-infra`.

![Target system: the web, mobile and chat channels, the two API entries, the seven domain modules, the platform event bus, Cognito and Stripe](target-system.drawio.svg)

### On AWS

The AWS services for the target, inside the repository and stack that will deploy each one. The image
is owned by [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md) and shown here
from there; it records the same decisions as this view, up to 2026-12-07.

![AWS architecture target agreed up to 2026-12-07: each service inside its repository and stack, with a faded lane for later work](../infrastructure/aws-architecture-target.drawio.svg)

## Current vs Target

- **Current:** the web on Amplify, the web entry with the `auth` function and the session authorizer, the
  `person` module, Cognito with SES, and the platform bus with no publisher. They are drawn as deployed in
  [`system-landscape.md`](system-landscape.md) and
  [`infrastructure/aws-architecture.md`](../infrastructure/aws-architecture.md).
- **Not decided yet:** how Slack and Teams reach the kudos module; how push notifications are sent; which
  repository holds the public entry (ADR-007 open item 1); whether a desktop app comes before the mobile
  app (BDR-004 open item 5).

## Related Decisions

- [BDR-001](../business-decisions/BDR-001-kudos-recognition-rules.md),
  [BDR-002](../business-decisions/BDR-002-roles-and-paying-entity.md),
  [BDR-003](../business-decisions/BDR-003-plans-priced-per-person.md),
  [BDR-004](../business-decisions/BDR-004-mobile-first-kudos-and-chat-channels.md),
  [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md): the product.
- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md): the two API entries.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md): organizations resolved by the
  authorizers.
- [ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md): subscriptions and billing.
- [ADR-015](../decisions/ADR-015-kudos-service-and-tables.md) and
  [ADR-018](../decisions/ADR-018-teams-and-team-feed.md): kudos and teams.
- [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md): the notifications module
  and its use of SES.
- [ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md): the documents
  module and the member import.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md): one function per
  module, events for side effects, real-time and long-running work.
- [ADR-023](../methodology/ADR-023-system-architecture-overview.md): current and target distinguished.
