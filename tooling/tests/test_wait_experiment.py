"""Compare a proposed flow wait with a fresh scheduled run on a virtual clock.

This models only the application scenario. No host, process or MCP server runs.
An external action and its durable receipt are atomic in this model.
"""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

TOOLING = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLING))

from agsdl import jsoninput, load_modules, validate_document
from agsdl.run_input import RunInput

CONFORMANCE = TOOLING.parent / "conformance"
FIXTURES = CONFORMANCE / "prototypes/wait"
HOUR = 60 * 60 * 1000
SEND_RESULT = {"data": {"receipt": "application-42"}}
REVIEW_RESULT = {"decision": "approved"}


class Replay:
    """One clock and durable state, with either a timer or a new-run schedule."""

    def __init__(self, candidate, scheduled=None, coordinator=False):
        self.flow = candidate["flow"]
        self.scheduled = scheduled and scheduled["flow"]
        self.coordinator = coordinator
        self.online = True
        self.now = 0
        self.state = {}
        self.persisted = None
        self.starts = [(0, "original", "send", None)]
        self.aggregates = []

    def advance(self, hour, event):
        target = hour * HOUR
        assert target >= self.now
        due = self.state.get("due") if self.online else None
        if due is not None and self.now < due < target:
            self.now = due
            self.pump()
        self.now = target
        if event == "offline":
            assert self.online
            self.persisted = json.dumps(self.state)
            self.state = None
            self.online = False
        elif event == "restart":
            assert not self.online
            self.state = json.loads(self.persisted)
            self.online = True
        elif not self.online:
            assert event == "tick"
        elif event == "receipt":
            assert "due" not in self.state
            self.state["due"] = self.now + self.flow["steps"]["wait"]["durationMs"]
            if self.scheduled is None:
                self.state["previous"] = SEND_RESULT
            else:
                self.state["launch"] = SEND_RESULT["data"]
            self.starts.append((self.now, "original", "review", None))
        elif event == "review":
            if not self.state.get("ended"):
                self.state["review"] = REVIEW_RESULT
        elif event in ("stop", "reviewFailed"):
            self.state["ended"] = event
            if self.coordinator:
                self.state["scheduleCancelled"] = True
        else:
            assert event == "tick"
        if self.online:
            self.pump()

    def pump(self):
        state = self.state
        if "due" not in state:
            return
        if self.scheduled is None and state.get("ended"):
            return
        if self.now >= state["due"] and "checked" not in state and not state.get("scheduleCancelled"):
            if self.scheduled is None:
                call = self.flow["steps"][self.flow["steps"]["wait"]["next"]]
                arguments = RunInput.accept({}).resolve_arguments(call["arguments"], state["previous"])
                owner = "original"
            else:
                call = self.scheduled["steps"][self.scheduled["entry"]]
                snapshot = RunInput.accept(self.scheduled, state["launch"])
                arguments = snapshot.resolve_arguments(call["arguments"])
                owner = "scheduled"
            self.starts.append((self.now, owner, "followUp", arguments))
            state["checked"] = {"status": "received", **arguments}
        if (
            "checked" in state and "review" in state and "published" not in state
            and not state.get("ended") and (self.scheduled is None or self.coordinator)
        ):
            sink = "original join" if self.scheduled is None else "external coordinator"
            self.aggregates.append((self.now, sink, state["review"], state["checked"]))
            state["published"] = True


class WaitExperimentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate = jsoninput.load(FIXTURES / "flow.json")
        cls.scheduled = jsoninput.load(FIXTURES / "scheduled.json")
        cls.cases = jsoninput.load(FIXTURES / "timelines.json")["cases"]

    def test_published_contract_can_launch_the_separate_run_but_has_no_wait(self):
        modules = load_modules(CONFORMANCE / "modules")
        report = validate_document(self.candidate, modules)
        self.assertIn(("SHAPE", "/flow/steps/wait/type"),
                      [(item["code"], item["path"]) for item in report.diagnostics])
        self.assertTrue(validate_document(self.scheduled, modules).valid)

        # The candidate's surrounding graph uses the ordinary all-join.
        immediate = deepcopy(self.candidate)
        steps = immediate["flow"]["steps"]
        targets = steps["send"]["next"]
        targets[targets.index("wait")] = steps.pop("wait")["next"]
        report = validate_document(immediate, modules)
        self.assertTrue(report.valid, report.diagnostics)
        self.assertEqual(report.joins["gather"],
                         {"origin": "send", "branches": ["followUp", "review"]})

        # A fresh follow-up launch has no edge into the original review run.
        del steps["gather"], steps["followUp"], steps["review"]["next"]
        targets.remove("followUp")
        original = validate_document(immediate, modules)
        self.assertTrue(original.valid, original.diagnostics)
        self.assertEqual(original.joins, {})

    def test_relative_wait_and_coordinated_schedule_meet_the_same_visible_deadlines(self):
        for case in self.cases:
            for document, coordinator, owner, sink in [
                (None, False, "original", "original join"),
                (self.scheduled, True, "scheduled", "external coordinator"),
            ]:
                with self.subTest(case=case["name"], owner=owner):
                    replay = Replay(self.candidate, document, coordinator)
                    for hour, event in case["events"]:
                        replay.advance(hour, event)
                    expected = [(0, "original", "send", None),
                                (case["events"][0][0] * HOUR, "original", "review", None)]
                    if case["followUpAt"] is not None:
                        expected.append((case["followUpAt"] * HOUR, owner, "followUp",
                                         {"receipt": "application-42"}))
                    self.assertEqual(replay.starts, expected)
                    aggregates = [] if case["aggregateAt"] is None else [
                        (case["aggregateAt"] * HOUR, sink, REVIEW_RESULT,
                         {"status": "received", "receipt": "application-42"})]
                    self.assertEqual(replay.aggregates, aggregates)

    def test_fresh_run_alone_cannot_decide_the_original_join_or_inherit_its_stop(self):
        for case in self.cases:
            with self.subTest(case=case["name"]):
                replay = Replay(self.candidate, self.scheduled)
                for hour, event in case["events"]:
                    replay.advance(hour, event)
                self.assertEqual(replay.aggregates, [])
                self.assertEqual(sum(step == "followUp" for _, _, step, _ in replay.starts), 1)
