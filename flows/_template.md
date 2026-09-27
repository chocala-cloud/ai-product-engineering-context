---
type: flow
scope: system-wide
section_path: arc42/§6-runtime
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# Flow: [Name]

## Summary

One paragraph: what this flow accomplishes from the user's perspective.
This paragraph must be self-contained — an agent retrieving this chunk
should understand the flow's purpose without reading any other document.

## Actors

Who or what participates in this flow (users, services, external APIs).

## Repositories Involved

| Repository   | Role in this flow         |
| ------------ | ------------------------- |
| service-name | What it does in this flow |

## Preconditions

What must be true before this flow can start.

## Step-by-Step Flow

1. [Actor] does [action]
2. [Service] receives [input] and does [processing]
3. [Service] calls [external API / other service] via [protocol]

For each step, specify:

- The protocol used (gRPC, GraphQL, REST, event)
- The data exchanged (request/response shape at a business level)
- Authentication context (user JWT, machine JWT, session cookie)

## Data Exchanged

What data moves between services at each step.
Include contract references (endpoint names, gRPC service/method, GraphQL operation) where applicable.

## Edge Cases and Error Handling

What happens when things go wrong at each step.
For each error scenario, describe:

- What triggers it
- Which service detects it
- How it's communicated to the user
- Whether retry is possible

## Related Decisions

- ADR-NNN: [relevant decision and why it's relevant]
