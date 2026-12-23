"""Tests for the AgSDL reference validator."""

import glob
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLING = os.path.dirname(HERE)
REPOSITORY = os.path.dirname(TOOLING)
sys.path.insert(0, TOOLING)

from agsdl import jsoninput, load_modules, validate_bytes, validate_document  # noqa: E402
from agsdl.permissions import command_prefix, effect_for, effects_in_use, glob_matches  # noqa: E402
from agsdl.graph import Graph, GraphBudget, GraphLimitError, analyse_joins  # noqa: E402
from agsdl.mermaid import render  # noqa: E402
from agsdl.run_input import InputError, MISSING, RunInput  # noqa: E402
from agsdl.validator import load_module  # noqa: E402
from agsdl.versions import version_warning  # noqa: E402

CONFORMANCE = os.path.join(REPOSITORY, "conformance")
EXAMPLES = os.path.join(REPOSITORY, "examples")
HARNESSES = os.path.join(REPOSITORY, "harnesses")


def codes(report, severity):
    return sorted({d["code"] for d in report.diagnostics if d["severity"] == severity})


class ConformanceTest(unittest.TestCase):
    def test_cases_match_expectations(self):
        modules = load_modules(os.path.join(CONFORMANCE, "modules"))
        for directory in (CONFORMANCE, os.path.join(CONFORMANCE, "0.5.0"), os.path.join(CONFORMANCE, "0.7.0")):
            self.check_cases(directory, modules)

    def check_cases(self, directory, modules):
        with open(os.path.join(directory, "expected.json"), encoding="utf-8") as handle:
            expected = json.load(handle)
        files = {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(directory, "cases", "*.json"))}
        self.assertEqual(files, set(expected), "every case needs an expectation, and the reverse")
        for name, expectation in expected.items():
            with self.subTest(case=name):
                with open(os.path.join(directory, "cases", name + ".json"), "rb") as handle:
                    report = validate_bytes(handle.read(), modules)
                self.assertEqual(codes(report, "error"), expectation["errors"])
                self.assertEqual(codes(report, "warning"), expectation["warnings"])
                self.assertEqual(report.valid, not expectation["errors"])

    def test_comparison_documents(self):
        directory = os.path.join(CONFORMANCE, "profiles")

        def read(name):
            with open(os.path.join(directory, name), encoding="utf-8") as handle:
                return json.load(handle)

        profiles = read("witnesses.json")
        modules = load_modules(HARNESSES)
        first, second = [read(name) for name in profiles["relay"]["documents"]]
        for document in (first, second, read(profiles["approval"]["document"]), read(profiles["reject"]["document"])):
            report = validate_document(document, modules)
            self.assertTrue(report.valid, report.diagnostics)
        for role, expected in (("writer", ("codex", "argentic")), ("reviewer", ("argentic", "codex"))):
            self.assertEqual((first["agents"][role].pop("harness"), second["agents"][role].pop("harness")), expected)
        self.assertEqual(first, second)
        self.assertEqual(read(profiles["branchFailure"]["scenario"])["expect"]["failures"][-1]["code"], "BRANCH_FAILED")
        rejection = profiles["reject"]
        with self.assertRaises(InputError) as caught:
            RunInput.accept(read(rejection["document"])["flow"], rejection["input"])
        self.assertEqual(caught.exception.path, rejection["expect"]["path"])
        self.assertEqual(caught.exception.code, rejection["expect"]["code"])

    def test_launch_expectations(self):
        directory = os.path.join(CONFORMANCE, "0.5.0")
        with open(os.path.join(directory, "launches.json"), encoding="utf-8") as handle:
            launches = json.load(handle)
        for launch in launches:
            with self.subTest(launch=launch):
                with open(os.path.join(directory, "cases", launch["case"] + ".json"), "rb") as handle:
                    flow = jsoninput.parse_bytes(handle.read())["flow"]
                try:
                    snapshot = RunInput.accept(flow, launch.get("input", MISSING))
                    step = flow["steps"][flow["entry"]]
                    arguments = snapshot.resolve_arguments(step.get("arguments", {}))
                except InputError as error:
                    self.assertEqual(launch["starts"], 0)
                    self.assertEqual((error.code, error.path), (launch["code"], launch["path"]))
                else:
                    self.assertEqual(launch["starts"], 1)
                    self.assertEqual(arguments, launch["arguments"])


