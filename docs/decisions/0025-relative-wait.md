# 0025. A relative wait within a run

**Accepted for AgSDL 0.7.0 on 2026-12-23 by Oscar Lahaie.**
The draft used `agsdl-0.6.0`. The final marker `agsdl-0.7.0` matches
the distribution version. The wait rules are unchanged by this renaming.
The sole maintainer approved the change under the
[pre-1.0 procedure](../../GOVERNANCE.md#decisions).
[PR 42](https://github.com/Andrologic/AgSDL/pull/42) records the review
and conformance evidence. No outstanding objection was recorded.

The [migration guide](../quickstart.md#moving-a-document-from-050-to-070)
covers the stricter checks on join outputs and instruction lists. Existing
documents can keep their previous contract until they need a wait.

[Issue 22](https://github.com/Andrologic/AgSDL/issues/22) asks how to
check replies two days after an application. A scheduled launch with a
receipt as input works when a new run is appropriate. Keeping the review
and the delayed check in one original join otherwise needs an external
coordinator to collect both results and cancel the launch on failure.

The [relative wait](../../spec/flow.md#wait) keeps that join, the original
output and the authority behind the default message. The host owns the
timer. An approval would ask someone to make a decision. A command that
sleeps would consume an executor slot and rely on a live process.

The wait uses elapsed wall time from activation. A slow send does not
shorten the delay. A restart does not extend it. A host that lacks the
required recovery capability can refuse the document before work starts.
[Decision 0020](0020-run-cancellation-and-recovery.md) still governs
uncertainty about other work. Recording a wake does not establish that an
external service accepted an operation.

Dates, recurring schedules, external events and manual early release
would each need their own ordering and cancellation rules. They remain
outside this edition. No new harness property or command recovery field
is needed. Earlier readers reject the new contract. Projects and archives
keep format 2 because the declaration travels in the document and no
execution state travels in the snapshot.
