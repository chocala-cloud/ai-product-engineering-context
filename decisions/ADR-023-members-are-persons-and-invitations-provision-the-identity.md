---
type: adr
scope: system-wide
section_path: arc42/§9-decisions
last_updated: 2026-12-13
status: proposed
authors: []
tags: [organizations, member, person, identity, invitation, cognito, onboarding]
related_docs:
  [
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-013-onboarding-user-driven-free-tier.md,
    decisions/ADR-015-kudos-service-and-tables.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-018-teams-and-team-feed.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    decisions/ADR-020-documents-module-and-asynchronous-member-import.md,
    glossary/organizations.md,
    data-models/member.md,
    data-models/invitation.md,
    data-models/identity.md,
    flows/invite-and-join.md,
    flows/product-tour.md,
    integrations/amazon-cognito.md,
  ]
---

# ADR-023: Members are persons — an invitation provisions the invitee's Cognito user and identity, Cognito sends a new user's invitation with a temporary password, and the person is created in their first session

**Status:** Proposed
**Date:** 2026-12-11
**Authors:** _to be named before acceptance_
**Supersedes:** — (revises, in place, the `proposed` [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)
decisions 1, 2, 3, 5, 11 and 15, [ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 6 and
[ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6j)

> AI-drafted on 2026-12-11 from the author's decisions of 2026-12-10 and 2026-12-11, taken while reviewing
> the AVL-30 plan against the AVL-46 plan. A named human must own this record — verify every claim and fill
> **Authors** — before it is accepted (ADR-015).
>
> **Revised on 2026-12-13 for AVL-46, by AVL-80** (still `proposed`), from the author's decisions of
> 2026-12-12 and 2026-12-13:
>
> - **No shared `auth` library for now**: `auth` stays a module of the BFF until the mobile app. How the
>   organizations module creates an invitee's identity without it is open item 6 (decision 2; open item 5).
> - **The custom-message trigger lives in `cdk-platform-infra`**, beside the user pool (decision 3; open
>   item 2 closed).
> - **A member holds only the `personId`** and is itself the access the authorizers read; there is no
>   `memberships` table (decisions 5 and 6; [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)).
>
> AI-drafted from the author's decisions; verify before relying on it (ADR-015).

## Overview

A member of an organization is always a person: there is no roster entry without a `personId`. To make
that possible before the invitee has ever signed in, **inviting someone provisions their identity**: the
organizations module finds the Cognito user with that email or creates it, and creates its `identities` row,
whose `personId` is derived from `identityId` exactly as at a normal registration. The member is then keyed
by `orgId` and `personId`, so one member per person per organization is the table's key, and `memberId`
and the `memberEmails` guard disappear. A new user receives the invitation from Cognito, with a temporary
password and our link; managed login asks them for their own password at the first sign-in; and their
person is created in that first session, from the person form pre-filled with what the administrator wrote.

## Motivation / Context

Until 2026-12-11 the roster could hold someone who was not a person yet. [ADR-012](ADR-012-organizations-resolved-by-authorizers.md)
decision 15 (2026-11-21) gave each member its own `memberId`, because an administrator adds a member, puts
them in teams and, during the product tour, gives them a kudo before the human has registered, and a person
existed only once the human registered (decision 3). Uniqueness of the invited email then needed its own
guard, `memberEmails` (decision 11), and every module referred to members by an identifier that was not the
person's.

The author decided on 2026-12-11 that **the person is the base of what represents a human in the
architecture, so a member cannot exist without being a person**. Three ways to give an invitee a `personId`
before their first sign-in were weighed (Alternatives below). The author kept `personId` derived from
`identityId` ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 3, built in AVL-16)
and chose to create the identity at the invitation. The author also rejected a passwordless first sign-in:
an invitation must lead the invitee to create their password, as an identity provider's invitation does;
companies are expected to sign in through their own identity provider later, and this flow serves those
without one.

## Decision

1. **A member is a person.** `members` is keyed `orgId` / `personId`. Adding someone twice to one
   organization finds the same item, so one member per person per organization is the key; there is no
   `memberId` and no `memberEmails`. Organization-scoped data in other modules refers to a member by
   `personId` inside the organization's partition (kudos, teams, feeds, rankings), which reverses
   [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 15's last rule.
2. **An invitation finds or creates the invitee's identity.** The organizations module, in-process through
   the shared `auth` library ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md)
   decision 6j, extended to this caller):
   - looks up the Cognito user whose email is the invited address; the pool keeps a verified email unique
     across users, because email is a sign-in alias
     (`${AVILA_REPOS_ROOT}/cdk-platform-infra/infra/stacks/platform_auth_stack.py`);
   - if there is none, creates it with the email marked verified and **no message sent yet**;
   - creates its `identities` row with `create_identity`, as the `auth` function's callback does at a first
     login, so the `personId` is derived from `identityId`
     ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 3, unchanged).

   _Since 2026-12-13_ there is no shared `auth` library until the mobile app, so how the organizations
   module performs these steps is open item 6.

   The member, its invitation and the counters are then written in one transaction, as before. An invitee
   who already has an account keeps it: the lookup returns their identity and their `personId`.