class ExamplesTest(unittest.TestCase):
    def test_examples_are_valid(self):
        modules = load_modules(HARNESSES)
        paths = sorted(glob.glob(os.path.join(EXAMPLES, "*.json")))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(example=os.path.basename(path)):
                with open(path, "rb") as handle:
                    report = validate_bytes(handle.read(), modules)
                self.assertEqual(codes(report, "error"), [])
                self.assertNotIn("HARNESS_UNVERIFIED", codes(report, "warning"))

    def test_argentic_examples_accept_the_shared_message(self):
        directory = os.path.join(EXAMPLES, "argentic")
        with open(os.path.join(directory, "host", "message.json"), "rb") as handle:
            resource = jsoninput.parse_bytes(handle.read())["resources"]["input"]
        self.assertEqual(resource["mediaType"], "application/json")
        paths = sorted(glob.glob(os.path.join(directory, "*.json")))
        self.assertTrue(paths)
        modules = load_modules(HARNESSES)
        for path in paths:
            with self.subTest(example=os.path.basename(path)):
                with open(path, "rb") as handle:
                    document = jsoninput.parse_bytes(handle.read())
                report = validate_document(document, modules)
                self.assertTrue(report.valid, report.diagnostics)
                self.assertEqual(document["contract"], "agsdl-0.5.0")
                flow = document["flow"]
                RunInput.accept(flow, resource["value"])
                for step in flow["steps"].values():
                    self.assertNotEqual(step["type"], "call")
                for agent in document["agents"].values():
                    self.assertEqual(agent["harness"], "argentic")
                    self.assertEqual(agent["permissions"], "read-only")

    def test_argentic_host_command_approves_the_exact_policy_bytes(self):
        directory = os.path.join(EXAMPLES, "argentic")
        with open(os.path.join(directory, "host", "policy.json"), "rb") as handle:
            policy = handle.read()
        settings = jsoninput.parse_bytes(policy)
        self.assertIs(settings["readOnly"], True)
        self.assertEqual(settings["permissions"], "read-only")
        digest = hashlib.sha256(policy).hexdigest()
        with open(os.path.join(directory, "README.md"), encoding="utf-8") as handle:
            self.assertIn(digest, handle.read())


class ModulesTest(unittest.TestCase):
    def test_missing_or_non_directory_modules_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            for path in (os.path.join(directory, "missing"), __file__):
                with self.subTest(path=path):
                    result = subprocess.run(
                        [sys.executable, "-m", "agsdl", "--modules", path,
                         os.path.join(EXAMPLES, "write-and-review.json")],
                        cwd=TOOLING, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(path, result.stderr)
            with open(os.path.join(EXAMPLES, "write-and-review.json"), "rb") as handle:
                report = validate_bytes(handle.read(), load_modules(directory))
            self.assertTrue(report.valid)
            self.assertEqual(codes(report, "warning"), ["HARNESS_UNVERIFIED"])

    def test_harness_modules_load(self):
        modules = load_modules(HARNESSES)
        for path in glob.glob(os.path.join(HARNESSES, "*", "module.json")):
            module = load_module(path)
            self.assertEqual(module["name"], os.path.basename(os.path.dirname(path)))
            self.assertIn(module["name"], modules)
            self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(path), "CHANGELOG.md")))

    def test_module_settings_use_the_value_schema_subset(self):
        schemas = {}
        for name in ("agsdl", "harness-module"):
            with open(os.path.join(REPOSITORY, "schema", f"{name}.schema.json"), encoding="utf-8") as handle:
                schemas[name] = json.load(handle)
        self.assertEqual(schemas["harness-module"]["$defs"]["valueSchema"], schemas["agsdl"]["$defs"]["valueSchema"])


