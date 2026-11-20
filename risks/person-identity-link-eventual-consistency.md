---
type: reference
scope: system-wide
section_path: arc42/§11-risks
last_updated: 2026-11-20
status: needs-review
risk_status: mitigating
severity: medium
owner: "@avila-labs-dev/platform"
tags:
  [
    risk,
    onboarding,
    eventual-consistency,
    dynamodb-streams,
    eventbridge,
    polling,
  ]
related_docs:
  [
    risks/README.md,
    decisions/ADR-017-function-granularity-and-cross-boundary-communication.md,
    patterns/communication-across-boundaries.md,
    decisions/ADR-012-organizations-resolved-by-authorizers.md,
    flows/onboarding.md,
  ]
---

# Linking a new person to its identity is asynchronous, so the onboarding polls

> `status` is `needs-review`: AI-drafted from the code on 2026-11-16; awaiting a named human's curation
> (ADR-015).

**Status on 2026-11-20: mitigating.** AVL-16 derives `personId` when the identity is created, and AVL-21 (`cdk-modulith-core#16`) creates the person in one idempotent conditional write on that key and removes the link: the stream, the pipe, `person.created`, the queue and `link_person_to_identity`. Nothing is eventually consistent any more. What remains is the web, which still polls for the link (AVL-25).

When a person is created, `cdk-modulith-core` links it to its identity through five asynchronous hops: the
`persons` table's stream, an EventBridge Pipe, the platform bus, an SQS queue and the
`link_person_to_identity` function
(`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/person_stack.py`,
`${AVILA_REPOS_ROOT}/cdk-modulith-core/infra/stacks/identity_stack.py`).

The web cannot know when the link lands. It calls `POST /auth/refresh` repeatedly and shows a "Try again"
button
(`${AVILA_REPOS_ROOT}/web-subscriptions/apps/subscriptions/src/adapter/inbound/ui/person-form.tsx`).
Failed links go to a dead-letter queue that raises no alarm.

- **Risk:**
  - Eventual consistency leaks into the interface, for an invariant the user waits for.
  - The pattern will be copied to the next cross-module invariant: organization plus owner membership,
    accepting an invitation.
- **Impact:** A slower and more fragile onboarding. Users can be stuck silently when a message dead-letters.
- **Mitigation / owner:** Owner: whoever owns `cdk-modulith-core`.
  - With `personId` derived from `identityId`
    ([ADR-012](../decisions/ADR-012-organizations-resolved-by-authorizers.md) decision 3), no link is
    needed. Creating a person becomes one conditional write in `persons`.
  - Remove the pipe, the link function and the web's polling
    ([ADR-017](../decisions/ADR-017-function-granularity-and-cross-boundary-communication.md) decision 6c,
    agreed 2026-11-16).
  - Until then, alarm on the dead-letter queue.
  - Rule: [`patterns/communication-across-boundaries.md`](../patterns/communication-across-boundaries.md).