3. **Cognito sends a new user's invitation; the notifications module sends the rest.** The
   `invitation-emails` consumer of the `invitations` stream, which already rebuilds each pending
   invitation's link ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 11), chooses the
   channel:
   - an account that has never signed in gets **Cognito's invitation message, resent with a new temporary
     password**; a custom-message trigger on the user pool builds it with our link, the organization, the
     inviter and the invitation's language, passed as client metadata;
   - an account that has signed in before gets the invitation through the notifications module, as
     [ADR-019](ADR-019-notifications-module-command-queue-ses.md) describes.

   Sending from the stream keeps the outbox property: no email leaves for an invitation that was not
   written. A member held by the product tour sends nothing until the tour ends, and the 24-hour resend
   follows the same path. The temporary password's validity, a pool setting, matches the invitation's
   seven days.

4. **Managed login sets the password.** The invitee opens the link, signs in on managed login with the
   temporary password, and managed login asks for their own password before completing the sign-in.
   No component of ours handles a password ([ADR-003](ADR-003-authenticate-with-cognito-managed-login.md)
   decision 1, unchanged), and no first sign-in is passwordless.
5. **The person is created in the first session.** The callback finds the identity the invitation created.
   The session has a `personId` and no person, so the onboarding shows the person form, pre-filled with the
   member's name and email, and `POST /v1/people` creates the person on that `personId`
   ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) decision 5). The person is still created by the
   human ([ADR-013](ADR-013-onboarding-user-driven-free-tier.md) Alternative B stays rejected). Until then
   the member points to a `personId` whose person does not exist yet; screens show the member's own name
   and email. _Since 2026-12-13_ the member holds neither, so where an invitee's name waits until their
   person exists is [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) open item 9; their email is their identity's.
6. **Joining** is unchanged otherwise: the member becomes `ACTIVE`, which is what the authorizers read
   (there is no `memberships` item since 2026-12-12), the invitation is `ACCEPTED` and the people limit is checked, in one transaction, after the
   verified email is compared with the invitation's address.
7. **Accounts nobody used are removed.** An account the invitation created that never signed in and has no
   pending invitation in any organization is deleted, with its `identities` row, once its invitations have
   expired or its member was deleted. The mechanism is open item 3.
