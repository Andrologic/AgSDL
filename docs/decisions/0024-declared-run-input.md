# 0024. Declared run input

A flow can validate a launch value and use it after another step has
produced its own output. In the venue example, the last call records the
original request for Paris and the reviewer's choice of Lyon. The reviewer
does not have to repeat Paris. Macro and Argentic exercised both sources
and checked that an invalid value starts no work.

AgSDL 0.5.0 reuses value schemas for `flow.input`. A separate `input`
selector makes the source explicit while preserving existing `path` and
`from` selections. The entry message uses an inline resource, so an entry
agent can receive a JSON value through the existing message model.
Composition bodies receive selected resources through their incoming
messages and can be reused with different launch schemas.

The document declares the input and the host decides how to present it.
The host retains the accepted value in the run state. Format 2 projects
and archives carry the declaration. They can preserve experimental
project revisions without rewriting their history.

[Issue #23](https://github.com/Andrologic/AgSDL/issues/23) records the
design discussion. The [flow chapter](../../spec/flow.md#declared-run-input)
defines the rules.
