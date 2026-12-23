# Changelog

Harness modules keep their own changelogs, in `harnesses/<name>/CHANGELOG.md`.

## 0.7.0 (2026-12-23)

The distribution and language versions now match. Use `agsdl-0.7.0`.
The unpublished `agsdl-0.6.0` marker is retired. Distribution `v0.6.0`
continues to identify the release containing language edition 0.5.0.
[Decision 0025](docs/decisions/0025-relative-wait.md) was accepted on 2026-12-23.
Project and archive format 2 and the four harness modules at 2.0.0
remain unchanged in version.

- The installable Python package includes the validator, renderer, schemas
  and harness modules. Use `--require-verified-harnesses` to fail a CI
  check when a module is missing. This flag does not verify installed
  harness versions.
- The validator checks selections against enumerated values and reports
  fan-out and join diagnostics in a reproducible order.

- The AgSDL 0.7.0 [wait step](spec/flow.md#wait) delays a path
  within a run. The reader, renderer and project format 2 recognize this
  edition. The 0.4.0 and 0.5.0 readers still reject waits. Hosts must check
  their ability to preserve waits before launching a document.
- [Migrating to 0.7.0](docs/quickstart.md#moving-a-document-from-050-to-070)
  changes validation even without a wait. A fan-out through a join checks
  every known producer type. Targets on the same choice agree on whether
  instructions are a list. These two changes apply only to the new edition.
- The [wait scenarios](conformance/README.md#replaying-waits) distinguish
  18 required runs from optional recovery of an active call or a shared
  conversation.
- Three [AgSDL 0.5.0 examples](examples/argentic/README.md) run on the
  standalone Argentic host. They cover human review, revisions and a
  fact check by a second agent.
- Three steer scenarios now check that the receiving agent gets the
  sender's text in `resources.text` with no prompt. The delivery rules
  are unchanged.
- The `shape-wrong-contract` case uses an unknown marker so readers that
  support AgSDL 0.3.0 can run the same case.

## 0.6.0 (2026-12-04)

This distribution ships AgSDL language edition 0.5.0 and project and
archive format 2.

- `flow.input` declares a typed launch value. The host checks it before any
  step starts and keeps the accepted value with the run. MCP arguments and
  route resources can read it independently of the preceding output.
- Format 2 projects can declare host presentation files, such as a launch
  hint, and preserve them in snapshots and Git history. Format 2 also
  carries the new document contract.
- The reference reader opens AgSDL 0.4.0 documents, format 1 packages and
  existing experimental exports. The bundled 0.4.0 schema keeps format 1
  manifests independently validatable offline.
- The portable archive reader rejects Windows device names with spaces
  before the extension. The Windows job tests this case.

## 0.5.0 (2026-11-22)

This distribution adds two formats for sharing AgSDL 0.4.0 documents.
Existing documents use the same `agsdl-0.4.0` contract and execution rules.

- A project folder uses an `agsdl.json` manifest (`agsdl-project-1`) to
  assemble agents, flows and other components from separate files. It can
  declare local MCP assets and the names of secrets its servers need.
- A portable `.agsdl` archive (`agsdl-archive-1`) carries a project snapshot
  with a file inventory and SHA-256 digests. The archive tool packs, inspects
  and restores snapshots offline. Authors can include an optional Git bundle
  of recorded project versions. Reading the current snapshot requires only Python.
- The validator and Mermaid renderer accept a project folder or archive.
  The validator reports `LIMIT` when a graph exceeds its work or nesting limit.

## 0.4.0 (2026-11-20)

Documents use `agsdl-0.4.0`. The document fields carry over from 0.3.0.
Hosts must implement the revised execution rules to accept the new marker.
The four harness modules target this edition at version 2.0.0.

- A host confirms that a steer message reached the intended work before
  counting it as delivered. It queues the message after definite non-receipt
  and reports `STEER_UNCERTAIN` when it cannot establish what happened.
- A whole-run stop withdraws pending work and ends as `cancelled` once the
  host confirms termination. A host that cannot safely continue after an
  interruption records `interrupted`. A committed stop survives a restart.
- When a stop cancels a path shared by open joins, the host stops the work
  once and accounts for the path in each affected group.
- Run scenarios specify how to count compose starts, message deliveries and
  join decisions, and how to replay fan-out concurrency and steer receipts.
- The validator returns exit code 2 for an inaccessible module directory.
  An unknown harness in a readable directory still produces a warning.
- The validator checks the index and fields of approval comments. It also
  reports `MESSAGE_PATH` when a fan-out after a join selects branch text or
  another value known to be a scalar.

Of the 16 run scenarios added or revised since the 0.3.0 tag, seven met
their expectations in the [Argentic test runtime](https://github.com/Andrologic/argentic/tree/a4d0c5713dae4d8bd040bdbf64e8942cfdc291f2)
using the pre-release inputs with the 0.3.0 marker. These were the four
shared-stop scenarios, `approval-comments`, `compose-body-failure` and
`delivery-steer`. The other nine use timeline events for steer confirmation,
whole-run stops or restarts that this revision's test driver cannot replay.

## 0.3.0 (2026-11-05)

A redesign. Documents written for 0.2 must be rewritten. See
[decision 0014](docs/decisions/0014-agsdl-0.3-model.md) for the reasons.

### Added

- Harness modules: `harness` on each agent, with modules for Codex, Claude
  Code, opencode and pi, and a diagnostic policy for unsupported,
  approximate and unverified support.
- Standard agent properties: `model`, `skills`, `mcpServers`, `permissions`,
  `results`, `plan`, `planFirst`, `completionCheck`, `maxCorrections`; and
  `harnessSettings` for settings specific to one harness.
- Permissions with actions, effects and presets, required on every agent; a
  zone made of the workspace and added `directories`, with reads outside it
  denied by default; home-relative and absolute paths in rules; and `reviewer`
  to choose whether a person or a model answers `ask` actions. Harness rules
  count for reads, writes and network access only when the agent cannot run
  shell commands. A `shell` pattern ending in ` *` covers the command with any
  arguments, none included; a module whose harness matches commands by their
  leading words says so with `"match": "prefix"`, and enforces `deny` and `ask`
  only on such patterns.
- The `agsdl_submit_result` tool and automatic corrections, bounded by
  `maxCorrections` and `completionCheck.maxFailures`.
- Instances: shared, named and `new`.
- Delivery modes `queue` and `steer`.
- Messages carried by routes, with `from` selections. What the host adds to
  a message, a fan-out's `item` and the approvals' `comments`, stays apart
  from its resources, and an agent receives the resources of its definition
  apart from those of a message.
- Results typed by media type: JSON values for `application/json` and
  `+json` types, strings for `text/*`, otherwise an absolute URI to the
  produced file.
- Agents that instruct: `instructs`, an `instructions` field in the result
  tool, and a default `prompt` on agent steps.
- Joins deduced from the graph, quorum joins, routes that leave a branch and
  close its group, `remaining` modes `stop`, `finish` and `wait` for unfinished
  branches, and all-mode joins that keep failed branches (`failures`,
  `maxFailures`, outcome `incomplete`).
- Fan-out: `each` on a route target starts it once per element of a list,
  and a join gathers the paths as one list, with each element. An empty list
  completes the join's group at once. `concurrency` caps the paths running
  at once, and `max` the elements, with the `FANOUT_LIMIT` failure.
  Each path receives its element as the message's `item`, which selections
  read; an instructing agent gives each path its own mission by submitting
  its instructions as a list.
- `minItems` and `maxItems` in value schemas.
- Calls to commands and MCP tools. A command can read its standard output
  as lines or as JSON with `parse`, giving `data.value`.
- `timeoutMs` on agent and call steps, counting machine time only, with the
  `TIMEOUT` failure; `answerTimeoutMs` on agents and MCP calls for requests to
  a person.
- A flow-level `onError`, and a failed run when a failure is not handled.
- Nested compositions with joins and parallel routes.
- Run scenarios in `conformance/runs`: scripted runs with what a host must
  do, for hosts to check themselves. The repository still runs no flow.

### Changed

- Routing after an agent always uses its choice; the choices are the keys of
  `next`.
- Approvals offer a person the choices of their `next` map and pass on the
  person's comment, in the message's `comments`. An approval's output holds
  the message it received, so the steps after it read what was approved.
- Calls route on their outcome, `passed` or `failed`. The condition step is
  removed.
- A single validator with JSON reports, and a Mermaid renderer.

### Removed

- `bindings`, `configurations`, `claims` and configuration selection.
- The `prepare` step, `decision` declarations, `steers` and acknowledgement
  states.
- Join `after`, `members`, `mode`, the join-level `accept` (now inside
  `quorum`) and the `NO_ACCEPTABLE_RESULT` error.
- Approvals that protected a named action.
- The 0.1 specification, the 0.2 `schemas/` directory (now `schema/`),
  proposals, experimental prototypes and earlier reader corpora from the
  tree. They remain in the tags below.

## Earlier editions

| Edition | Tag | Date |
| --- | --- | --- |
| 0.2.0 | [`v0.2.0`](https://github.com/Andrologic/AgSDL/tree/v0.2.0) | 2026-10-03 |
| 0.1.1 | [`v0.1.1`](https://github.com/Andrologic/AgSDL/tree/v0.1.1) | 2026-09-08 |
| 0.1.0 | [`v0.1.0`](https://github.com/Andrologic/AgSDL/tree/v0.1.0) | 2026-09-07 |
| 0.0.2 | [`v0.0.2`](https://github.com/Andrologic/AgSDL/tree/v0.0.2) | 2026-09-05 |
| 0.0.1 | [`v0.0.1`](https://github.com/Andrologic/AgSDL/tree/v0.0.1) | 2026-09-02 |