8. **Single sign-on, later.** When a company signs in through its own identity provider, the first
   federated sign-in creates another Cognito user. A pre-sign-up trigger links it to the account the
   invitation created, by email, only when that provider's email is verified: an unverified email is the
   account-takeover path that [ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 3
   forbids.

## Alternatives Considered

### Alternative A: A member before a person, with its own `memberId` (ADR-012 decision 15 of 2026-11-21)

- **Description:** The roster entry exists before the person; the person is attached at joining; a
  `memberEmails` item guards one member per email.
- **Pros:** No account is created for someone who has not accepted; nothing changes in the BFF.
- **Cons:** A roster entry that is not a person, a second identifier for the same human inside every
  module, and a guard table.
- **Rejected because (2026-12-11):** the author decided that a member is always a person.

### Alternative B: A person created by the invitation, with `personId` derived from the email

- **Description:** The invitation creates the person; `personId` comes from the normalised email under a
  secret, so the first sign-in with that verified email lands on it.
- **Pros:** No Cognito user before acceptance; one person per email across organizations by key.
- **Cons:** Replaces the derivation built in AVL-16 and migrates every person; a changed email no longer
  matches its id; a person record written by a third party, without consent.
- **Rejected because (2026-12-11):** the author did not want `personId` derived from the email.

### Alternative C: A passwordless first sign-in with an email code

- **Description:** The account is created without a password, and the invitee signs in with a code sent
  by email; the pool already offers it as a first factor.
- **Pros:** One email; no temporary password anywhere.
- **Rejected because (2026-12-11):** the author wants an invitation to lead to creating a password.

### Alternative D: Our invitation links to managed login's password recovery

- **Description:** The account is created confirmed with a random password nobody knows; our email (the
  notifications module) links to the recovery screen with the email filled in; Cognito sends a code and the
  invitee sets the password.
- **Pros:** One email path for every invitee; no password in any email.
- **Cons:** Two emails, and a "recover your password" screen as a new user's first step.
- **Rejected because (2026-12-11):** the author found recovering a password a poor first step.

### Alternative E: A set-password page of our own

- **Description:** Our link opens a page of ours that sets the password through Cognito's administrative
  API.
- **Rejected because:** a component of ours would handle a password, which
  [ADR-003](ADR-003-authenticate-with-cognito-managed-login.md) decision 1 forbids.

## Risk Assessment — ITsec

- **Information impacted:** invitees' email addresses, now also held by Cognito before they accept.
- **Trust principles at risk:** Privacy (accounts for people who have not accepted); Security (temporary
  passwords by email; linking federated users by email).
- **Risk rating:** MEDIUM.
- **Mitigation:** accounts nobody used are removed (decision 7); the temporary password expires with the
  invitation and must be replaced at the first sign-in; federated users are linked only on a verified email
  (decision 8); the privacy policy names invited colleagues' emails (AVL-57).

## Consequences

### Positive

- One identifier for a human everywhere: `personId`. The roster, kudos, teams and rankings use it.
- One member per person per organization is a key, with no guard table.
- `personId` stays derived from `identityId`; nothing built in AVL-16 changes.

### Negative

- The organizations module calls Cognito and writes the BFF's `identities` table through the `auth`
  library, with grants on both.
- Two email paths for invitations: Cognito's for new accounts, the notifications module's for existing
  ones. Cognito's message is outside the notifications module's delivery records.
- Deleting a member who never joined and adding the same person again reuses the key `orgId` / `personId`,
  so `member.deleted`'s cleanups (kudos given to that member) touch only what predates the deletion.
- Accounts are created before anyone accepts, so a cleanup is needed (decision 7).

### Constraints Introduced

- `members` is keyed `orgId` / `personId`; no `memberId` attribute and no `memberEmails` table exist.
- Other modules refer to a member by `personId` within the organization's partition, never by an
  identifier of the roster's own.
- Only the organizations module creates identities outside a sign-in (how, without a shared `auth`
  library, is open item 6); it never writes a person.
- No component of ours handles a password; a new user's password is set in managed login.
- A federated user is linked to an existing account only on a verified email.

## Open items before acceptance

1. **Prove on DEV:** an account created by the administrative API with no message, then sent Cognito's
   invitation (resend) with client metadata through a custom-message trigger; the first sign-in with the
   temporary password in managed login, with `login_hint`; and the session's verified email afterwards.
2. ~~Where the custom-message trigger lives~~ — decided on 2026-12-13: in `cdk-platform-infra`, beside the
   user pool, since it is a property of the pool and fires for all its messages. The organizations module
   passes the message's data as client metadata, so the trigger never waits for the modulith's deploy.
3. **The cleanup of accounts nobody used** (decision 7), deferred by the author on 2026-12-11: it is
   defined later and does not block the first invitations. A scheduled job or a reaction to an expired
   invitation.
4. **Cognito's own email outside SES**, where an environment keeps it, is limited per day
   ([`risks/cognito-default-email-limit.md`](../risks/cognito-default-email-limit.md)).
5. ~~How the `auth` library reaches `cdk-modulith-core`~~ — deferred on 2026-12-13: there is no library
   until the mobile app, and open item 6 replaces this one. The library does not exist yet (confirmed by
   the author on 2026-12-11). Today `auth` is a workspace module of `cdk-bff-subscriptions`
   (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/pyproject.toml`), whose internal client
   (`${AVILA_REPOS_ROOT}/cdk-bff-subscriptions/modules/auth/src/bff_subscriptions/auth/adapter/inbound/internal/identity_internal_client.py`)
   is used only inside that repository. Making it a library is a ticket of its own, before the
   invitations ticket. Another repository then imports it as a pinned, versioned dependency
   ([ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6j). Where it is
   published, and how the `identities` table's ARN and the pool's id reach the organizations module (SSM,
   [ADR-002](ADR-002-cross-repo-contracts-via-ssm-parameter-store.md)), are settled with the first
   invitation's ticket.
6. **How the organizations module creates the invitee's identity without the library** (added
   2026-12-13). Candidates: a git dependency on the BFF's `auth` module pinned to a commit, with no
   package published; or the module's own implementation of the find-or-create steps, with `personId`'s
   derivation pinned by the shared test vectors ([ADR-012](ADR-012-organizations-resolved-by-authorizers.md) decision 3). Settled with AVL-71, which
   also needs the `identities` table's ARN and the pool's id.

## References

- [ADR-012](ADR-012-organizations-resolved-by-authorizers.md), decisions 3, 11 and 15.
- [ADR-013](ADR-013-onboarding-user-driven-free-tier.md), decisions 5 and 6.
- [ADR-017](ADR-017-function-granularity-and-cross-boundary-communication.md), decision 6j.
- [ADR-019](ADR-019-notifications-module-command-queue-ses.md), the notifications module.
- AWS, Amazon Cognito: [creating user accounts as an administrator](https://docs.aws.amazon.com/cognito/latest/developerguide/how-to-create-user-accounts.html);
  [`AdminCreateUser`](https://docs.aws.amazon.com/cognito-user-identity-pools/latest/APIReference/API_AdminCreateUser.html);
  [the custom message Lambda trigger](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-custom-message.html).
