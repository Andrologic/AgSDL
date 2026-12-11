# Roadmap

## Interoperability

The [Python and Rust validators](README.md#implementations) agree on the
current static cases. The [coverage notes](conformance/README.md#implementation-coverage)
describe what the Argentic engine can replay.

- Keep the validators in agreement as the corpus grows. Extend the shared
  cases for AgSDL 0.5.0 [declared run input](spec/flow.md#declared-run-input).
- Track host replay separately from static validation. Record which
  scenarios each host can run, including recovery after a restart.

## Toward 1.0

- Two independent validators that agree on every conformance case.
- At least two hosts running the same documents across several harnesses.
- Exporters and adapters for the main harnesses, in hosts and other projects
  that need them.
- More agent properties where harnesses share a meaning: limits, compaction,
  tool allow-lists.
- A governance model for a stable release: maintainers, decision rules and
  versioning authority.
