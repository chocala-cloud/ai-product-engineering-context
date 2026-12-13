---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: 2026-12-13
status: needs-review
tags:
  [
    invitations,
    members,
    onboarding,
    notifications,
    email,
    cognito,
    organizations,
    target,
  ]
related_docs:
  [
    business-decisions/BDR-005-mvp-first-steps.md,
    decisions/ADR-003-authenticate-with-cognito-managed-login.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    decisions/ADR-014-subscriptions-and-billing-boundary.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    decisions/ADR-019-notifications-module-command-queue-ses.md,
    decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md,
    flows/onboarding.md,
    flows/deliver-notification.md,
    flows/product-tour.md,
    data-models/member.md,
    data-models/invitation.md,
  ]
---

# Flow: Invite and join — an administrator adds a member, and a person without an account accepts the invitation

> `status` is `needs-review`, and this flow is **target**: it describes the agreed design of
> 2026-11-21 to 2026-11-23 ([BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 4 and
> 5, [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decisions 6, 11 and 15,
> [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md)). The organizations and
> notifications modules have no code; registration and the person are built (AVL-5, AVL-16, AVL-21).
> AI-drafted on 2026-11-23 from the AVL-46 research; awaiting a named human's curation (ADR-015).
> **Revised on 2026-12-11** from [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): inviting creates Ana's account and identity, Cognito sends her
> invitation with a temporary password, and she sets her own password in managed login.

## Summary

An administrator adds a colleague, Ana, to the organization by her name and email. Ana has no account, so
the platform creates it, with her email verified, and her identity, so her `personId` exists from that
moment; then it writes her as an `INVITED` member with an invitation. Cognito emails her a temporary
password and the link. She opens it, signs in through Cognito managed login, sets her own password,
creates her person with the data the administrator wrote, and accepts. Accepting checks that her verified email is the invited one and makes
her an `ACTIVE` member in one transaction, within the plan's people limit. On the free plan members are
added one by one; bulk import belongs to the paid plan
([ADR-020](../decisions/ADR-020-documents-module-and-asynchronous-member-import.md)).

## Actors

- The administrator, an `ORG_ADMIN` or `MEMBER_ADMIN`, signed in to the web.
- Ana, the invited person, with no account and no session.
- `web-subscriptions`, the Next.js app, in the browser and on its server.
- The BFF of `cdk-bff-subscriptions`: `lambda-auth`, the session authorizer and the organization
  authorizer.
- Amazon Cognito managed login ([`integrations/amazon-cognito.md`](../integrations/amazon-cognito.md)).
- The organizations, notifications and person modules of `cdk-modulith-core`.
- Amazon SES ([`integrations/amazon-ses.md`](../integrations/amazon-ses.md)).

## Repositories Involved

| Repository              | Role in this flow                                                                               |
| ----------------------- | ----------------------------------------------------------------------------------------------- |
| `web-subscriptions`     | The members form, the `/invite/<token>` page, the pre-filled person form and the accept request |
| `cdk-bff-subscriptions` | Login, the session with the verified email, both authorizers and the `auth` module              |
| `cdk-modulith-core`     | organizations creates the identity, writes the member and invitation, and accepts it            |
| `cdk-platform-infra`    | The Cognito user pool, its custom-message trigger (decided 2026-12-13) and the SES identity     |

## Preconditions

- The administrator has a session and is an `ACTIVE` member with a role Cedar lets add members.
- The organization is below its people limit when Ana accepts; inviting does not count toward it
  ([ADR-014](../decisions/ADR-014-subscriptions-and-billing-boundary.md) decision 6).
- `invitation-emails` can read the HMAC secret of the organizations module, and notifications can send
  through SES (DEV delivers only to verified addresses while in the sandbox).

## Step-by-Step Flow

![Invite and join as a sequence: the administrator adds Ana, organizations finds or creates her identity and writes the member and the invitation, Cognito sends her a temporary password and the link, Ana signs in through the BFF and sets her own password, creates her person and accepts, and organizations checks her verified email and makes her a member](invite-and-join.drawio.svg)

The diagram, drawn in draw.io per [ADR-028](../methodology/ADR-028-diagrams-drawio-svg.md), shows the
same steps as the list below: the administrator's request, Ana's identity and the single transaction,
Cognito's invitation sent asynchronously from the invitations stream, Ana's first sign-in with the
temporary password, her person, and the acceptance that makes her a member. The notifications module
appears for the case of an invitee who already has an account, which the diagram does not draw.

**Invite (the administrator)**

1. The administrator adds Ana from the members form, with her name, email, role, teams and, optionally,
   her title. The web sends `POST /v1/members` through `/api` (REST, organization-scoped: session
   cookie and `X-Org`). The organization authorizer adds `orgId` and `role` to the context
   ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 6). A member held
   by the product tour is invited instead with `POST /v1/members/{personId}/invitation`
   ([`flows/product-tour.md`](product-tour.md)).
2. organizations finds Ana's account ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 2; how it reaches the `auth` code without a shared
   library is that ADR's open item 6, since 2026-12-13): it looks up
   the Cognito user whose email is Ana's and, as there is none, creates it with the email marked verified
   and no message sent; then it creates her `identities` row with `create_identity`, so her `personId` is
   derived from her `identityId`. Then it writes, in one transaction: the member (`orgId` / `personId`,
   `INVITED`, with `invitationId` and `invitedAt`), its invitation (keyed by `tokenHash`, seven days to
   accept) and its team memberships (ADR-012 decisions 11 and 15). The token is HMAC-SHA-256 of the
   `invitationId` under the module's secret; only its SHA-256 is stored. It answers `201` with Ana's
   `personId`.
3. The `invitations` stream delivers the new pending invitation to `invitation-emails`, a consumer in
   organizations. It rebuilds the link `app.<zone>/invite/<token>` from the `invitationId`. Ana's account
   has never been used, so it asks Cognito to resend her invitation, which gives her a new temporary
   password valid for the invitation's seven days, with the link, the language, the organization and the
   inviter as client metadata ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 3).