class JsonInputTest(unittest.TestCase):
    def reject(self, data):
        with self.assertRaises(jsoninput.InputError):
            jsoninput.parse_bytes(data)

    def test_rejections(self):
        self.reject(b'{"a": 1, "a": 2}')
        self.reject(b'{"a": NaN}')
        self.reject(b'{"a": Infinity}')
        self.reject(b'\xef\xbb\xbf{}')
        self.reject(b'{"a": "\xff"}')
        self.reject(b'{"a": "\\ud800"}')
        self.reject(b'{"a": 1} x')

    def test_numbers_stay_exact(self):
        value = jsoninput.parse_bytes(b'{"a": 0.1, "b": 10000000000000000000001}')
        self.assertEqual(str(value["a"]), "0.1")
        self.assertEqual(value["b"], 10000000000000000000001)

    def test_paired_surrogates_are_accepted(self):
        self.assertEqual(jsoninput.parse_bytes(b'"\\ud83d\\ude00"'), "\U0001F600")


class PermissionsTest(unittest.TestCase):
    def test_glob(self):
        self.assertTrue(glob_matches("git push*", "git push origin main"))
        self.assertTrue(glob_matches("git push *", "git push", command=True))
        self.assertTrue(glob_matches("git push *", "git push origin", command=True))
        self.assertFalse(glob_matches("git push *", "git pushx", command=True))
        self.assertFalse(glob_matches("git push *", "git push", paths=True))
        self.assertFalse(glob_matches("git push*", "git status"))
        self.assertTrue(glob_matches(".env*", ".env.local", paths=True))
        self.assertFalse(glob_matches("src/*", "src/a/b.py", paths=True))
        self.assertTrue(glob_matches("src/**", "src/a/b.py", paths=True))

    def test_most_restrictive_matching_rule_wins(self):
        permissions = {"preset": "workspace", "rules": [
            {"action": "shell", "match": "git *", "effect": "allow"},
            {"action": "shell", "match": "git push *", "effect": "ask"},
        ]}
        self.assertEqual(effect_for(permissions, "shell", "git push"), "ask")
        self.assertEqual(effect_for(permissions, "shell", "git status"), "allow")
        self.assertEqual(effect_for(permissions, "shell", "make"), "allow")
        self.assertEqual(effect_for(None, "shell", "make"), "deny")
        self.assertEqual(effect_for({"rules": []}, "read", "a.txt"), "deny")

    def test_command_prefix(self):
        for pattern in ("git push *", "rm", "npm run test"):
            self.assertTrue(command_prefix(pattern), pattern)
        for pattern in ("git push*", "git push * --force", "* --force", " *", "rm "):
            self.assertFalse(command_prefix(pattern), pattern)

    def test_effects_in_use(self):
        effects = effects_in_use({"rules": [{"action": "network", "effect": "allow"}]})
        self.assertEqual(effects["network"], {"allow"})
        self.assertEqual(effects["write"], {"deny"})
        self.assertEqual(effects_in_use("workspace")["write"], {"allow", "deny"})
        self.assertEqual(effects_in_use("full")["network"], {"allow"})
        # A universal pattern covers every use; a relative one only the workspace.
        self.assertEqual(effects_in_use({"rules": [{"action": "network", "match": "*", "effect": "allow"}]})["network"], {"allow"})
        self.assertEqual(effects_in_use({"rules": [{"action": "read", "match": "/**", "effect": "allow"}]})["read"], {"allow"})
        self.assertEqual(effects_in_use({"rules": [{"action": "read", "match": "**", "effect": "allow"}]})["read"], {"allow", "deny"})


