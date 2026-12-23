"""Static checks across wait routes and presentation of authored delays."""

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agsdl.mermaid import render
from agsdl.validator import RUN_INPUT_PROTOTYPE, validate_document


def document(steps):
    return {
        "contract": "agsdl-0.6.0", "id": "test", "agents": {},
        "mcpServers": {"s": {"command": ["server"]}},
        "flow": {"entry": "start", "steps": steps},
    }


def wait(target):
    return {"type": "wait", "durationMs": 1000, "next": target}


def read(path):
    return {"type": "call", "mcp": {"server": "s", "tool": "check"},
            "arguments": {"value": {"path": path}}}


class WaitTest(unittest.TestCase):
    def assert_errors(self, doc, *expected):
        report = validate_document(doc, {})
        errors = [(d["code"], d["path"]) for d in report.diagnostics if d["severity"] == "error"]
        self.assertEqual(errors, list(expected), report.diagnostics)
        return report

    def test_prototype_does_not_inherit_wait(self):
        doc = document({"start": {"type": "call", "command": "send", "next": "later"},
                        "later": wait([])})
        self.assert_errors(doc)
        doc["contract"] = RUN_INPUT_PROTOTYPE
        report = validate_document(doc, {})
        self.assertFalse(report.valid)
        self.assertEqual({d["code"] for d in report.diagnostics}, {"SHAPE"})

    def test_wait_keeps_join_branch_name_and_output(self):
        steps = {
            "start": {"type": "call", "command": "send", "next": ["later", "review"]},
            "later": wait("merge"),
            "review": {"type": "approval", "next": {"ok": "merge"}},
            "merge": {"type": "join", "next": "check"},
            "check": read(["branches", "later", "data", "exitCode"]),
        }
        doc = document(steps)
        report = self.assert_errors(doc)
        self.assertEqual(set(report.joins["merge"]["branches"]), {"later", "review"})
        steps["check"] = read(["branches", "later", "data", "value"])
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/check/arguments/value/path"))

    def test_handled_error_is_a_normal_branch_output(self):
        steps = {
            "start": {"type": "call", "command": "send", "onError": ["later", "review"]},
            "later": wait("merge"),
            "review": {"type": "approval", "next": {"ok": "merge"}},
            "merge": {"type": "join", "next": "check"},
            "check": read(["branches", "later", "error", "code"]),
        }
        doc = document(steps)
        self.assert_errors(doc)
        steps["check"] = read(["branches", "later", "error", "missing"])
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/check/arguments/value/path"))

    def test_handler_output_survives_a_wait_without_a_covered_step(self):
        steps = {
            "start": {"type": "call", "command": "send", "onError": []},
            "later": wait("check"),
            "check": read(["error", "code"]),
        }
        doc = document(steps)
        doc["flow"]["onError"] = "later"
        self.assert_errors(doc)
        steps["check"] = read(["data"])
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/check/arguments/value/path"))

    def test_instruction_fanout_checks_only_consumers_of_the_same_route(self):
        each = {"step": "end", "each": ["instructions"]}
        steps = {
            "start": {"type": "agent", "agent": "lead", "next": ["delay", "now"]},
            "delay": wait(each),
            "now": {"type": "agent", "agent": "worker", "instance": "new"},
            "end": {"type": "agent", "agent": "worker", "instance": "new"},
        }
        doc = document(steps)
        doc["agents"] = {
            "lead": {"harness": "example", "permissions": "read-only", "instructs": True},
            "worker": {"harness": "example", "permissions": "read-only"},
        }
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/start/next/1"))
        steps["start"]["next"] = {"many": "delay", "one": "now"}
        steps["delay"]["onError"] = "recover"
        steps["recover"] = {"type": "approval", "next": {"ok": []}}
        self.assert_errors(doc)

        steps["start"]["next"] = [each, "delay"]
        steps["delay"]["next"] = ["delay", {"step": "now", "message": {
            "prompt": {"from": ["instructions"]}}}]
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/delay/next/1"))
        steps["delay"]["next"] = {"step": "now", "each": ["instructions"]}
        self.assert_errors(doc)

    def test_instruction_shape_is_shared_only_within_one_choice_in_060(self):
        cases = Path(__file__).resolve().parents[2] / "conformance" / "0.6.0" / "cases"
        doc = json.loads((cases / "wait-instructions-index.json").read_text(encoding="utf-8"))
        steps = doc["flow"]["steps"]
        routes = steps["start"]["next"]
        routes["single"] = "delay"
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/delay/next/message/resources/first/from"))
        del routes["single"]
        steps["delay"]["next"] = ["delay", steps["delay"]["next"]]
        self.assert_errors(doc)

        target = steps.pop("delay")["next"][1]
        routes["split"][0] = target
        self.assert_errors(doc)
        path = "/flow/steps/start/next/split/0/message/resources/first/from"
        for marker in ("agsdl-0.4.0", "agsdl-0.5.0", RUN_INPUT_PROTOTYPE):
            doc["contract"] = marker
            self.assert_errors(doc, ("MESSAGE_PATH", path))

        routes["split"].pop(0)
        fanout = routes["split"][0]
        del steps["check"]
        fanout["message"] = {"prompt": {"from": ["instructions"]}}
        for marker in ("agsdl-0.4.0", "agsdl-0.5.0", RUN_INPUT_PROTOTYPE):
            doc["contract"] = marker
            self.assert_errors(doc)
        doc["contract"] = "agsdl-0.6.0"
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/start/next/split/0"))

    def test_join_fanout_checks_each_known_type_only_in_the_new_edition(self):
        cases = Path(__file__).resolve().parents[2] / "conformance" / "0.6.0" / "cases"
        doc = json.loads((cases / "wait-join-mixed-type.json").read_text(encoding="utf-8"))
        problem = ("MESSAGE_PATH", "/flow/steps/join/next/each")
        self.assert_errors(doc, problem)
        steps = doc["flow"]["steps"]
        del steps["delay"]
        steps["a"]["next"] = steps["b"]["next"] = "join"
        self.assert_errors(doc, problem)
        for marker in ("agsdl-0.4.0", "agsdl-0.5.0", RUN_INPUT_PROTOTYPE):
            doc["contract"] = marker
            self.assert_errors(doc)
        doc["contract"] = "agsdl-0.6.0"
        del doc["agents"]["list"]["results"]["value"]["schema"]
        self.assert_errors(doc, problem)
        del doc["agents"]["single"]["results"]["value"]["schema"]
        self.assert_errors(doc)

    def test_wait_cycle_preserves_fanout_type(self):
        steps = {
            "start": {"type": "call", "command": "list", "parse": "lines", "next": "later"},
            "later": wait(["later", {"step": "review", "each": ["data", "value"]}]),
            "review": {"type": "approval", "next": {"ok": []}},
        }
        doc = document(steps)
        self.assert_errors(doc)
        steps["later"]["next"][1]["each"] = ["data", "output"]
        self.assert_errors(doc, ("MESSAGE_PATH", "/flow/steps/later/next/1/each"))

    def test_expanded_wait_checks_every_producer_at_the_authored_route(self):
        doc = document({"start": {"type": "compose", "composition": "body", "next": {"done": []}}})
        doc["compositions"] = {"body": {
            "entry": "choose", "outputs": ["done"],
            "steps": {
                "choose": {"type": "approval", "next": {"lines": "lines", "plain": "plain"}},
                "lines": {"type": "call", "command": "list", "parse": "lines", "next": "later"},
                "plain": {"type": "call", "command": "list", "next": "later"},
                "later": wait({"step": "review", "message": {
                    "resources": {"list": {"from": ["data", "value"]}}}}),
                "review": {"type": "approval", "next": {"ok": {"output": "done"}}},
            },
        }}
        report = self.assert_errors(doc, ("MESSAGE_PATH",
                                          "/compositions/body/steps/later/next/message/resources/list/from"))
        self.assertEqual(report.diagnostics[0]["step"], ["start", "later"])
        doc["compositions"]["body"]["steps"]["plain"]["parse"] = "lines"
        self.assert_errors(doc)

    def test_long_chain_uses_iterative_output_lookup(self):
        steps = {"start": {"type": "call", "command": "send", "next": "w0"}}
        for i in range(1200):
            steps[f"w{i}"] = wait(f"w{i + 1}")
        steps["w1200"] = read(["data", "missing"])
        self.assert_errors(document(steps), ("MESSAGE_PATH", "/flow/steps/w1200/arguments/value/path"))

    def test_mermaid_shows_duration_and_error_route(self):
        steps = {"start": {"type": "call", "command": "send", "next": "later"},
                 "later": dict(wait("check"), title="Pause", onError="start"),
                 "check": read(["data"])}
        chart = render(steps, "start")
        self.assertIn('s1["Pause (wait 1000 ms)"]', chart)
        self.assertIn("s1 --> s2", chart)
        self.assertIn("s1 -. error .-> s0", chart)
