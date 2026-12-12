# Integrations — arc42 §3 (Context)

External systems the platform integrates with: what they are, how we authenticate, which endpoints we use, how their entities map to ours, and known limitations.

- One integration per file. Use [`_template.md`](_template.md).
- **Reference the external contract**, do not copy it ([ADR-013](../methodology/ADR-013-content-origin.md)).
- Capture the non-inferable signal: quirks, rate limits, mapping gotchas — not a transcription of their docs.

## Documents

- [Amazon Cognito](amazon-cognito.md) — the identity provider: managed login (Hosted UI), the shared User Pool owned by `cdk-platform-infra`, one app client per consumer, the OAuth 2.0 flow and the `auth.<zone>` custom-domain requirements.
- [Amazon SES](amazon-ses.md) — the email the platform sends: Cognito's codes today, the notifications module's emails (target); the identity, its limits and the sandbox.