class ReportTest(unittest.TestCase):
    def test_range_limits_apply_to_both_sides(self):
        largest = "999999999999999999"
        for expression, compatible in (
            (f">{largest}.{largest}.{largest}", False),
            (f">0.{largest}.{largest} <1.0.0", False),
            (f">0.{largest}.{largest} <=1.0.0", True),
            (f"={largest}.{largest}.{largest}", True),
            ("  >=1.0.0   <2.0.0 ", True),
            (">=1.0.0\n<2.0.0", False),
            ("=01.2.3", False),
        ):
            for left, right in ((expression, "*"), ("*", expression)):
                self.assertEqual(version_warning(left, right) is None, compatible, (left, right))

    def test_composition_routes_are_output_maps_even_with_reserved_keys(self):
        with open(os.path.join(CONFORMANCE, "0.5.0", "cases", "compose-step-key.json")) as handle:
            doc = json.load(handle)
        step = doc["flow"]["steps"]["x"]
        for contract in ("agsdl-0.4.0", "agsdl-0.5.0"):
            doc["contract"] = contract
            for name in ("step", "output", "message"):
                step["next"] = {name: []}
                self.assertEqual(codes(validate_document(doc, {}), "error"), ["COMPOSITION"])
            step["next"] = {"ok": []}
            self.assertTrue(validate_document(doc, {}).valid)

    def test_approval_preserves_possible_resource_types(self):
        with open(os.path.join(CONFORMANCE, "cases", "approval-message.json")) as handle:
            doc = json.load(handle)
        steps = doc["flow"]["steps"]
        steps["approve"]["next"]["publish"] = "confirm"
        steps["confirm"] = {"type": "approval", "next": {"ok": "publish"}}
        operand = steps["publish"]["arguments"]["notes"]
        for name in ("text", "notes"):
            operand["path"] = ["message", "resources", name, "field"]
            self.assertEqual(codes(validate_document(doc, {}), "error"), ["MESSAGE_PATH"])
        # A second producer really can supply that field.
        steps["prepare"]["next"] = {"first": "approve", "second": {
            "step": "confirm", "message": {"resources": {"notes": {"value": {"field": 1}}}}}}
        self.assertTrue(validate_document(doc, {}).valid)

    def test_approval_resources_retain_the_selected_value(self):
        with open(os.path.join(CONFORMANCE, "0.5.0", "cases", "approval-literal-path.json")) as handle:
            doc = json.load(handle)
        doc["content"] = {"note": {"value": {"field": 1}}}
        doc["flow"]["input"] = {"type": "array", "items": {"type": "string"}}
        steps = doc["flow"]["steps"]
        resources = steps["write"]["next"]["message"]["resources"]
        operand = steps["q"]["arguments"]["n"]
        for use in ({"ref": "note"}, {"from": ["text"]}, {"input": [0]}):
            resources["note"] = use
            operand["path"] = ["message", "resources", "note", "wrong"]
            self.assertEqual(codes(validate_document(doc, {}), "error"), ["MESSAGE_PATH"])
            operand["path"].pop()
            self.assertTrue(validate_document(doc, {}).valid)
        operand["path"] = ["message", "prompt", "wrong"]
        self.assertEqual(codes(validate_document(doc, {}), "error"), ["MESSAGE_PATH"])

    def test_uncovered_error_handler_does_not_change_a_reachable_call(self):
        with open(os.path.join(CONFORMANCE, "0.5.0", "cases", "unused-error-call.json")) as handle:
            doc = json.load(handle)
        doc["flow"]["steps"]["write"]["next"] = "q"
        self.assertTrue(validate_document(doc, {}).valid)

    def test_body_diagnostics_name_each_use_and_leave_outer_routes_local(self):
        with open(os.path.join(CONFORMANCE, "cases", "compose-open-fork.json")) as handle:
            doc = json.load(handle)
        steps = doc["flow"]["steps"]
        steps["again"] = steps["c"]
        report = validate_document(doc, {})
        self.assertEqual([d.get("step") for d in report.diagnostics if d["code"] == "COMPOSITION"],
                         [["again", "fork"], ["c", "fork"]])
        with open(os.path.join(CONFORMANCE, "cases", "compose-output-fanout.json")) as handle:
            report = validate_document(json.load(handle), {})
        self.assertEqual([d.get("step") for d in report.diagnostics if d["code"] == "MESSAGE_PATH"], [None])

    def test_fanout_item_diagnostic_has_a_reproducible_label(self):
        with open(os.path.join(CONFORMANCE, "cases", "fanout-item-path.json")) as handle:
            doc = json.load(handle)
        doc["flow"]["steps"]["plan"]["next"]["fix"]["each"] = ["results"]
        report = validate_document(doc, {})
        problem = next(d for d in report.diagnostics if d["path"].endswith("/resources/file/from"))
        self.assertIn("<fan-out item>", problem["message"])

    def test_fanout_self_loop_is_not_a_second_branch(self):
        with open(os.path.join(CONFORMANCE, "0.5.0", "cases", "fanout-return.json")) as handle:
            doc = json.load(handle)
        doc["flow"]["steps"]["work"]["onError"] = ["work", "gather"]
        report = validate_document(doc, {})
        self.assertIn("JOIN", codes(report, "error"))
        self.assertEqual(report.joins["gather"], {"origin": "plan", "branches": ["work"]})

    def test_invalid_entry_does_not_hide_composition_joins(self):
        with open(os.path.join(CONFORMANCE, "cases", "nested-compositions.json")) as handle:
            doc = json.load(handle)
        doc["flow"]["entry"] = "unknown"
        report = validate_document(doc, {})
        self.assertIn("REFERENCE", codes(report, "error"))
        self.assertIn("review/check/vote", report.joins)

    def test_require_verified_is_an_exit_policy(self):
        path = os.path.join(EXAMPLES, "argentic", "fact-check.json")
        command = [sys.executable, "-m", "agsdl", "--json", path]
        normal = subprocess.run(command, cwd=TOOLING, capture_output=True, check=True)
        strict = subprocess.run(command + ["--require-verified-harnesses"], cwd=TOOLING, capture_output=True)
        self.assertEqual(strict.returncode, 1)
        self.assertEqual(normal.stdout, strict.stdout)
        report = json.loads(strict.stdout)
        self.assertTrue(report["valid"])
        self.assertIn("HARNESS_UNVERIFIED", {d["code"] for d in report["diagnostics"]})


    def test_reference_reader_rejects_unsupported_edition(self):
        # Other readers may still support this published edition.
        document = {"contract": "agsdl-0.3.0", "id": "legacy", "agents": {}}
        report = validate_document(document, {})
        self.assertEqual([(d["code"], d["path"]) for d in report.diagnostics], [("SHAPE", "/contract")])

    def test_join_report(self):
        with open(os.path.join(CONFORMANCE, "cases", "join-direct-branch.json"), "rb") as handle:
            report = validate_bytes(handle.read(), load_modules(os.path.join(CONFORMANCE, "modules")))
        self.assertEqual(report.as_json()["joins"], {"merge": {"origin": "one", "branches": ["two", "one"]}})

    def test_composition_join_report(self):
        # A join in a composition is addressed by the step path of its use.
        with open(os.path.join(CONFORMANCE, "cases", "nested-compositions.json"), "rb") as handle:
            report = validate_bytes(handle.read(), load_modules(os.path.join(CONFORMANCE, "modules")))
        self.assertEqual(report.as_json()["joins"], {
            "review/check/vote": {"origin": "review/check/spread", "branches": ["r1", "r2", "r3"]},
        })

    def test_hundreds_of_steps_with_and_without_join(self):
        with open(os.path.join(CONFORMANCE, "cases", "join-direct-branch.json")) as handle:
            document = json.load(handle)
        modules = load_modules(os.path.join(CONFORMANCE, "modules"))
        for has_join in (True, False):
            with self.subTest(join=has_join):
                flow = document["flow"]
                if not has_join:
                    flow["entry"] = "three"
                    flow["steps"] = {"three": flow["steps"]["three"]}
                steps = flow["steps"]
                entry = flow["entry"]
                for index in reversed(range(350)):
                    name = f"work-{index}"
                    steps[name] = {"type": "agent", "agent": "a", "next": entry}
                    entry = name
                flow["entry"] = entry
                report = validate_document(document, modules)
                self.assertTrue(report.valid, report.diagnostics)
                self.assertEqual(bool(report.joins), has_join)

    def test_fanout_visits_without_shared_instance_users(self):
        with open(os.path.join(CONFORMANCE, "cases", "fanout-visits.json")) as handle:
            document = json.load(handle)
        agents = [step for step in document["flow"]["steps"].values() if step["type"] == "agent"]
        for index, step in enumerate(agents):
            if index % 2:
                step.pop("instance", None)
                step["delivery"] = "queue"
            else:
                step["instance"] = "new"
                step.pop("delivery", None)
        modules = load_modules(os.path.join(CONFORMANCE, "modules"))
        with mock.patch("agsdl.validator.Checker.check_open_fork_instances") as check:
            report = validate_document(document, modules)
        check.assert_not_called()
        self.assertIn("FANOUT_VISITS", codes(report, "warning"))
        self.assertNotIn("SHARED_INSTANCE_PARALLEL", codes(report, "warning"))

    def test_open_fork_shared_instance_warning(self):
        with open(os.path.join(CONFORMANCE, "cases", "parallel-no-join-shared.json")) as handle:
            document = json.load(handle)
        report = validate_document(document, load_modules(os.path.join(CONFORMANCE, "modules")))
        self.assertTrue(report.valid)
        self.assertIn("SHARED_INSTANCE_PARALLEL", codes(report, "warning"))

    def test_open_fork_can_warn_for_one_shared_step(self):
        with open(os.path.join(CONFORMANCE, "cases", "parallel-no-join-shared.json")) as handle:
            document = json.load(handle)
        steps = document["flow"]["steps"]
        for step in steps.values():
            step["instance"] = "new"
        for name in ("x", "y"):
            steps[name]["next"] = "later"
        steps["later"] = {"type": "agent", "agent": "a"}
        report = validate_document(document, load_modules(os.path.join(CONFORMANCE, "modules")))
        self.assertTrue(report.valid)
        self.assertIn("SHARED_INSTANCE_PARALLEL", codes(report, "warning"))

    def test_forks_after_the_only_shared_step(self):
        with open(os.path.join(CONFORMANCE, "cases", "parallel-no-join-shared.json")) as handle:
            document = json.load(handle)
        steps = {"start": {"type": "agent", "agent": "a", "next": "fork-0"}}
        for i in range(600):
            left, right = f"left-{i}", f"right-{i}"
            steps[f"fork-{i}"] = {"type": "agent", "agent": "a", "instance": "new",
                                  "next": [left, right]}
            for name in (left, right):
                steps[name] = {"type": "agent", "agent": "a", "instance": "new"}
                if i < 599:
                    steps[name]["next"] = f"fork-{i + 1}"
        document["flow"] = {"entry": "start", "steps": steps}
        report = validate_document(document, load_modules(os.path.join(CONFORMANCE, "modules")))
        self.assertTrue(report.valid, report.diagnostics)
        self.assertNotIn("SHARED_INSTANCE_PARALLEL", codes(report, "warning"))

    def test_graph_limit_is_a_reported_error(self):
        with open(os.path.join(EXAMPLES, "reusable-review.json"), "rb") as handle:
            data = handle.read()
        with mock.patch("agsdl.graph.GRAPH_WORK_LIMIT", 1):
            report = validate_bytes(data, load_modules(HARNESSES))
        self.assertFalse(report.valid)
        self.assertIn("LIMIT", codes(report, "error"))
        self.assertEqual(report.joins, {})
        self.assertTrue(validate_bytes(data, load_modules(HARNESSES)).valid)

    def test_shape_failure_stops_checks(self):
        report = validate_bytes(b'{"contract": "agsdl-0.4.0", "id": "x"}', {})
        self.assertEqual(codes(report, "error"), ["SHAPE"])


