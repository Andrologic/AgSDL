# Roadmap

## Interoperability

The [Python and Rust validators](README.md#implementations) share a
lineage. The [coverage notes](conformance/README.md#implementation-coverage)
describe their agreement and what the Argentic engine can replay.

- Keep the validators in agreement as the corpus grows. Extend the shared
  cases for AgSDL 0.5.0 [declared run input](spec/flow.md#declared-run-input).
- Track host replay separately from static validation. Record which
  scenarios each host can run, including recovery after a restart.

## Toward 1.0

- Two validators that agree on every static case and pass a separate
  [independence review](GOVERNANCE.md#independence-evidence).
- At least two hosts running the same documents across several harnesses.
- Exporters and adapters for the main harnesses, in hosts and other projects
  that need them.
- More agent properties where harnesses share a meaning: limits, compaction,
  tool allow-lists.
- A [release review](docs/releasing.md) that records the evidence for
  each milestone and resolves any appeals affecting the release.
