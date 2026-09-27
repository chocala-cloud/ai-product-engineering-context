# CLAUDE.md

This file exists only so Claude Code automatically picks up this repository's agent guidance.

**The canonical, tool-agnostic entry point is [`AGENTS.md`](AGENTS.md) — read it first.**

Per [`methodology/ADR-008-agents-md.md`](methodology/ADR-008-agents-md.md) there is exactly one
source of orientation for AI assistants (`AGENTS.md`); any tool-specific file (this one) must be a
**thin pointer, never a forked copy**. Do not add guidance here — update `AGENTS.md` instead, so the
two never drift.

Other assistants (Cursor, Codex, Copilot, Gemini CLI) read `AGENTS.md` natively and need no pointer file.
