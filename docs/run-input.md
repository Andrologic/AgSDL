# Declared run input example

The venue flow asks for quotes for the city supplied at launch. A reviewer can
choose an offer in a different city. The final call records both cities. The
reviewer only needs to return the choice. See the [flow](../examples/venue-input.json)
and the [sample inputs and expected arguments](../conformance/venue-input.json).

## Try it

Run these commands from the repository root. The preview resolves the arguments
locally. You supply the reviewer's sample output, so neither an agent nor an
MCP server is needed.

```sh
export PYTHONPATH=tooling
doc=examples/venue-input.json
python3 -m agsdl "$doc"
python3 -m agsdl.input_prototype preview "$doc" --input '{"city":"Paris"}' --call lookup
python3 -m agsdl.input_prototype preview "$doc" --input '{"city":"Paris"}' \
  --call record --previous '{"results":{"city":"Lyon"}}'
```

| Call | Arguments the host would send |
| --- | --- |
| `lookup` | `{"city":"Paris"}` |
| `record` | `{"requestedCity":"Paris","chosenCity":"Lyon"}` |

Try replacing the launch value with `{"city":42}`. The preview reports
`launch: rejected` and `INPUT_INVALID` at `/city`. Now restore Paris and
pass `{"results":{}}` to `--previous` for `record`. The launch succeeds, but
`record` reports `OPERAND` at `/results/city` when binding `chosenCity`.
Both cases exit with status 1. The command exits with status 2 if you omit a
required `--previous` sample or supply malformed JSON on the command line.

## Try it in a host

Choose a host that supports MCP `call` steps. The example uses a fictional
endpoint, so supply a test server or simulate the two tool responses. The
[standalone Argentic host](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#support-matrix)
accepts declared run input but refuses `call` steps.

Validate the document with `validate_document` before using the flow.
Set `snapshot = RunInput.accept(flow, supplied_value)` before scheduling work.
Use `snapshot.resolve_arguments` at MCP calls. On a route,
`bind_resources` materializes input selections and leaves ordinary resource
declarations for the host to resolve. To obtain the inline entry resource for
an agent, use `snapshot.bind_resources({"input": {"input": []}})`.

For a resumable run, persist the accepted `snapshot.value` alongside the
flow revision and the run state. On restart, load that same revision and
pass the saved JSON value to `RunInput.accept` again. For a flow without a
declared input, omit the value on both calls. The Python helper uses integers
and `Decimal` for JSON numbers, as returned by `agsdl.jsoninput`.

A host trial can reuse the [venue fixture](../conformance/venue-input.json).
Check the arguments sent to `lookup`, pause after the review, then resume and
check what `record` receives. For the rejected launch, verify that the host
scheduled zero steps. See the [declared run input rules](../spec/flow.md#declared-run-input).
