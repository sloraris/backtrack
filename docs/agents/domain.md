# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`CONTEXT.md`** at the repo root: the project's glossary.
- **`docs/adr/`**: read ADRs that touch the area you're about to work in.
- **`docs/design.md`**: how Backtrack works today. Its Decisions table holds the decisions made before `docs/adr/` existed;
  treat its rows like ADRs. Record new decisions in `docs/adr/`, and keep the rest of the design doc current.

If any of these files don't exist, **proceed silently**. Don't flag their absence; don't suggest creating them upfront. The `/domain-modeling` skill (reached via `/grill-with-docs` and `/improve-codebase-architecture`) creates them lazily when terms or decisions actually get resolved.

## File structure

This is a single-context repo:

```
/
├── CONTEXT.md
├── docs/
│   ├── design.md
│   └── adr/
│       ├── 0001-short-title.md
│       └── 0002-another-title.md
└── src/
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the term as defined in `CONTEXT.md`. Don't drift to synonyms the glossary explicitly avoids.

If the concept you need isn't in the glossary yet, that's a signal: either you're inventing language the project doesn't use (reconsider) or there's a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts

If your output contradicts an existing ADR, surface it explicitly rather than silently overriding:

> _Contradicts decision 8 (no database dumps), but worth reopening because…_
