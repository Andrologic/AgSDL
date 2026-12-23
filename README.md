# AgSDL

[![Repository checks](https://github.com/Andrologic/AgSDL/actions/workflows/verification.yml/badge.svg)](https://github.com/Andrologic/AgSDL/actions/workflows/verification.yml)

AgSDL, the Agentic Systems Definition Language, describes **agents** and the
**flows** that connect them, in JSON that people and software can read,
validate and version.

A document says what each agent is, what it may do, which harness runs it,
and how work moves between agents. A harness is the program that runs an
agent: Codex, Claude Code, opencode, pi and others. One flow can mix
harnesses.

## Why

Each harness configures agents in its own format, and work between several
agents is usually wired in code. So:

- what a set of agents does, and in which order, is hidden in that code;
- moving an agent to another harness means rewriting it;
- a promise such as "the reviewer never writes" holds only if the harness can
  enforce it, and nothing checks that it can.

AgSDL puts the agents and the flow between them in one document that people
can review, tools can check and draw, and hosts can run on several harnesses.
Before anything runs, the validator checks each agent against the capabilities
declared by its harness module.

## Status

**AgSDL 0.7.0** is the language edition for documents with waits.
Use `"contract": "agsdl-0.7.0"` with the matching distribution `0.7.0`.
Project and archive formats stay at 2.

The distribution version tracks the tools, schemas and specification
shipped together. The language version tracks the rules a host executes.
They first differed when distribution `v0.5.0` added project folders and
portable archives while keeping the 0.4.0 language.

Try the
[delayed check](docs/quickstart.md#previewing-an-in-run-delay) and read the
[migration notes](docs/quickstart.md#moving-a-document-from-050-to-070).
[Decision 0025](docs/decisions/0025-relative-wait.md) records the rationale.

[Release v0.7.0](https://github.com/Andrologic/AgSDL/releases/tag/v0.7.0)
ships AgSDL language edition 0.7.0 and format 2 for
[project folders](spec/project.md) and [portable archives](spec/archive.md).
The tools also read AgSDL 0.4.0 and 0.5.0 documents, format 1 projects and archives,
and existing experimental exports.

| Language edition | Status |
| --- | --- |
| **0.7.0** | Current edition, distribution [`v0.7.0`](https://github.com/Andrologic/AgSDL/tree/v0.7.0). Adds [durable relative waits](spec/flow.md#wait). |
| 0.5.0 | Previous edition, distribution [`v0.6.0`](https://github.com/Andrologic/AgSDL/tree/v0.6.0) (2026-12-04). Adds [declared run input](spec/flow.md#declared-run-input). |
| 0.4.0 | Published edition, tag [`v0.4.0`](https://github.com/Andrologic/AgSDL/tree/v0.4.0) (2026-11-20). |
| 0.3.0 | Previous edition, tag [`v0.3.0`](https://github.com/Andrologic/AgSDL/tree/v0.3.0) (2026-11-05). |

AgSDL is not stable. Expect breaking changes until 1.0.

The [changelog](CHANGELOG.md) lists changes in each release.
You can write documents, validate them, draw their flows and check the
capabilities declared by each harness module.

## Implementations

| Kind | Implementation | Status |
| --- | --- | --- |
| Validator | [Python reference validator](tooling/README.md) | Reads AgSDL 0.4.0, 0.5.0 and 0.7.0. |
| Validator | [Argentic Core](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-core/README.md) | The Rust function `validate_document_json` reads AgSDL 0.3.0, 0.4.0 and 0.5.0. |
| Renderer | [Mermaid renderer](tooling/README.md#draw), in this repository | Included in 0.7.0 |
| Harness modules | [Codex, Claude Code, opencode, pi](harnesses/README.md) | Version 2.0.0 targets AgSDL 0.4.0. The Python validator also uses these modules for 0.5.0 and 0.7.0. |
| Host | [Argentic](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#support-matrix) | Accepts AgSDL 0.3.0, 0.4.0 and 0.5.0. The host profile lists the supported formats and executors for each edition. |

Argentic runs AgSDL flows. Applications can embed its Rust runtime or run
`argentic-host` as a separate process. [Macro embeds the runtime](https://github.com/Andrologic/Macro/blob/9e4d8e1208160aa60d4ad1a36cb2de940fd040b3/src-tauri/Cargo.toml#L55-L57).

Try the [AgSDL 0.5.0 examples for Argentic](examples/argentic/README.md).
The first flow needs only a person to review a proposed change.

The standalone host supports configured Codex and Argentic agents and
human approvals for AgSDL 0.5.0. It refuses `call` steps. A host embedding the
lower-level engine can support calls. Check the host profile before running
a valid document. See [conformance coverage](conformance/README.md#implementation-coverage)
for the scope of the validator and engine tests.

To list another implementation, open an issue. To request qualification of
a validator pair, follow the [independence review](GOVERNANCE.md#independence-evidence).

## First run

Start with [change-review](examples/argentic/README.md#run-the-human-review).
It needs two human choices at most and no model. The documents below teach
the language. A standalone host can refuse their harnesses or step types.

## A first document

A developer on Codex writes a change; a reviewer on Claude Code sends it back
until it is ready.

```json
{
  "contract": "agsdl-0.5.0",
  "id": "write-and-review",
  "title": "Write and review",
  "description": "A developer writes a change; a fresh reviewer sends it back until it is ready.",
  "agents": {
    "developer": {
      "harness": "codex",
      "instructions": "Implement the request, then run the tests.",
      "permissions": "workspace",
      "completionCheck": { "command": "npm test" }
    },
    "reviewer": {
      "harness": "claude-code",
      "instructions": "Review the change. Choose ready or revise.",
      "permissions": "read-only"
    }
  },
  "flow": {
    "entry": "develop",
    "steps": {
      "develop": { "type": "agent", "agent": "developer", "next": "review" },
      "review": {
        "type": "agent",
        "agent": "reviewer",
        "instance": "new",
        "next": { "revise": "develop", "ready": [] }
      }
    }
  }
}
```

The [example file](examples/write-and-review.json) uses the same
flow with the 0.4.0 marker. Both editions use the same routing rules.
Running this flow requires a host with both Codex and Claude Code support.

```mermaid
flowchart LR
  start(( )) --> s0
  s0["develop"]
  s1["review"]
  s0 --> s1
  s1 -- revise --> s0
  finish((("end")))
  s1 -- ready --> finish
```

Validate it with Python 3.9 or newer, without any package to install:

```sh
cd tooling
python3 -m agsdl ../examples/write-and-review.json
```

The validator checks the document and compares each agent with its
[harness module](harnesses/README.md). It never runs anything.

## What the validator catches

The reviewer is `read-only`. It may read files but cannot write or run
commands. Try changing its harness to pi.

```json
"reviewer": {
  "harness": "pi",
  "instructions": "Review the change. Choose ready or revise.",
  "permissions": "read-only"
}
```

```text
review-on-pi.json: invalid (3 errors, 0 warnings)
  error    HARNESS_UNSUPPORTED      /agents/reviewer/permissions  pi cannot enforce 'deny' for 'write'
  error    HARNESS_UNSUPPORTED      /agents/reviewer/permissions  pi cannot enforce 'deny' for 'shell'
  error    HARNESS_UNSUPPORTED      /agents/reviewer/permissions  pi cannot deny reads outside the zone; set "outside": "read" or use another harness
```

The document asks for a guarantee that pi cannot give, so the validator
refuses it, instead of letting the reviewer run with more rights than it
seems to have. The same check tells you which `deny` rules Codex can enforce,
whether a model can be the reviewer on a given harness, or which effort
levels a harness accepts.

## Where to go next

| You want to | Read |
| --- | --- |
| Write a first document | [Quickstart](docs/quickstart.md) |
| Preview a typed launch value without running agents | [Declared run input](docs/run-input.md) |
| Organize a standalone project | [Project folders](spec/project.md) and the [review project manifest](examples/review-project/agsdl.json) |
| Share a project and its versions | [Portable archives](spec/archive.md) and [CLI examples](tooling/README.md#portable-archives) |
| Understand the language | [Specification](spec/README.md) |
| See complete documents | [Examples](examples/README.md) |
| Know what a harness supports | [Harness modules](harnesses/README.md) |
| Validate or draw a document | [Tooling](tooling/README.md) |
| Test another implementation | [Conformance cases and run scenarios](conformance/README.md) |
| Find a module maintainer, review a release or appeal a decision | [Governance](GOVERNANCE.md) |
| Know what is still open | [Open questions](spec/open-questions.md) and [roadmap](ROADMAP.md) |
| Contribute | [Contributing](CONTRIBUTING.md) |

## Repository

| Directory | Content |
| --- | --- |
| `spec/` | The specification of the current edition. |
| `schema/` | JSON Schemas for documents, harness modules and run scenarios. |
| `harnesses/` | One module per supported harness. |
| `examples/` | Complete, valid documents. |
| `tooling/` | The reference validator and a Mermaid renderer. |
| `conformance/` | Test documents with their expected diagnostics, and run scenarios for hosts. |
| `docs/` | Scope, quickstart, design decisions and the release process. |

Earlier editions, their reports and their history are available from their
Git tags.

## License

AgSDL is licensed under the [Apache License 2.0](LICENSE). The copyright
notice is in [NOTICE](NOTICE).

The license grants no right to the AgSDL name. Only this repository defines
AgSDL editions, and a modified specification must use another name. A tool or
harness may say that it implements an edition, for example "implements
AgSDL 0.5.0". The [conformance cases and run scenarios](conformance/README.md)
let it check that claim.
