# AgSDL agent instructions

Distribution v0.6.0 ships the AgSDL 0.5.0 language edition with contract
marker `agsdl-0.5.0`, project format 2 and archive format 2.
Distribution candidate 0.7.0rc1 targets the proposed AgSDL 0.6.0 contract
`agsdl-0.6.0` with the same project and archive formats. Decision 0025
awaits separate maintainer review. The candidate is unpublished.
Keep 0.4.0 and 0.5.0 readable.
Earlier editions remain in their tags.
Do not describe AgSDL as stable.

## Read before changing the project

- `docs/scope.md`: what belongs in this repository.
- `spec/README.md` and the chapter you touch. The specification is the source
  of truth; the schema, validator, examples and modules follow it.
- `docs/decisions/` before revisiting a recorded decision.
- `spec/open-questions.md` before proposing anything listed there.
- `CONTRIBUTING.md` for the kinds of change and the writing rules.

## Rules

- Keep the specification, `schema/agsdl.schema.json`, `tooling/agsdl/`,
  `conformance/` and `examples/` consistent in the same change.
- Harness modules describe what a harness does today, with sources. Never
  invent a harness feature, and never mark support native without evidence.
- The flow links missions; planning, executing and checking a mission happen
  inside one agent. Do not model phases of one mission as steps.
- Write repository documentation in English. Do not commit plans, logs or
  session notes.
- Keep the primary checkout on `main`. Use separate worktrees for work
  branches. Follow [GitHub Flow](CONTRIBUTING.md#github-flow) and keep each
  commit to one reviewed step.

## Completion criterion

Run `./scripts/check.sh` after any change. A step is complete only when it
passes and the diff contains no unrelated changes.
