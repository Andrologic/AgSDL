# 0025. A relative wait within a run

**Proposed for AgSDL 0.6.0.** The published contract remains 0.5.0.
The change requires review by a maintainer other than its author under
[Governance](../../GOVERNANCE.md#decisions).

[Issue 22](https://github.com/Andrologic/AgSDL/issues/22) asks how to
check replies two days after an application. A scheduled launch with a
receipt as input works when a new run is appropriate. Keeping the review
and the delayed check in one original join otherwise needs an external
coordinator to collect both results and cancel the launch on failure.

The [relative wait](../../spec/flow.md#wait) keeps that join, the original
output and the authority behind the default message. The host owns the
timer. An approval would ask someone to make a decision. A command that
sleeps would consume an executor slot and rely on a live process.

The proposal uses elapsed wall time from activation. A slow send does not
shorten the delay. A restart does not extend it. A host that lacks the
required recovery capability can refuse the document before work starts.
[Decision 0020](0020-run-cancellation-and-recovery.md) still governs
uncertainty about other work. Recording a wake does not establish that an
external service accepted an operation.

Dates, recurring schedules, external events and manual early release
would each need their own ordering and cancellation rules. They remain
outside this proposal. No new harness property or command recovery field
is needed. Earlier readers reject the new contract. Projects and archives
keep format 2 because the declaration travels in the document and no
execution state travels in the snapshot.
