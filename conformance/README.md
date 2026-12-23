# Conformance

Cases are documents with the diagnostics a validator must report. Run
scenarios are scripted runs with what a host must do. They let another
implementation check that it reads and runs the contract declared by each document.

The original cases and run scenarios exercise AgSDL 0.4.0. The
[additional cases](0.5.0/expected.json) use the same modules and diagnostic
rules. They cover [declared run input](#declared-run-input), closed MCP
objects, [version ranges](../spec/harnesses.md#static-version-ranges),
routes, approval messages and selections on both editions of agent results.
A selection that no admissible enum member can supply gives `MESSAGE_PATH`.
One member must contain the whole path. For a fan-out, any element can
supply `item`.

The [0.6.0 cases](0.6.0/expected.json) cover wait durations, routes,
selection paths and prompts. They include rejection of `wait` under the
two earlier markers. The [wait scenarios](0.6.0/runs/) separately check
host behavior on a [simulated clock](#replaying-waits).

Each [launch](0.5.0/launches.json) names a document in `0.5.0/cases/`.
An absent `input` member means omission, distinct from JSON null. Compare
the number of entry calls started and either their resolved arguments or
the failure code and JSON pointer. The reference test stops at argument
resolution. A host should count actual dispatches using a test executor.

The [execution profiles](profiles/README.md) describe four checks for a
single host. The relay uses two harnesses that exchange roles on that host.

## Implementation coverage

The [Python validator](../tooling/README.md) and
[Argentic Core](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-core/README.md)
agree on validity and the sets of error and warning codes for all 147
original static cases, using the same two modules.

These implementations share a lineage. Macro's
[port notice](https://github.com/Andrologic/Macro/blob/b040c0b76d96e302f895fc23df7b7834a5c892dc/src/vendor/agsdl/NOTICE.md#L50-L53)
identifies the Python validator as the source for its browser checker.
Macro then [ported that checker to Rust](https://github.com/Andrologic/Macro/commit/f1567018c8b633312bdf9934b25c56ed6a515298).
Argentic [imported the Rust crates](https://github.com/Andrologic/argentic/commit/3cdf760b88f96dbbba009ce9c460c248333f71f7).
Their agreement provides regression evidence. A release claim of
independence needs a [separate review](../GOVERNANCE.md#independence-evidence).

With simulated executors, the [Argentic engine](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/src/engine/host/conformance/mod.rs#L1621-L1694)
matched the expected results of 49 original 0.4.0 scenarios. Its
test driver skips [restart-resumes-run](runs/restart-resumes-run.json)
because the engine cannot resume a running call after a host restart.
Replay tests routing and recovery. The [standalone host profile](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#support-matrix)
lists the executors available for real runs.

Argentic revision `24f3e2d` bundles an older copy of the corpus. Its
[validator test](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-core/tests/conformance.rs#L115-L129)
handles the old contract case separately, and its replay adjusts three
steer expectations. When testing this tree, compare the reports and
deliveries directly with the files here.

## Compare validator reports

Pin the AgSDL revision and both validator revisions. Use the same checkout
for both runs. Read the original bytes of every file in `conformance/cases/`,
`conformance/0.5.0/cases/` and `conformance/0.6.0/cases/`, including malformed
inputs. Supply only the two modules under `conformance/modules/`. Disable
host extensions.

Collect a JSON object from each validator. Each key is the repository-relative
path with forward slashes, such as `conformance/cases/parallel-join.json`.
Each value is the corresponding [report](../spec/validation.md#report).
Keep the original reports for review. An adapter may package the reports
without changing their contents.

From the repository root, produce the Python reports and compare them
with a second set saved at `$OTHER_REPORTS`. The reference command exits
with status 1 because the corpus includes invalid documents.

```sh
reports=$(mktemp -d)
PYTHONPATH=tooling python3 -m agsdl --json --modules conformance/modules \
  conformance/cases/*.json conformance/0.5.0/cases/*.json \
  conformance/0.6.0/cases/*.json > "$reports/python.json" \
  || test "$?" -eq 1
python3 scripts/compare-validators.py "$reports/python.json" "$OTHER_REPORTS"
```

The [comparison command](../scripts/compare-validators.py) checks each
validator separately against all three expectation files. A shared error fails
both sides. It also compares the reported contracts and joins, separately
from the [case criteria](#cases). For codes present on both sides, it lists
different sets of JSON pointers without failing the comparison. Wording and
diagnostic order do not affect the result.

Exit status 0 means both checks passed. Status 1 reports a failed expectation
or a contract or join difference. Status 2 indicates unusable input, including
missing, unexpected or duplicate case keys. The command cannot establish
which code produced the reports. Follow the
[independence review](../GOVERNANCE.md#independence-evidence) before counting
implementations toward a release.

## Cases

| Path | Content |
| --- | --- |
| `cases/*.json`, `0.5.0/cases/*.json`, `0.6.0/cases/*.json` | One document per case. Some are deliberately not valid JSON. |
| `expected.json` beside each `cases/` | The sorted, distinct error and warning codes for each case. Some entries also have a description. |
| `modules/` | Two fictional harness modules, `example` and `limited`, used by the cases. |

A case passes when a validator, using the modules in `modules/` only, reports
exactly the expected set of error codes and the expected set of warning
codes. A document is valid when it has no error. Paths and messages are not
compared: implementations may word and locate diagnostics differently.

[`shape-wrong-contract`](cases/shape-wrong-contract.json) uses the unknown
marker `agsdl-unknown`. This checks rejection of an unrecognized marker
without requiring a reader to reject a published edition it supports.

The reference validator runs every case in its tests:

```sh
cd ../tooling
python3 -m unittest discover -s tests
```

To see one case's diagnostics:

```sh
python3 -m agsdl --modules ../conformance/modules ../conformance/cases/join-open-fork.json
```

When you add a case, give it a name that says what it tests, add its
expectation, and keep it as small as the rule allows.

## Run scenarios

Cases check what a validator reports. Run scenarios check what a host does:
each one scripts a run of a valid document and states what the specification
requires of the host in it. This repository runs no flow. Its tests check that
each scenario is well formed, that its document is valid, and that every step
it names exists. They also flag impossible prompt expectations on direct
agent routes with a single source. A host checks itself by replaying the
scenarios.

| Path | Content |
| --- | --- |
| `runs/*.json`, `0.6.0/runs/*.json` | One scenario per file, following the [scenario schema](../schema/run-scenario.schema.json). |

A scenario has a `document`, a path relative to this directory or the
document itself, a `timeline` and an `expect`. Supply `input` for a flow
with declared input. Otherwise the scenario may include an `entry` message.

### Replaying the timeline

For replay, configure the host to use each fan-out's declared
`concurrency` without lowering it. When the document omits `concurrency`,
the replay has no fan-out limit. For example, `fanout-keep.json` checks
that both items are running and then ends item 1 first. This setup is
specific to replay. In ordinary runs, the
[fan-out rules](../spec/flow.md#fan-out) allow the host to lower the limit.
If a host cannot use the replay setup, report the affected scenario as
not run.

The host starts the run with the supplied input or message, then takes the events in
order. Before each event, and after the last one, it does everything it can
without a further event: it routes outputs, starts and cancels works, decides
joins and answers expired requests. Then:

| Event | Meaning |
| --- | --- |
| `{ "work": "fix", "returns": {...} }` | The running work of `fix` ends with this output, an agent's or an approval's. |
| `{ "work": "tests", "command": { "exitCode": 1, "stdout": "...", "stderr": "..." } }` | The command of the call ended so. The host derives the call's output. |
| `{ "work": "open-issue", "tool": { "content": {...}, "isError": false } }` | The MCP tool of the call returned this result. |
| `{ "work": "fix", "fails": "AGENT_FAILED" }` | The work fails with this code. |
| `{ "work": "release", "request": "ask" }` | The work opens a request that the host puts to a person: an `ask`, a `plan` or a `question`. |
| `{ "work": "release", "answer": "yes" }` | A person answers the work's oldest open request. |
| `{ "steer": { "to": "signal", "nth": 1, "outcome": "received" } }` | Resolve the indicated steer attempt. See below. |
| `{ "elapse": 60000 }` | That many milliseconds pass, for every work running or waiting for a person. Each time limit counts them as the specification says: `timeoutMs` not while a person is asked, `answerTimeoutMs` and an approval's `timeoutMs` only then. |
| `{ "running": [{ "step": "fix", "item": 0 }] }` | A check: exactly these works are running, or waiting for a person, now. |
| `{ "stopRun": true }` | A person requests that the host stop the whole run. The host accepts the request. |
| `{ "work": "fix", "stopped": true }` | The executor confirms that this work and all activity it started have ended after a whole-run stop. |
| `{ "hostRestart": "resume" }` | Interrupt and restart the host. The fixture makes the state and guarantees needed for continuation available, and replay exercises resumption. If a stop was committed, continue cancellation instead. |
| `{ "hostRestart": "interrupt" }` | Interrupt and restart the host with the state needed for safe continuation or recovery of a stop unavailable. |
| `{ "hostRestart": "stop-only" }` | Restart with the committed stop available but without current evidence of executor termination. A later executor event supplies fresh evidence. |
| `{ "runState": "stopping" }` | A check of the current run state. Values are `running`, `stopping` or any terminal outcome in `expect.run`. |

`work` names a step, or a composition body step by the names leading to it,
joined with `/`, such as `"review/vote"`. `item` is the index of the element
whose path runs the work, in a fan-out. An event names exactly one running
work; a host for which it names none, or several, fails the scenario. After
`stopRun`, a `stopped` event or a late work notification names a work still
awaiting stop confirmation.

A `steer` event names an attempt by destination step address and `nth`. Count
attempts to inject into current work across all paths to that step, in attempt
order, from 1. Messages that go straight to new work or wait in the queue
without an injection attempt do not count. This is a different count from
`expect.messages[].nth`.

Before replay, the test harness reads the timeline to find the attempts it
must leave pending. It acknowledges each listed attempt when the host sends
it and supplies evidence only at its matching event. An unlisted attempt
confirms receipt immediately, including in timelines with no `steer` event.
Each event identifies one previously acknowledged attempt and supplies its
evidence once. After a whole-run stop has closed the attempt, the event
records late evidence only. A late `received` event confirms delivery
before the stop and contributes to message expectations. An extra
injection for the same message fails the scenario. The event outcomes are:

- `received` confirms receipt while the targeted work still counted, even
  if the event comes after the work's completion.
- `not-received` confirms the targeted work became unavailable before
  receipt and the attempt can no longer deliver.
- `uncertain` ends the wait for evidence without establishing receipt or
  non-receipt.

A pending steer is absent from `running`. In a message expectation, a
confirmed steer counts as a delivery when the host receives confirmation,
even if a later attempt was confirmed first, and fallback counts when the queued
message starts its own work. An uncertain attempt provides no confirmed
delivery to check.

Replay confirms join and timeout cancellation immediately. For whole-run
stops, the fixture holds termination confirmation for each active agent
or call until its `stopped` event. It may deliver late notifications while
confirmation is held. Approval cancellation and withdrawal of queued work
need no executor confirmation. A compose step needs no separate confirmation
once its body has stopped. This fixture tests the host's handling of
confirmation, using simulated executor events.

Restart replay preserves the full run history for expectations such as
`starts`. For the original 0.4.0 scenarios, a host without optional
resumption can report a `hostRestart: "resume"` scenario as not run if
it has no committed stop to recover.

### Replaying waits

Use an integer clock in milliseconds, starting at zero. Only `elapse`
and `offlineMs` advance it. The fixture polls continuously while online.
Process every deadline crossed by `elapse` at its due time, including
the endpoint. Drain the resulting work before advancing further.
This polling schedule makes replay deterministic. Real hosts may wake
later. Count a wait in `starts` when activated, in `running` until it
ends, and in `cancelled` if withdrawn. It needs no executor confirmation.

| Event | Replay action |
| --- | --- |
| `{"hostRestart":"resume","offlineMs":1000}` | Shut down now. Advance the clock by 1000 ms with no polling, routing or executor events. Restore the original deadlines and process overdue waits on return. A restart without `offlineMs` takes no time. |
| `{"elapse":10,"beforeWake":"stopRun"}` | Commit a stop at the endpoint before polling waits due at that instant. Earlier deadlines still fire. |
| `{"elapse":10,"wakeAttempts":2}` | Race two wake attempts for the single activation due at the endpoint. Observe exactly one continuation. |
| `{"hostRestart":"interrupt","lostReceipt":"followUp"}` | The named call has produced its effect. Crash before recording its result. Withhold all evidence that could settle the outcome on recovery. Check the uncertainty report and count actual invocations across the restart. |

Report results separately for each host profile, including its executors
and clock. The 0.6.0 wait suite has 18 required scenarios without a
`requires` field. They include [concurrent wakes](0.6.0/runs/concurrent-wakes.json)
and [composition](0.6.0/runs/wait-composition.json). A restored terminal
run keeps its outcome and history.

Two additional scenarios apply when the profile claims the named capability.

| `requires` | Additional observation |
| --- | --- |
| [`resumeCall`](0.6.0/runs/concurrent-wakes-resume-call.json) | Reconnect to the original call after restart without dispatching it again. The executor keeps it available. |
| [`resumeSession`](0.6.0/runs/wait-composition-resume-session.json) | Restore the shared agent conversation across the offline interval. |

Report an unsupported capability separately. An interruption or a replay
that omits the restart cannot count as a pass for that variant. For
[a lost receipt](0.6.0/runs/lost-receipt.json), the simulated external
service counts effects independently of the host. A second dispatch
fails the scenario even if the host records only one start.

Also test launch refusal with the [application](0.6.0/cases/application-follow-up.json)
on a host without durable waits, and with the [duration bounds](0.6.0/cases/duration-bounds.json)
on a host unable to represent the requested deadline. Check for an
explicit refusal and zero starts or effects. These checks precede any
run. Report them separately from replay and from static diagnostics.

The [six original timelines](prototypes/wait/timelines.json) have
corresponding runs for a [late receipt](0.6.0/runs/receipt-at-five.json),
[late review](0.6.0/runs/late-review.json),
[review failure](0.6.0/runs/review-failure.json),
[overdue restart](0.6.0/runs/offline-overdue.json),
[stop before shutdown](0.6.0/runs/stop-offline.json) and
[stop at the deadline](0.6.0/runs/stop-at-deadline.json).
The repository checks the event times and expected observations against
the originals. Only replay on a host tests execution.

### Expectations

| Field | What the host must have done |
| --- | --- |
| `run` | Ended the run as `"succeeded"`, `"failed"`, `"cancelled"` or `"interrupted"`. |
| `starts` | Started exactly this many works per step. Each compose entry counts once at the compose step's address. Each body work counts at its own address, such as `review/check`. An omitted step has zero starts. A message that joins a current work with `steer` starts none. |
| `calls` | Every MCP dispatch, with exact resolved `arguments` and `atMs` since run start including downtime. Compare as a multiset. |
| `uncertain` | Exactly the works whose effects the host reports as uncertain, in any order. |
| `messages` | Delivered these messages. `nth` selects a message delivered to the step named by `to`, counting from 1 in delivery order across all paths to that step. This includes `steer` messages that join a current work. `item` selects a fan-out path. `prompt`, `resources`, `element`, the message's `item`, and `comments` are what the message holds. |
| `joins` | Made exactly these join decisions, in timeline order. Optional `atMs` checks the decision time on the same clock as `calls`. `nth` selects a decision at the step named by `join`, counting from 1 in that order. |
| `failures` | Reported exactly these failures, in any order. |
| `cancelled` | Cancelled exactly these started works under a group rule or a whole-run stop, in any order. Includes a compose step cancelled by a whole-run stop and its cancelled body works. A work that runs out of its `timeoutMs` is a failure and is omitted. |
| `answers` | Answered these requests itself, after `answerTimeoutMs`. |

Omitted fields are unchecked. An explicit `"prompt": null` checks that the
message carries no prompt. For example, in [steer-confirmed](runs/steer-confirmed.json)
the watcher returns text and the route has no explicit message. The
[default message](../spec/flow.md#messages) carries that text in
`resources.text`. Delivery by `steer` preserves this distinction.

Only the named resources and join branches are compared. An object matches
when each key it gives matches, so `{ "error": { "code": "TIMEOUT" } }`
matches any message for that error. A list matches a list of the same
length whose elements match in order. Other values match only themselves.
Parallel works may start in any order.

## Declared run input

The [venue fixture](venue-input.json) records accepted and rejected
AgSDL 0.5.0 launches. Check that the final MCP call receives both the
city supplied at launch and the reviewer's choice. The sample input
`{"city":42}` must produce `INPUT_INVALID` at `/city` before any work starts. The
[walkthrough](../docs/run-input.md) shows how to preview both cases.

## Project assembly

Opening the [review project](../examples/review-project/agsdl.json) must yield
[this document](projects/review.json) with URI paths based at the project
root. Its separate secret requirements map `issues` to `["ISSUES_TOKEN"]`.
The assembled document validates with the repository harness modules.

## Archive interchange

Pack the review project above and unpack it into a fresh directory. The
project must still assemble to the same reference document, with identical
source bytes. Adding unrelated notes beside the manifest must leave the
inventory unchanged. For the Git profile, record successive revisions of the
reviewer's instructions, export the latest snapshot with its history, and
verify that the recipient can check out the earlier instructions offline.

## Flow wait experiment

The [wait fixtures](prototypes/wait/) compare a proposed relative wait within
one run with an ordinary scheduled follow-up run. The same application
receipt and review result feed the original join in the first case. A fresh
run can produce the same combined result when an external coordinator
collects both results and cancels the scheduled launch on failure or stop.

The [test timelines](prototypes/wait/timelines.json) cover a late review,
restart after the deadline, and a committed stop or failed branch. The
simulation assumes that a follow-up and its recorded receipt commit
together. It does not test recovery when an external effect has occurred
and its receipt is lost. No fixture here changes the published contract.
See [issue #22](https://github.com/Andrologic/AgSDL/issues/22).
