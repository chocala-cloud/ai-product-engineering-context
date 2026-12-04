---
type: data-model
scope: repo:service-name
section_path: arc42/§5-building-blocks
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# Data Model: [Entity Name]

## Business Definition

What this entity represents in the domain. Written in business terms,
not database terms. A property owner should be able to read this
paragraph and recognize the concept.

## Key Fields

| Field  | Business Meaning                  | Constraints                        |
| ------ | --------------------------------- | ---------------------------------- |
| name   | Human-readable name of the entity | Required, max 255 characters       |
| status | Current lifecycle state           | One of: active, suspended, deleted |

Do not document database column names, types, or indexes here.
Document what the fields mean in business terms and what rules apply.

## State Lifecycle

If this entity has states, describe the full lifecycle:

1. **[State A]** — What it means, how the entity enters this state
2. **[State B]** — What triggers the transition from A to B

Include a prose description of the state machine. A draw.io SVG diagram
(ADR-028) may follow as a visual aid.

## Business Rules

Constraints that are not obvious from the fields:

- "A cleaner can only have 3 active tasks simultaneously"
- "A property must have at least one connected PMS to be listed"
- These are the rules an agent needs to know to design features correctly

## Relationships

| Related Entity | Relationship | Business Meaning                  |
| -------------- | ------------ | --------------------------------- |
| User           | belongs to   | The owner who manages this entity |

## Where It Lives

Which repository owns this entity, which database schema it is stored in,
and which service is responsible for its lifecycle.
