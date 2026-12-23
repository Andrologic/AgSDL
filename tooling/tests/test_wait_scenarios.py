"""Static checks of the clock and observations in the wait replay fixtures."""

import json
from pathlib import Path
import sys
import unittest

TOOLING = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLING))

from agsdl.graph import Graph
from agsdl.run_input import MISSING, RunInput
from agsdl.schemacheck import SchemaChecker

CONFORMANCE = TOOLING.parent / "conformance"
RUNS = CONFORMANCE / "0.7.0/runs"
HOUR = 3_600_000


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class WaitScenarioTest(unittest.TestCase):
    def test_invalid_clock_events(self):
        checker = SchemaChecker(load(TOOLING.parent / "schema/run-scenario.schema.json"))
        for event in (
            {"offlineMs": 1},
            {"hostRestart": "resume", "offlineMs": 0},
            {"hostRestart": "resume", "lostReceipt": "send"},
            {"elapse": 1, "wakeAttempts": 1},
            {"elapse": 1, "beforeWake": "stopRun", "wakeAttempts": 2},
            {"beforeWake": "stopRun"},
        ):
            with self.subTest(event=event):
                self.assertTrue(checker.check(event, "event"))

    def test_optional_recovery_profiles(self):
        profiles = {path.stem: load(path) for path in RUNS.glob("*.json")}
        self.assertEqual(
            {name: run["requires"] for name, run in profiles.items() if "requires" in run},
            {"concurrent-wakes-resume-call": "resumeCall",
             "wait-composition-resume-session": "resumeSession"},
        )
        for name, run in profiles.items():
            if "requires" in run:
                base = profiles[name.split("-resume-")[0]]
                self.assertEqual(base["document"], run["document"])
                self.assertEqual(base["expect"], run["expect"])
                self.assertTrue(any(e.get("hostRestart") == "resume" for e in run["timeline"]))
                self.assertFalse(any("hostRestart" in e for e in base["timeline"]))

    def test_observations(self):
        for path in RUNS.glob("*.json"):
            with self.subTest(scenario=path.name):
                scenario = load(path)
                document = scenario["document"]
                if isinstance(document, str):
                    document = load(CONFORMANCE / document)
                RunInput.accept(document["flow"], scenario.get("input", MISSING))
                graph = Graph.for_flow(document, covered=Graph.flow_error_covered(document))
                expect = scenario["expect"]
                now = 0
                offline = []
                for event in scenario["timeline"]:
                    now += event.get("elapse", 0)
                    if "offlineMs" in event:
                        offline.append((now, now + event["offlineMs"]))
                        now += event["offlineMs"]
                    if "lostReceipt" in event:
                        self.assertEqual(expect["run"], "interrupted")
                        self.assertIn({"step": event["lostReceipt"]}, expect["uncertain"])
                for work in expect.get("uncertain", []) + expect.get("calls", []):
                    address = tuple(work["step"].split("/"))
                    self.assertIn("mcp", graph.nodes[address].decl)
                    self.assertIn(work["step"], expect["starts"])
                for record in expect.get("calls", []) + expect.get("joins", []):
                    if "atMs" in record:
                        self.assertLessEqual(record["atMs"], now)
                        self.assertFalse(any(start < record["atMs"] < end for start, end in offline))

    def test_historical_timelines(self):
        historical = load(CONFORMANCE / "prototypes/wait/timelines.json")["cases"]
        names = ("receipt-at-five", "late-review", "review-failure", "offline-overdue",
                 "stop-offline", "stop-at-deadline")
        self.assertEqual(len(names), len(historical))
        for name, case in zip(names, historical):
            with self.subTest(scenario=name):
                scenario = load(RUNS / (name + ".json"))
                events = []
                now = 0
                for event in scenario["timeline"]:
                    now += event.get("elapse", 0)
                    if "hostRestart" in event:
                        events.append([now, "offline"])
                        now += event["offlineMs"]
                        events.append([now, "restart"])
                    if event.get("work") == "send":
                        events.append([now, "receipt"])
                    if event.get("work") == "review":
                        events.append([now, "reviewFailed" if "fails" in event else "review"])
                    if "stopRun" in event or event.get("beforeWake") == "stopRun":
                        events.append([now, "stop"])
                self.assertEqual(events, [[h * HOUR, kind] for h, kind in case["events"] if kind != "tick"])
                expect = scenario["expect"]
                for key, records in (("followUpAt", expect["calls"][1:]), ("aggregateAt", expect["joins"])):
                    expected = [] if case[key] is None else [case[key] * HOUR]
                    self.assertEqual([record["atMs"] for record in records], expected)