4. Cognito's custom-message trigger builds the email from that metadata, and Cognito sends it through
   SES: the temporary password and the link. (Someone who already has an account receives instead the
   command `member.invitation` through the notifications module,
   [`flows/deliver-notification.md`](deliver-notification.md).)

**Sign in and set the password (Ana)**

5. Ana opens `/invite/<token>` without a session. The web recognises an invitation route and sends her
   to `/api/auth/login?returnTo=/invite/<token>`, with her email as `login_hint` where managed login
   honours it ([`risks/cognito-login-hint-on-sign-up-unverified.md`](../risks/cognito-login-hint-on-sign-up-unverified.md)).
6. `lambda-auth` opens Cognito managed login with PKCE.
7. Ana signs in with her email and the temporary password, and managed login asks her for a password of
   her own ([ADR-003](../decisions/ADR-003-authenticate-with-cognito-managed-login.md) decision 1: no
   component of ours handles passwords). Her email is already verified, so no code is sent.
8. Cognito redirects to `/api/auth/callback` with the authorization code. `lambda-auth` exchanges it and
   calls `create_identity`, which finds the identity the invitation created (it is idempotent), and
   creates the session. The session carries `email` and `emailVerified` from the ID token
   ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 6, since
   2026-11-23). It sets the session cookie and redirects to `/invite/<token>`.

**Create the person (Ana)**

9. The web reads the invitation (a person-scoped route; its name is fixed with the other route names):
   the organization's name and the member's name, email and title.
10. The person form comes pre-filled with the member's name; Ana may change it. The title stays on the
    member.
11. The web sends `POST /v1/people` (identity-only). person writes Ana's person at the `personId`
    derived from her identity, the same the member already carries, and answers `201` (AVL-21).

**Accept and join (Ana)**

12. The web sends `POST /v1/invitations/{token}/accept`, a person-scoped route with no `X-Org`. The
    session authorizer's context carries `identityId`, `personId`, `email` and `emailVerified`.
13. organizations hashes the token and reads the invitation: it must be `PENDING`, unexpired and not
    `SUPERSEDED`, its `personId` must be the caller's, and the context's verified email must equal the
    invited address. Then, in one transaction (ADR-012 decision 15):
    - the member gets `status: ACTIVE`, conditioned on `status = INVITED`, which is what admits them in
      the authorizers (there is no `memberships` item since 2026-12-12);
    - the invitation is marked `ACCEPTED`;
    - the organization's `activeMemberCount` grows by one, conditioned on its `maxPeople`, the plan's
      limit copied from `subscription.changed`.
14. organizations answers `200` with the organization's slug, and the web opens `/org/<slug>`.

## Data Exchanged

