# Agent Prompts (optional)

If the organization runs prompt-driven agents or agentic workflows, version their
**system prompts** here, as `prompts/<agent>/system.md`, reviewed via PR like code.
The consuming runtime logs the prompt file's Git commit SHA on use, creating an
auditable trail from every output back to the exact prompt version ([ADR-010](../methodology/ADR-010-prompts-versioned-git.md)).

If you do not run agents, this folder stays empty. Use [`_template.md`](_template.md)
as the starting point for a new agent prompt.
