# Quickstart

Start with [change-review](../examples/argentic/README.md#run-the-human-review)
for a runnable human approval flow without a model provider. See the
[host catalogue](../examples/argentic/README.md#validate-with-the-host-catalogue)
before trying the agent examples.

The rest of this guide writes a small AgSDL document, validates it, and reads the
diagnostics. You need Python 3.9 or newer. Run the commands from `tooling/`.

## 1. One agent

Create `/tmp/hello.json`, outside the repository:

```json
{
  "contract": "agsdl-0.7.0",
  "id": "hello",
  "agents": {
    "helper": {
      "harness": "claude-code",
      "instructions": "Answer questions about this repository. Do not change files.",
      "permissions": "read-only"
    }
  }
}
```

```sh
python3 -m agsdl /tmp/hello.json
```

```text
/tmp/hello.json: valid (0 errors, 0 warnings)
```

This document has no flow. It defines one agent that a host can start and send
messages to. `harness` says which program runs the agent; the validator checks
the agent against the
[Claude Code module](../harnesses/claude-code/module.json).

For completion and checks while you type, add the schema at the top of the
document, in any editor that reads JSON Schema:

```json
"$schema": "https://raw.githubusercontent.com/Andrologic/AgSDL/v0.7.0/schema/agsdl.schema.json",
```

Until the tag is available, use the [local schema](../schema/agsdl.schema.json).

## 2. A diagnostic

Ask for an effort level Claude Code does not have:

```json
"model": { "name": "example/large", "effort": "extreme" }
```

```text
/tmp/hello.json: invalid (1 errors, 0 warnings)
  error    HARNESS_VALUE            /agents/helper/model/effort  claude-code accepts low, medium, high, xhigh, max; got 'extreme'
```

Each diagnostic gives its severity, a code, where it is, and what to fix.
Errors make the document invalid; warnings do not. The model name itself is
never an error: models change too fast for a list, so the host checks it when
it launches the document.

## 3. A flow

Add a writer and route the work between the two agents. Replace the content
of `/tmp/hello.json` with:

```json
{
  "contract": "agsdl-0.7.0",
  "id": "hello",
  "agents": {
    "writer": {
      "harness": "codex",
      "instructions": "Write the requested document in docs/.",
      "permissions": "workspace"
    },
    "helper": {
      "harness": "claude-code",
      "instructions": "Review the document. Choose ready or revise, and explain why.",
      "permissions": "read-only"
    }
  },
  "flow": {
    "entry": "write",
    "steps": {
      "write": { "type": "agent", "agent": "writer", "next": "review" },
      "review": {
        "type": "agent",
        "agent": "helper",
        "instance": "new",
        "next": { "ready": [], "revise": "write" }
      }
    }
  }
}
```

- The keys of `review.next` are the reviewer's **choices**. The reviewer
  submits one with the `agsdl_submit_result` tool, and the flow follows it.
- `"instance": "new"` gives the reviewer a fresh conversation for each review.
  The writer keeps one conversation. On `revise`, the writer receives the
  reviewer's explanation in `resources.text` and continues the same mission.
- `"ready": []` ends the run.

## 4. Draw it

```sh
python3 -m agsdl.mermaid /tmp/hello.json
```

```mermaid
flowchart LR
  start(( )) --> s0
  s0["write"]
  s1["review"]
  s0 --> s1
  finish((("end")))
  s1 -- ready --> finish
  s1 -- revise --> s0
```

The renderer draws the authored steps and routes. A choice whose route is
empty leads to the end.

## Previewing an in-run delay

The [delayed check](../examples/delayed-check.json) uses 0.7.0.
From `tooling/`, run `python3 -m agsdl ../examples/delayed-check.json`.
This validates the document without starting a timer or contacting the
illustrative MCP server. Execution requires a host that supports
[durable waits](../spec/flow.md#wait) and MCP calls.

## Moving a document from 0.5.0 to 0.7.0

If you tried the unpublished `agsdl-0.6.0` draft, change its marker to
`agsdl-0.7.0` in the document or project manifest and validate again.
Repack archives from the updated project. The wait syntax is unchanged.

Keep the original file. In a copy, change `contract` to `agsdl-0.7.0`
and point your editor at the local 0.7.0 schema. Distribution v0.6.0
contains the 0.5.0 language. Validate the copy with this checkout before
adding a wait. Two checks affect documents even without a wait.

- If `each` reads a result through a join, every known type at that path
  must be an array. A [branch returning a string](../conformance/0.7.0/cases/wait-join-mixed-type.json)
  now causes `MESSAGE_PATH`. Have that producer return a one-element array
  and update its result schema, or handle the string before the join.
- If any target uses `"each": ["instructions"]`, the instructions for that
  choice are a list. For each worker, omit the message to use the default
  prompt or select `"prompt": {"from": ["item"]}`. Selecting the entire list
  as one prompt causes `MESSAGE_PATH`. A sibling can now read
  [one instruction by index](../conformance/0.7.0/cases/wait-instructions-index.json)
  in a resource, even through a wait. Check that the index exists at run time.

Before running a copy with a wait, confirm the host can restore the deadline
and any conversations the remaining steps need. Project and archive format 2
carry the document. Restarting a running timer requires the host's own state.

## Choosing a host

To run a complete AgSDL 0.5.0 document right away, try the
[Argentic examples](../examples/argentic/README.md). Start with a human
review, then add a model provider to draft and check release notes.

The flow in step 3 needs a host that can run both Codex and Claude Code. The
[Argentic standalone host](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#support-matrix)
supports Codex, Argentic and human approvals for AgSDL 0.5.0.
To run step 3 on that host revision, change the contract to `agsdl-0.5.0`
and remove the optional `$schema` field. The example uses no waits.
To use Codex for both agents, change `agents.helper.harness` to `"codex"`
in the document from step 3. Keep the helper's `read-only` permissions
and the review step's fresh instance. Validate the edited file again
with `python3 -m agsdl /tmp/hello.json`.

Follow the [host setup instructions](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#build-and-open)
to configure Codex, the workspace and the host policy. The host checks
the actual environment before it starts a run.

## Next

- The [run input walkthrough](run-input.md) previews MCP arguments locally
  with a sample launch value and review result.
- The [examples](../examples/README.md) show parallel reviews, one worker
  per file, steering, calls, approvals and compositions.
- The [specification](../spec/README.md) defines every field.