| Step | Contract                                                                          | Data (business level)                                              | Auth context                                              |
| ---- | --------------------------------------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------- |
| 1    | `POST /v1/members` (organizations)                                                | name, email, role, teams, title → the invitee's `personId`         | cookie + `X-Org`; administrator role (Cedar)              |
| 3–4  | `invitations` stream → `invitation-emails` → Cognito (or the notifications queue) | the invitation → Cognito's resend with the link as client metadata | organizations' role; Cognito and `sqs:SendMessage` grants |
| 5–8  | Cognito managed login and `/oauth2/token`                                         | temporary password, new password, verified email, tokens           | client secret + PKCE                                      |
| 9    | read the invitation (route name open)                                             | token → organization name, member's name, email and title          | cookie; person-scoped                                     |
| 11   | `POST /v1/people` (person)                                                        | name → `personId`                                                  | cookie; identity-only                                     |
| 12   | `POST /v1/invitations/{token}/accept` (organizations)                             | token → active member; slug                                        | cookie; context with `email`, `emailVerified`             |

Route definitions are the services' public interface and are referenced from [`repos.md`](../repos.md)
once they exist; nothing is copied here.

## Edge Cases and Error Handling

- **The email already belongs to a member** (step 2): the email leads to the same identity, so the
  member's key exists and no member is created (ADR-012 decision 11, amended 2026-11-22; a key since
  2026-12-11):
  - a member who joined, or is inactive: nothing is sent; the form says "already a member";
  - an `INVITED` member who has not joined: the invitation is sent again with a new token, and the
    previous one is marked `superseded`, so its link stops working;
  - a member held by the tour: their invitation is sent, as at the end of the tour.
- **A resend within 24 hours** of the member's last invitation: refused with `409`
  `invitation_recently_sent` and the time the next one is allowed (decided 2026-11-23).
- **The link expired, was superseded or was already used** (step 13): a clear error; the administrator
  can resend it.
- **Ana registered with another address** (step 13): the acceptance is refused, and the screen explains
  it and offers to sign in with the invited address. No person is created on her behalf.
- **The people limit is full** (step 13): the counter's condition fails, nothing is written, and the
  screen says the organization must free a seat or pay.
- **Ana already has an account** (step 2): the lookup returns her identity and `personId`, nothing is
  created in Cognito, and step 3 sends the notifications module's email instead
  ([ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md) decision 8).
- **Ana never uses her account**: once her invitations have all expired, the account and its identity are
  removed ([ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md) decision 7; the mechanism is open).
- **The email bounces** (step 4): for the notifications module's email `deliveries` records it, and how
  the members screen shows it is an open item of
  [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md); Cognito's own message is
  outside `deliveries`.
- **The stream consumer fails** (step 3): it reports the failed record, which is retried and then kept
  in its dead-letter queue; notifications deduplicates by `invitationId`, so a retry never sends twice,
  while a retried Cognito resend sends a new temporary password that replaces the previous one.
- **Ana signs in without the link** (with the temporary password from the email): she lands on the
  person screen and then the organization screen; telling her an invitation awaits is a later option
  (ADR-012 open item 5).

## Related Decisions

- [BDR-005](../business-decisions/BDR-005-mvp-first-steps.md) decisions 4 and 5: adding members, one per
  person, resends.
- [ADR-023](../decisions/ADR-023-members-are-persons-and-invitations-provision-the-identity.md): the
  invitation creates the account and identity; Cognito's invitation with a temporary password.
- [ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decisions 6, 11 and 15: the
  context, invitations and the derived token, members and joining.
- [ADR-019](../decisions/ADR-019-notifications-module-command-queue-ses.md): how the email is sent.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decisions 4
  and 6j: events from the table stream; identities created with the `auth` code (no shared library until
  the mobile app, decided 2026-12-13).
- [`flows/onboarding.md`](onboarding.md): registration and the person step, which this flow reuses.

## Sources

- Amazon Cognito developer guide —
  [the authorize endpoint](https://docs.aws.amazon.com/cognito/latest/developerguide/authorization-endpoint.html)
  and [managed login endpoints](https://docs.aws.amazon.com/cognito/latest/developerguide/managed-login-endpoints.html)
  (`login_hint`); AWS re:Post —
  [Cognito managed login doesn't seem to support login_hint](https://repost.aws/questions/QUeQyjJvFRSbeCwq2NS5rBMg/cognito-managed-login-doesn-t-seem-to-support-login-hint).
- DynamoDB developer guide —
  [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html).
- A third-party post —
  [Tenant-bound magic links for SaaS invites](https://dev.to/sophiax99/tenant-bound-magic-links-for-saas-invites-5g84).
- The AVL-46 research of 2026-11-22 and 2026-11-23, whose invitation diagram this flow transcribes.
