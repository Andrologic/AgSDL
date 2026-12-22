# Run AgSDL 0.5.0 with Argentic

These three documents run unchanged on the [standalone Argentic host](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#support-matrix).
All three use the same [entry message](host/message.json) and
[read-only policy](host/policy.json). Nothing is published.

| Document | What to try | Harness |
| --- | --- | --- |
| [change-review.json](change-review.json) | Pass a comment from one approval to the next. | None |
| [draft-and-approve.json](draft-and-approve.json) | Ask a writer to revise the first draft. | Argentic |
| [fact-check.json](fact-check.json) | Compare a second agent's verdict with the original change. | Argentic |

## Validate with the host catalogue

From the repository root, set `ARGENTIC` to an Argentic checkout containing
the runtime and its matching modules. For example, with sibling checkouts,

```sh
ARGENTIC=../argentic
PYTHONPATH=tooling python3 -m agsdl --require-verified-harnesses \
  --modules "$ARGENTIC/crates/argentic-core/assets/harnesses" examples/argentic/*.json
```

AgSDL's own catalogue omits the Argentic module. With that catalogue the
agent examples produce `HARNESS_UNVERIFIED`. The two agent flows also need
a configured provider. The human review needs neither a module nor a model.

## Run the human review

Install [`argentic-host`](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#build-and-open)
on your `PATH`. Open a POSIX shell at the AgSDL repository root with
Python 3.9 or later. Review the document and policy first. The command
below approves the SHA-256 of the supplied policy.

Paste the whole block. It sends [JSON commands](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-runtime/HOST.md#commands)
to one host process and uses the IDs it returns. Each invocation gets an
empty workspace and private data directory. Both disappear on exit.

```sh
run_agsdl_example() {
  python3 -c '
import json, subprocess, sys, tempfile, time
from pathlib import Path

base = Path("examples/argentic")
entry = {"deliveryId": "entry-1", "messageJson": (base / "host/message.json").read_text(encoding="utf-8")}
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    (root / "workspace").mkdir()
    command = [
        "argentic-host", "--source", base / sys.argv[1],
        "--workspace", root / "workspace", "--data", root / "data",
        "--policy", base / "host/policy.json", "--stop-on-exit",
        "--approve-policy", "67d24e83f49ef002f0e75aaafe4ddc5a001aaf7857548aead351fd5bb90db27b",
        *sys.argv[2:],
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          encoding="utf-8") as host:
        def call(op, **fields):
            print(json.dumps({"op": op, **fields}), file=host.stdin, flush=True)
            reply = json.loads(host.stdout.readline())
            if "result" not in reply:
                raise SystemExit(reply)
            return reply["result"]

        ready = json.loads(host.stdout.readline())
        if not ready.get("ready"):
            raise SystemExit(ready)
        call("preflight", entry=entry)
        run = call("start", requestId="run-1", entry=entry)
        scope = {"systemStartId": run["receipt"]["identity"]["systemStartId"], "source": run["source"]}
        while True:
            state = call("inspect", query={**scope, "snapshotId": None})
            if state.get("verdict"):
                print(state["verdict"])
                call("quit", approved=[])
                break
            for request in call("humans", scope=scope)["requests"]:
                if request["status"] != "open":
                    continue
                content = request["content"]
                if content["kind"] != "approval":
                    raise SystemExit(content)
                print(content["title"], content.get("description", ""))
                print(json.dumps(json.loads(content["message"]), indent=2))
                choice = input(" / ".join(content["choices"]) + " > ")
                if choice in content["choices"]:
                    call("answer", input={
                        "scope": scope, "requestId": request["id"],
                        "expectedRevision": request["revision"],
                        "answer": {"kind": "approval", "choice": choice, "comment": input("Comment > ")}
                    })
            time.sleep(0.25)
' "$@"
}
run_agsdl_example change-review.json
```

Choose `ready` and enter a comment. At the second prompt, check that the
original change and your comment are both present. Choose `include` or
`omit`. Press Enter to skip a comment. The host reports `succeeded`.
To end the review at the first prompt, run `run_agsdl_example change-review.json`
again and choose `hold`.

## Run the agents

Follow the [Argentic provider setup](https://github.com/Andrologic/argentic/blob/24f3e2dbd6cdde8b9a78a2aa52a1a226d4459ea2/crates/argentic-harness/README.md#try-it).
Set `defaultModel` in your provider configuration to a model that supports
tool calls. Both flows use that model. The provider receives
the change and any feedback sent to the writer. Run each command separately
in the same shell, using the path to your configuration.

### Draft and approve

```sh
run_agsdl_example draft-and-approve.json --argentic-config /path/to/providers.json
```

Choose `revise` and describe the edit. The writer receives the original
input, previous draft and comment. Choose `accept` or `discard` by the
third draft. Another revision exceeds `maxVisits` and the run ends with
`failed`.

### Fact check

```sh
run_agsdl_example fact-check.json --argentic-config /path/to/providers.json
```

The checker receives the original change from `{"input":["change"]}` and
the note from `{"from":["results","note"]}`. Read its Boolean `accurate`
and its `reason`, then choose `agree` or `disagree`. A successful run can
include a negative fact check.

## Change the input or validate the documents

Edit `resources.input.value.change` in [the message](host/message.json).
Each flow declares the same [input schema](../../spec/flow.md#declared-run-input).
The host rejects a missing or non-string `change` before starting a run.

The AgSDL validator reports `HARNESS_UNVERIFIED` for native Argentic
agents with the modules in this repository. To check the agents too,
point `--modules` at the modules in your Argentic checkout.

```sh
PYTHONPATH=tooling python3 -m agsdl \
  --modules /path/to/argentic/crates/argentic-core/assets/harnesses \
  examples/argentic/*.json
```
