# Execution profiles

Run the [four checks](witnesses.json) on one host. Compare each observation
with the expected result in the fixture. For the relay, keep the same host
and swap the writer and reviewer harnesses. The documents keep their
published contract markers. The witness file has no execution authority.
Do not grant a harness additional permissions to pass a test.

| Profile | Stimulus | Compare |
| --- | --- | --- |
| Relay | Run both documents with the same input and supplied agent submissions in order. | Compare resource values after unwrapping their media types. The original change survives both reviews, feedback returns to the same writer and the reviewer starts fresh each time. |
| Human decisions | Answer by step, in either branch order. | Preserve both terminal choices and the technical verdict separately. |
| Parallel failure | Use the referenced scenario including its embedded document, timeline and expectations. | Check the failed branch, cancelled sibling, failed join and successful handler. |
| Input admission | Submit the given input to the referenced document. | Check code, pointer and zero starts. |

For the relay, try a submission missing its required result. It cannot
advance the route. Repeat the revision response three times in a separate
run. The fourth writer visit must be refused. Record the observed permission
ceiling and any attempted side effects separately from the requested preset.

Record **pass**, **fail**, **out of profile** or **untested** for each
profile. Include the document digest, platform, host and harness versions,
adapter and whether responses were scripted or real.
A partial check of message resolution alone leaves execution untested.
Scripted observations do not qualify a live adapter.
Use the [full scenarios](../README.md#run-scenarios) for additional
capabilities such as steer, quorum, recovery and stop.
