# Decisions

Each record states a design decision, its reasons and the alternatives
rejected. The specification states the rules; these records explain them.

| Record | Decision |
| --- | --- |
| [0014](0014-agsdl-0.3-model.md) | The AgSDL 0.3 model: missions and agents, harness modules, permissions, instances, delivery, joins, compositions. |
| [0015](0015-current-edition-repository.md) | The repository keeps only the current edition, and maintains harness modules. |
| [0016](0016-json-documents.md) | Documents are strict JSON, not YAML or JSON5. |
| [0017](0017-licensing-and-contributions.md) | The repository is under Apache 2.0, the AgSDL name is reserved to its editions, and contributions are signed off. |
| [0018](0018-shared-path-cancellation.md) | Stop cancels shared work once and ends its path without a result in the other open groups. |
| [0019](0019-steer-receipt.md) | A steer is absorbed on confirmed receipt. Definite non-receipt permits fallback, and uncertain receipt fails the step. |
| [0020](0020-run-cancellation-and-recovery.md) | A whole-run stop requires confirmed termination, and an abandoned run after host interruption has its own outcome. |
| [0021](0021-project-folders.md) | A standalone project assembles one document from explicitly declared components. |
| [0022](0022-portable-archives.md) | A portable snapshot carries editable files and optional Git ancestry. |
| [0023](0023-versioned-host-presentation.md) | The project manifest selects host presentation files that travel with each version. |
| [0024](0024-declared-run-input.md) | A flow can declare a typed value at launch and read the accepted snapshot throughout the run. |
| [0025](0025-relative-wait.md) | Proposed relative waits preserve an existing run, its output and its join across a delay. |

Records 0001 to 0013 concern editions 0.0.1 to 0.2.0. They are available from
the [`v0.2.0`](https://github.com/Andrologic/AgSDL/tree/v0.2.0/docs/decisions) tag.