class GraphTest(unittest.TestCase):
    def test_immediate_dominators_with_a_loop_and_merge(self):
        document = {"flow": {"entry": "start", "steps": {
            "start": {"type": "agent", "agent": "a", "next": ["left", "right"]},
            "left": {"type": "agent", "agent": "a", "next": "merge"},
            "right": {"type": "agent", "agent": "a", "next": "merge"},
            "merge": {"type": "join", "next": "left"},
        }}}
        graph = Graph.for_scope(document)
        self.assertEqual(graph.immediate_dominators(), {
            ("left",): ("start",), ("right",): ("start",), ("merge",): ("start",),
        })

    def test_repeated_walks_reuse_adjacency_and_charge_visits(self):
        document = {"flow": {"entry": "one", "steps": {
            "one": {"type": "agent", "agent": "a", "next": "two"},
            "two": {"type": "agent", "agent": "a", "next": "one"},
        }}}
        graph = Graph.for_scope(document)
        successors = graph.successors()
        predecessors = graph.predecessors()
        self.assertIs(successors, graph.successors())
        self.assertIs(predecessors, graph.predecessors())
        with self.assertRaises(TypeError):
            successors[("one",)] = ()
        self.assertIsInstance(successors[("one",)], tuple)
        before = graph.budget.remaining
        self.assertEqual(graph.reachable(("one",)), {("one",), ("two",)})
        cost = before - graph.budget.remaining
        self.assertEqual(cost, 4)
        self.assertEqual(graph.reachable(("one",), blocked={("two",)}), {("one",)})
        self.assertEqual(graph.reaching(("one",)), {("two",)})
        self.assertEqual(graph.reaching(("one",), blocked={("two",)}), set())
        graph.budget.remaining = cost - 1
        with self.assertRaises(GraphLimitError):
            graph.reachable(("one",))

    def test_graphs_share_a_work_budget(self):
        with open(os.path.join(EXAMPLES, "reusable-review.json")) as handle:
            document = json.load(handle)
        budget = GraphBudget()
        start = budget.remaining
        Graph.for_flow(document, budget=budget)
        one_graph = start - budget.remaining
        budget.remaining = one_graph
        Graph.for_flow(document, budget=budget)
        with self.assertRaises(GraphLimitError):
            Graph.for_flow(document, budget=budget)

    def test_join_analysis_uses_the_graph_budget(self):
        with open(os.path.join(CONFORMANCE, "cases", "join-direct-branch.json")) as handle:
            document = json.load(handle)
        graph = Graph.for_scope(document)
        graph.budget.remaining = 0
        with self.assertRaises(GraphLimitError):
            analyse_joins(graph)

    def test_body_failure_reaches_its_branch_first(self):
        with open(os.path.join(EXAMPLES, "reusable-review.json")) as handle:
            document = json.load(handle)
        document["flow"]["steps"]["review"]["onError"] = "write"
        graph = Graph.for_flow(document, {"triple-review": {"first", "second", "third"}})
        failing = sorted("/".join(edge.src) for edge in graph.edges if edge.kind == "error")
        self.assertEqual(failing, ["review/spread", "review/vote"])


class MermaidTest(unittest.TestCase):
    def test_render(self):
        steps = {
            "write": {"type": "agent", "agent": "w", "next": "review"},
            "review": {"type": "agent", "agent": "r", "next": {"ready": [], "revise": "write"}, "onError": "merge"},
            "merge": {"type": "join", "title": 'Say "hi"'},
        }
        text = render(steps, "write")
        self.assertIn("s0 --> s1", text)
        self.assertIn("s1 -- ready --> finish", text)
        self.assertIn("s1 -- revise --> s0", text)
        self.assertIn("s1 -. error .-> s2", text)
        self.assertIn('s2(["Say #quot;hi#quot;"])', text)


if __name__ == "__main__":
    unittest.main()
