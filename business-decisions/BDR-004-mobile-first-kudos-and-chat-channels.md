---
type: bdr
scope: business
section_path: business-decisions
last_updated: 2026-11-18
status: proposed
tags: [kudos, mobile, ux, slack, teams, channels, notifications, realtime]
related_docs:
  [
    business-decisions/README.md,
    business-decisions/BDR-001-kudos-recognition-rules.md,
    business-decisions/BDR-003-plans-priced-per-person.md,
    decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
  ]
---

# BDR-004: The mobile app is the main place to give kudos — as easy as a like — and Slack and Teams let people give one without leaving the chat

**Status:** Proposed
**Date:** 2026-11-17
**Supersedes:** —

> AI-drafted on 2026-11-17 from the author's decisions of that day. A named human must own this record
> before it is accepted.
>
> **Revised the same day** (still `proposed`): the author decided that the mobile app comes **later**, and
> that a desktop app is to be evaluated as another option (decision 5, open item 5). Decisions 1–4 keep
> describing the experience to aim for. Open item 1 is answered: a new kudo keeps its message, and the
> one-tap gestures are the like and the high five (decision 2).

## Context

Recognition only works if giving it costs almost nothing: the moment a colleague helps is the moment to
recognise them, usually away from a desk. The tools that compete on price live **inside the chat**:
Matter, HeyTaco and Disco cost $1–3 per person, including Slack
([BDR-003](BDR-003-plans-priced-per-person.md)). The author wants the act of giving to feel like a "like"
on a phone, and writing a message, when wanted, to be just as easy.

## Decision

1. **The mobile app is the primary tool for giving kudos.** Its experience is designed first, and the web
   follows. The web remains the home of administration: values, quota, members and analytics.
2. **Giving a kudo is as quick as a like.** Choosing the person or people and an active value and sending
   takes a few taps, and writing the message is short and assisted. A new kudo always carries its message
   ([BDR-001](BDR-001-kudos-recognition-rules.md) rule 1). The one-tap gestures act on an existing kudo
   (rule 7): the **like**, and the **high five**, which repeats that kudo, with its value and its message,
   from one more sender (decided 2026-11-17).
3. **The recipient learns at once,** through a push notification and the app's live feed.
4. **Slack and Teams are channels to give a kudo directly to a person without leaving the chat.** The
   same rules apply: active values, quota, one kudo per recipient
   ([BDR-001](BDR-001-kudos-recognition-rules.md)). They are sold as the integrations add-on
   ([BDR-003](BDR-003-plans-priced-per-person.md) decision 3).
5. **Sequencing: the web first, the mobile app later** (decided 2026-11-17). The responsive web is the
   first client, so the quick kudo of decision 2 is designed to work on a phone's browser too. The mobile
   app and its public entry are built when the author schedules them; a **desktop app** is evaluated as
   another option before then (open item 5).

## Alternatives Considered

### Alternative A: Web first, mobile later

- **Description:** Build the web experience first and add the app afterwards.
- **Pros:** One client to build at the start, and the web already exists.
- **Cons:** It puts the act of giving behind a desk, where recognition happens least.
- **Rejected because:** The product's value is the frequency of recognition, and that happens on the
  phone.

### Alternative B: Chat-only (a Slack or Teams app as the product)

- **Description:** Recognition lives only in the chat tool, like Matter or HeyTaco.
- **Pros:**
  - The lowest friction for companies that live in Slack.
  - The cheapest to build.
- **Cons:**
  - It excludes companies and people without Slack or Teams, which is common in Spanish SMEs and frontline
    staff.
  - It competes head-on at $1–3.
- **Rejected because:** The chat is a channel, not the product.

## Consequences

### Positive

- Giving recognition is possible wherever the moment happens.
- The chat channels widen reach without becoming the product.

### Negative

- **The mobile entry will move onto the critical path** when the app is scheduled (decision 5). It
  covers the public API, the mobile sign-in and push notifications. [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) planned to
  build the public entry only with the mobile app, and its open item 4 is how the mobile app signs in.
- **Two more clients** (Slack, Teams) must apply the same rules as the app.

### Constraints Introduced

- Every rule of [BDR-001](BDR-001-kudos-recognition-rules.md) is enforced by the API, never by a client.
  The app, the web, Slack and Teams are equal callers.
- A chat channel needs its users linked to members of the organization (for example by verified email)
  before it can give a kudo.

## Open items before acceptance

1. ~~Is the message optional?~~ — **No**, answered on 2026-11-17: a new kudo always carries its message,
   and the one-tap gestures are the like and the high five on an existing kudo (decision 2).
2. **Should giving kudos from Slack be included** in paid plans, and only advanced features be the
   add-on? Chat-native competitors include Slack in their $1–3.
3. **When does Teams arrive** relative to Slack?
4. **The architecture to realise this is still to write.** It covers the mobile entry and its sign-in,
   push notifications, the live feed (AppSync Events,
   [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 7)
   and the chat apps' identity linking.
5. **A desktop app as an option** (raised by the author on 2026-11-17). To evaluate against the mobile
   app and the chat channels: what it adds over the web and Slack or Teams on a desk (a tray shortcut,
   desktop notifications), and whether it can reuse the web's session or needs the public entry like the
   mobile app.

## Realized By (Architecture Decisions)

- [ADR-007](../decisions/ADR-007-api-entries-cloudfront-waf-http-apis.md) — the public entry for the
  mobile app.
- [ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) — real-time
  push (decision 7), the auth component shared with the mobile entry (decision 6b), and how the mobile
  entry creates its users' identities: in-process with the shared `auth` library (decision 6j).
- _To be written:_ the mobile sign-in, push notifications, and the Slack and Teams apps.

## References

- [Matter: Slack apps for employee recognition 2026](https://matterapp.com/blog/slack-apps-for-employee-recognition);
  [Matter: recognition for Slack and Teams](https://matterapp.com/blog/best-employee-recognition-software-slack-teams);
  [HeyTaco vs Achievers](https://heytaco.com/alternatives/achievers);
  [Springworks: Slack recognition apps](https://www.blog.springworks.in/best-slack-employee-recognition-apps/).
