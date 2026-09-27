# Data Models — arc42 §5 (Building Blocks)

Core domain entities, their relationships, and the **business meaning** of their fields and states. The business meaning is authored here; the mechanical schema (columns, types, migrations) lives in the code and is **referenced, not copied** ([ADR-013](../methodology/ADR-013-content-origin.md)).

- One entity (or tightly-related cluster) per file. Use [`_template.md`](_template.md).
- Define lifecycle states using the same terms as the [glossary](../glossary/README.md) (the relevant bounded context's file).
- Capture relationships and invariants that are not obvious from the schema.
