---
type: integration
scope: system-wide
section_path: arc42/§3-context
last_updated: YYYY-MM-DD
status: needs-review
tags: []
related_docs: []
---

# Integration: [Name]

## Summary

What this external system is and why the system integrates with it.

## Authentication

How we authenticate with this external system (API key, OAuth2, etc.).
Include where credentials are stored and how they are managed.

## Endpoints Used

| Endpoint         | Method | Purpose             | Rate Limits |
| ---------------- | ------ | ------------------- | ----------- |
| /api/v1/resource | GET    | Fetch resource list | 100/min     |

## Data Mapping

How external entities map to our domain entities:

| External Entity | Our Entity     | Mapping Notes                                      |
| --------------- | -------------- | -------------------------------------------------- |
| External Thing  | Internal Thing | Name maps directly; address requires normalization |

## Sync Strategy

How and when data is synchronized:

- Frequency
- Direction (inbound, outbound, bidirectional)
- Conflict resolution
- What triggers a sync

## Known Limitations

Quirks, bugs, or limitations of the external API that affect us.

## Related Decisions

- ADR-NNN: [relevant decision]
